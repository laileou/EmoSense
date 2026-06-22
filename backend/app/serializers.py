from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Session, Message


class SessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Session
        fields = ['session_id', 'title', 'is_favorite', 'created_at', 'updated_at']
        read_only_fields = ['session_id', 'created_at', 'updated_at']


class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = ['id', 'role', 'text', 'score', 'emotion_label', 'emotion_level', 'input_type', 'created_at']
        read_only_fields = ['id', 'created_at']


class ChatRequestSerializer(serializers.Serializer):
    """聊天请求"""
    session_id = serializers.UUIDField()
    text = serializers.CharField(required=False, allow_blank=True)
    # 音频/视频文件（可选）
    audio = serializers.FileField(required=False)
    video = serializers.FileField(required=False)

    def validate(self, data):
        text = data.get('text', '').strip()
        audio = data.get('audio')
        video = data.get('video')

        if not text and not audio and not video:
            raise serializers.ValidationError("必须提供文本、音频或视频中的至少一种输入")

        return data


class ChatResponseSerializer(serializers.Serializer):
    """聊天响应"""
    reply = serializers.CharField()
    score = serializers.FloatField()
    emotion_label = serializers.CharField()
    emotion_level = serializers.CharField()


# ============================================================
# 用户认证相关序列化器
# ============================================================
class UserRegisterSerializer(serializers.ModelSerializer):
    """用户注册"""
    password = serializers.CharField(
        write_only=True,
        min_length=6,
        error_messages={'min_length': '密码至少6个字符'}
    )
    password2 = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['username', 'password', 'password2']

    def validate(self, data):
        if not data.get('username', '').strip():
            raise serializers.ValidationError({"username": "请输入用户名"})
        if data['password'] != data['password2']:
            raise serializers.ValidationError({"password": "两次密码不一致"})
        if User.objects.filter(username=data['username']).exists():
            raise serializers.ValidationError({"username": "用户名已存在"})
        return data

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            password=validated_data['password'],
        )
        return user


class UserLoginSerializer(serializers.Serializer):
    """用户登录"""
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)


class UserDetailSerializer(serializers.ModelSerializer):
    """用户信息"""
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'is_staff', 'date_joined']
        read_only_fields = ['id', 'is_staff', 'date_joined']
