"""
API 视图 - 会话管理 + 聊天接口
"""

import uuid
import logging
from datetime import datetime, timedelta
from collections import defaultdict

from django.contrib.auth import get_user_model, authenticate
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.db.models import Avg, Count
from rest_framework.authtoken.models import Token

from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.authentication import TokenAuthentication
from rest_framework.permissions import IsAuthenticated, AllowAny

from .models import Session, Message
from .serializers import (
    SessionSerializer,
    MessageSerializer,
    ChatRequestSerializer,
    UserRegisterSerializer,
    UserLoginSerializer,
    UserDetailSerializer,
)
from django.conf import settings

from .autodl_client import autodl_client
logger_info = "✅ 使用真实 AutoDL 模型"

from .agent import agent
from .memory import MemoryManager
from .asr_service import asr_service

logger = logging.getLogger(__name__)
User = get_user_model()
memory = MemoryManager()

# 记录模型配置
logger.info(logger_info)


# ============================================================
# 简化版：使用固定 user_id（后续可接入完整认证）
# ============================================================
def _get_or_create_user(user_id: str = "default_user"):
    """获取或创建用户（简化版，生产环境应使用 JWT/Session 认证）"""
    user, _ = User.objects.get_or_create(
        username=user_id,
        defaults={'is_active': True},
    )
    return user


# ============================================================
# 1. 创建新会话
# ============================================================
class SessionCreateView(APIView):
    """创建新会话"""

    def post(self, request):
        user_id = request.data.get('user_id', 'default_user')
        user = _get_or_create_user(user_id)

        session = Session.objects.create(
            user=user,
            title=request.data.get('title', '新对话'),
        )
        return Response(
            SessionSerializer(session).data,
            status=status.HTTP_201_CREATED,
        )


# ============================================================
# 2. 获取会话列表
# ============================================================
class SessionListView(APIView):
    """获取用户的会话列表"""

    def get(self, request):
        user_id = request.query_params.get('user_id', 'default_user')
        user = _get_or_create_user(user_id)

        sessions = Session.objects.filter(user=user)
        return Response(SessionSerializer(sessions, many=True).data)


# ============================================================
# 3. 获取某个会话的消息
# ============================================================
class SessionDetailView(APIView):
    """获取会话详情（含消息记录）"""

    def get(self, request, session_id):
        try:
            session = Session.objects.get(session_id=session_id)
        except Session.DoesNotExist:
            return Response(
                {"error": "会话不存在"},
                status=status.HTTP_404_NOT_FOUND,
            )

        messages = memory.get_session_messages(session_id)
        return Response({
            "session": SessionSerializer(session).data,
            "messages": messages,
        })


# ============================================================
# 4. 删除会话
# ============================================================
class SessionDeleteView(APIView):
    """删除会话"""

    def delete(self, request, session_id):
        try:
            session = Session.objects.get(session_id=session_id)
            session.delete()
            return Response({"message": "删除成功"})
        except Session.DoesNotExist:
            return Response(
                {"error": "会话不存在"},
                status=status.HTTP_404_NOT_FOUND,
            )


# ============================================================
# 5. 发送消息（核心接口🔥）
# ============================================================
class ChatView(APIView):
    """
    聊天接口 - 核心入口

    支持 7 种模态组合：
      text / audio / video
      text+audio / text+video / audio+video
      text+audio+video

    流程：
      1. 接收多模态输入
      2. ASR: 音频→文字, 视频→音频→文字
      3. 拼合完整内容文本
      4. TVA Fusion 获取情绪分数
      5. Agent 生成回复 (内容+分数→prompt→LLM)
      6. 存储并返回
    """
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def post(self, request):
        serializer = ChatRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        session_id = data['session_id']
        text = data.get('text', '').strip()

        # 验证会话存在
        try:
            session = Session.objects.get(session_id=session_id)
        except Session.DoesNotExist:
            return Response(
                {"error": "会话不存在"},
                status=status.HTTP_404_NOT_FOUND,
            )

        audio_file = data.get('audio')
        video_file = data.get('video')

        has_audio = audio_file is not None
        has_video = video_file is not None
        has_text = bool(text)

        # ===== Step 1: ASR 语音转文字 =====
        audio_text = ""
        video_text = ""

        if has_audio:
            audio_text = asr_service.transcribe_audio(audio_file)
            if audio_text:
                logger.info(f"ASR 音频转文字: {audio_text[:50]}")

        if has_video:
            video_text = asr_service.transcribe_video(video_file)
            if video_text:
                logger.info(f"ASR 视频转文字: {video_text[:50]}")

        # ===== Step 2: 拼合完整内容文本 =====
        # content_parts 收集各模态的实际内容
        content_parts = []
        if has_text:
            content_parts.append(text)
        if audio_text:
            content_parts.append(f"[语音内容] {audio_text}")
        if video_text:
            content_parts.append(f"[视频内容] {video_text}")

        # 完整内容（供 Agent 使用）
        full_content = " ".join(content_parts) if content_parts else ""

        # 确定 input_type
        media_count = sum([has_text, has_audio, has_video])
        if media_count >= 2:
            input_type = 'multimodal'
        elif has_video:
            input_type = 'video'
        elif has_audio:
            input_type = 'audio'
        else:
            input_type = 'text'

        # 显示文本（存储到数据库，前端展示用）
        display_text = full_content if full_content else ""
        if not display_text:
            if has_audio and has_video:
                display_text = "[多媒体消息]"
            elif has_audio:
                display_text = "[语音消息]"
            elif has_video:
                display_text = "[视频消息]"

        # ===== Step 3: 存储用户消息 =====
        memory.save_message(
            session_id=session_id,
            role='user',
            text=display_text,
            input_type=input_type,
        )

        # ===== Step 4: TVA Fusion 获取情绪分数 =====
        # 注意: 如果文本是中文，会在 AutoDL 客户端内部自动翻译成英文后再送入模型
        try:
            if (has_audio and has_video) or (has_text and (has_audio or has_video)):
                score = autodl_client.predict_multimodal(
                    text=text,
                    audio_file=audio_file,
                    video_file=video_file,
                )
            elif video_file:
                score = autodl_client.predict_video(video_file)
            elif audio_file:
                score = autodl_client.predict_audio(audio_file)
            else:
                score = autodl_client.predict_text(text)
        except Exception as e:
            logger.error(f"AutoDL 预测失败: {e}")
            score = 0.0

        # ===== Step 5: Agent 生成回复 =====
        # 传给 Agent 的是完整内容文本 + 情绪分数
        result = agent.generate_reply(
            session_id=session_id,
            user_input=full_content,
            score=score,
            input_type=input_type,
        )

        # ===== Step 4: 存储 AI 回复 =====
        memory.save_message(
            session_id=session_id,
            role='assistant',
            text=result['reply'],
            score=result['score'],
            emotion_label=result['emotion_label'],
            emotion_level=result['emotion_level'],
        )

        # 自动更新会话标题（首条消息）
        if session.messages.count() <= 2:
            title = text[:30] if len(text) > 30 else text
            session.title = title
            session.save(update_fields=['title'])

        return Response({
            "reply": result['reply'],
            "score": result['score'],
            "emotion_label": result['emotion_label'],
            "emotion_level": result['emotion_level'],
            "session_title": session.title,
        })


# ============================================================
# 用户认证相关视图
# ============================================================
class UserRegisterView(APIView):
    """用户注册"""
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = UserRegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            # 注册成功后自动创建token
            token, _ = Token.objects.get_or_create(user=user)
            return Response({
                'token': token.key,
                'user': UserDetailSerializer(user).data,
                'message': '注册成功'
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UserLoginView(APIView):
    """用户登录"""
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = UserLoginSerializer(data=request.data)
        if serializer.is_valid():
            username = serializer.validated_data['username']
            password = serializer.validated_data['password']
            user = authenticate(username=username, password=password)
            
            if user is not None:
                token, _ = Token.objects.get_or_create(user=user)
                return Response({
                    'token': token.key,
                    'user': UserDetailSerializer(user).data,
                    'message': '登录成功'
                })
            else:
                return Response(
                    {'error': '用户名或密码错误'},
                    status=status.HTTP_401_UNAUTHORIZED
                )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UserLogoutView(APIView):
    """用户登出"""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        request.user.auth_token.delete()
        return Response({'message': '登出成功'})


class UserDetailView(APIView):
    """获取当前用户信息"""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserDetailSerializer(request.user).data)


class UserSessionListView(APIView):
    """获取当前登录用户的会话列表"""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        sessions = Session.objects.filter(user=request.user)
        return Response(SessionSerializer(sessions, many=True).data)


class UserSessionCreateView(APIView):
    """当前登录用户创建会话"""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        session = Session.objects.create(
            user=request.user,
            title=request.data.get('title', '新对话'),
        )
        return Response(
            SessionSerializer(session).data,
            status=status.HTTP_201_CREATED,
        )


class UserFavoriteSessionsView(APIView):
    """获取当前登录用户的收藏会话列表"""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        sessions = Session.objects.filter(user=request.user, is_favorite=True)
        return Response(SessionSerializer(sessions, many=True).data)


class SessionFavoriteToggleView(APIView):
    """切换会话收藏状态（已登录用户）"""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, session_id):
        try:
            session = Session.objects.get(
                session_id=session_id,
                user=request.user,
            )
            session.is_favorite = not session.is_favorite
            session.save(update_fields=['is_favorite'])
            return Response({
                'session_id': str(session.session_id),
                'is_favorite': session.is_favorite,
            })
        except Session.DoesNotExist:
            return Response(
                {"error": "会话不存在或无权限"},
                status=status.HTTP_404_NOT_FOUND,
            )


# ============================================================
# 用户情绪统计（个人中心）
# ============================================================
class UserEmotionStatsView(APIView):
    """获取用户情绪统计数据 + 历史趋势"""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        days = int(request.query_params.get('days', 30))
        user = request.user

        # 获取用户所有有 score 的 AI 消息
        since = datetime.now() - timedelta(days=days)
        messages = Message.objects.filter(
            session__user=user,
            role='assistant',
            score__isnull=False,
            created_at__gte=since,
        ).order_by('created_at')

        total_messages = messages.count()

        if total_messages == 0:
            return Response({
                'total_messages': 0,
                'avg_score': 0,
                'emotion_distribution': {},
                'daily_trend': [],
                'recent_messages': [],
            })

        # 1. 平均情绪分数
        avg_score = messages.aggregate(avg=Avg('score'))['avg']

        # 2. 情绪分布（按 emotion_label 分组）
        dist = messages.values('emotion_label').annotate(
            count=Count('id')
        ).order_by('-count')
        emotion_distribution = {d['emotion_label']: d['count'] for d in dist}

        # 3. 每日情绪趋势（按天聚合平均分）
        daily_data = defaultdict(lambda: {'scores': [], 'count': 0})
        for msg in messages:
            day_str = msg.created_at.strftime('%Y-%m-%d')
            daily_data[day_str]['scores'].append(msg.score)
            daily_data[day_str]['count'] += 1

        daily_trend = []
        for day_str in sorted(daily_data.keys()):
            data = daily_data[day_str]
            scores = data['scores']
            daily_trend.append({
                'date': day_str,
                'avg_score': round(sum(scores) / len(scores), 3),
                'min_score': round(min(scores), 3),
                'max_score': round(max(scores), 3),
                'message_count': data['count'],
            })

        # 4. 最近的消息（带情绪信息）
        recent_messages = messages.select_related('session')[:10]
        recent_list = [
            {
                'text': msg.text[:100],
                'score': msg.score,
                'emotion_label': msg.emotion_label,
                'emotion_level': msg.emotion_level,
                'created_at': msg.created_at.isoformat(),
                'session_title': msg.session.title,
            }
            for msg in recent_messages
        ]

        # 5. 情绪标签统计（用于饼图/词云）
        label_stats = messages.values('emotion_label').annotate(
            avg_score=Avg('score'),
            count=Count('id'),
        ).order_by('-count')

        return Response({
            'total_messages': total_messages,
            'avg_score': round(avg_score, 3) if avg_score else 0,
            'emotion_distribution': emotion_distribution,
            'daily_trend': daily_trend,
            'recent_messages': recent_list,
            'label_stats': [
                {
                    'label': s['emotion_label'],
                    'avg_score': round(s['avg_score'], 3),
                    'count': s['count'],
                }
                for s in label_stats
            ],
            'period_days': days,
        })


# ============================================================
# 管理端 API（需管理员权限）
# ============================================================
class AdminDashboardView(APIView):
    """管理端数据看板"""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not request.user.is_staff:
            return Response({'error': '无权限'}, status=status.HTTP_403_FORBIDDEN)

        today = datetime.now().date()
        today_start = datetime.combine(today, datetime.min.time())

        # 今日调用次数（今日所有用户消息）
        today_calls = Message.objects.filter(
            role='user', created_at__gte=today_start
        ).count()

        # 总会话数 & 总消息数
        total_sessions = Session.objects.count()
        total_messages = Message.objects.count()

        # 输入类型分布
        input_dist = Message.objects.filter(role='user').values('input_type').annotate(
            count=Count('id')
        ).order_by('-count')
        input_distribution = {d['input_type']: d['count'] for d in input_dist}

        # 情绪分布（按正/中/负三类）
        all_assistant = Message.objects.filter(role='assistant', score__isnull=False)
        positive = all_assistant.filter(score__gt=0.05).count()
        negative = all_assistant.filter(score__lt=-0.05).count()
        neutral = all_assistant.count() - positive - negative
        emotion_distribution = {
            'positive': positive,
            'neutral': neutral,
            'negative': negative,
        }

        # 7天趋势
        trend = []
        for i in range(6, -1, -1):
            day = today - timedelta(days=i)
            day_start = datetime.combine(day, datetime.min.time())
            day_end = datetime.combine(day + timedelta(days=1), datetime.min.time())
            day_msgs = Message.objects.filter(
                role='user', created_at__gte=day_start, created_at__lt=day_end
            ).count()
            day_scores = Message.objects.filter(
                role='assistant', score__isnull=False,
                created_at__gte=day_start, created_at__lt=day_end
            )
            avg_s = day_scores.aggregate(avg=Avg('score'))['avg'] or 0
            trend.append({
                'date': day.strftime('%m-%d'),
                'calls': day_msgs,
                'avg_score': round(avg_s, 3),
            })

        # 平均响应时间（今日 user->assistant 消息对）
        avg_response_ms = 0
        today_user_msgs = Message.objects.filter(
            role='user', created_at__gte=today_start
        ).order_by('session_id', 'created_at')
        response_times = []
        for um in today_user_msgs[:200]:  # 限制计算量
            am = Message.objects.filter(
                role='assistant', session_id=um.session_id,
                created_at__gt=um.created_at
            ).order_by('created_at').first()
            if am:
                delta = (am.created_at - um.created_at).total_seconds() * 1000
                if 0 < delta < 60000:  # 合理范围 0~60秒
                    response_times.append(delta)
        if response_times:
            avg_response_ms = int(sum(response_times) / len(response_times))

        return Response({
            'today_calls': today_calls,
            'total_sessions': total_sessions,
            'total_messages': total_messages,
            'avg_response_ms': avg_response_ms,
            'input_distribution': input_distribution,
            'emotion_distribution': emotion_distribution,
            'week_trend': trend,
        })


class AdminSessionListView(APIView):
    """管理端：所有会话列表"""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not request.user.is_staff:
            return Response({'error': '无权限'}, status=status.HTTP_403_FORBIDDEN)

        sessions = Session.objects.all().order_by('-updated_at')
        data = []
        for s in sessions:
            msg_count = s.messages.count()
            data.append({
                'session_id': str(s.session_id),
                'title': s.title,
                'user': s.user.username,
                'created_at': s.created_at.isoformat(),
                'updated_at': s.updated_at.isoformat(),
                'message_count': msg_count,
            })
        return Response(data)


class AdminSessionDeleteView(APIView):
    """管理端：删除会话"""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def delete(self, request, session_id):
        if not request.user.is_staff:
            return Response({'error': '无权限'}, status=status.HTTP_403_FORBIDDEN)
        try:
            session = Session.objects.get(session_id=session_id)
            session.delete()
            return Response({'message': '删除成功'})
        except Session.DoesNotExist:
            return Response({'error': '会话不存在'}, status=status.HTTP_404_NOT_FOUND)


class AdminMessageListView(APIView):
    """管理端：消息列表（支持搜索+筛选）"""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not request.user.is_staff:
            return Response({'error': '无权限'}, status=status.HTTP_403_FORBIDDEN)

        qs = Message.objects.all().order_by('-created_at')

        # 搜索
        search = request.query_params.get('search', '').strip()
        if search:
            qs = qs.filter(text__icontains=search)

        # 筛选：角色
        role = request.query_params.get('role', '').strip()
        if role:
            qs = qs.filter(role=role)

        # 筛选：情绪标签
        emotion = request.query_params.get('emotion', '').strip()
        if emotion:
            qs = qs.filter(emotion_label__icontains=emotion)

        # 筛选：输入类型
        input_type = request.query_params.get('input_type', '').strip()
        if input_type:
            qs = qs.filter(input_type=input_type)

        # 分页
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 50))
        total = qs.count()
        messages = qs.select_related('session')[(page-1)*page_size : page*page_size]

        data = []
        for m in messages:
            data.append({
                'id': m.id,
                'session_id': str(m.session.session_id),
                'session_title': m.session.title,
                'role': m.role,
                'text': m.text[:200],
                'score': m.score,
                'emotion_label': m.emotion_label,
                'emotion_level': m.emotion_level,
                'input_type': m.input_type,
                'created_at': m.created_at.isoformat(),
            })

        return Response({
            'total': total,
            'page': page,
            'page_size': page_size,
            'messages': data,
        })


class AdminMessageDeleteView(APIView):
    """管理端：删除单条消息"""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        if not request.user.is_staff:
            return Response({'error': '无权限'}, status=status.HTTP_403_FORBIDDEN)
        try:
            msg = Message.objects.get(pk=pk)
            msg.delete()
            return Response({'message': '删除成功'})
        except Message.DoesNotExist:
            return Response({'error': '消息不存在'}, status=status.HTTP_404_NOT_FOUND)


class AdminModelStatusView(APIView):
    """管理端：模型状态"""
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not request.user.is_staff:
            return Response({'error': '无权限'}, status=status.HTTP_403_FORBIDDEN)

        import time

        model_name = "TVA Fusion"

        # 检测模型连通性
        status_text = "unknown"
        latency = None
        try:
            start = time.time()
            import requests
            resp = requests.get(
                f"{settings.AUTODL_API_URL}/predict/text",
                json={"text": "测试"},
                timeout=5,
            )
            latency = round((time.time() - start) * 1000, 0)
            status_text = "running"
        except Exception:
            status_text = "offline"
            latency = None

        return Response({
            'model_name': model_name,
            'status': status_text,
            'mode': 'production',
            'api_url': settings.AUTODL_API_URL,
            'latency_ms': latency,
            'llm_model': settings.LLM_MODEL,
            'llm_configured': bool(settings.LLM_API_KEY and settings.LLM_API_KEY not in ('', 'your-openai-api-key')),
        })