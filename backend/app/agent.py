"""
Agent 策略层 - 情绪解析 + 回复生成
将连续情绪分数（score）解析为 valence（正负方向）+ intensity（强度）两个维度
"""

import logging
import random
from django.conf import settings

from .memory import MemoryManager

logger = logging.getLogger(__name__)


# ============================================================
# 情绪解析（二维：valence × intensity）
# ============================================================

def parse_emotion(score: float) -> dict:
    """
    将连续情绪分数解析为两个独立维度：

    - valence（情绪方向）：negative / neutral / positive
    - intensity（情绪强度）：low / medium / high

    Args:
        score: 连续情绪分数，范围约 -1 ~ 1

    Returns:
        {"valence": str, "intensity": str, "label": str, "level": str}
        label/level 保持向后兼容
    """
    # Valence：正负方向
    if score < -0.05:
        valence = "negative"
    elif score > 0.05:
        valence = "positive"
    else:
        valence = "neutral"

    # Intensity：强度（基于绝对值）
    strength = abs(score)
    if strength < 0.2:
        intensity = "low"
    elif strength < 0.6:
        intensity = "medium"
    else:
        intensity = "high"

    return {
        "valence": valence,
        "intensity": intensity,
        "label": valence,       # 向后兼容
        "level": intensity,     # 向后兼容
    }


# ============================================================
# Agent 核心
# ============================================================
class EmotionAgent:
    """
    情绪对话 Agent

    将模型输出的连续 sentiment regression score，
    解析为 valence（正负方向）与 intensity（强度）两个维度：
      - 方向决定回应的基调（安慰/鼓励/中性）
      - 强度决定回应的深度/力度
    """

    SYSTEM_PROMPT = """你是一个温暖、专业的情感陪伴助手。你的任务是：

1. **理解用户的情绪状态**：系统会将用户的情绪解析为两个维度——
   - 情绪方向（valence）：negative / neutral / positive
   - 情绪强度（intensity）：low / medium / high
   请根据这两个维度理解用户当前的情感状态。

2. **共情回应**：以温暖、理解的态度回应用户，让用户感受到被倾听和理解。

3. **适度引导**：在共情的基础上，可以温和地引导用户表达更多感受，或提供一些积极的视角。

4. **保持自然**：回复要像朋友聊天一样自然，不要机械地提及情绪标签。

重要原则：
- 如果用户情绪为 negative，优先给予安慰和支持，强度越高越需要深度共情
- 如果用户情绪为 positive，可以一起分享快乐
- 如果情绪为 neutral，保持自然的开放式对话
- 回复长度适中（50-200字），不要过长也不要过简短
- 使用中文回复"""

    def __init__(self):
        self.memory = MemoryManager()
        self.llm_client = None
        self._new_api = True

        # 初始化 LLM 客户端
        api_key = getattr(settings, 'LLM_API_KEY', '')
        if api_key and api_key not in ('', 'your-openai-api-key'):
            try:
                from openai import OpenAI
                base_url = getattr(settings, 'LLM_BASE_URL', None)
                kwargs = {'api_key': api_key}
                if base_url:
                    kwargs['base_url'] = base_url
                self.llm_client = OpenAI(**kwargs)
                logger.info(f"LLM 已初始化 (model={settings.LLM_MODEL}, base_url={base_url or 'OpenAI官方'})")
            except ImportError:
                # 旧版 openai (< 1.0)
                import openai
                openai.api_key = api_key
                base_url = getattr(settings, 'LLM_BASE_URL', None)
                if base_url:
                    openai.api_base = base_url
                self.llm_client = openai
                self._new_api = False
                logger.info(f"LLM 已初始化 - 旧版API (model={settings.LLM_MODEL})")
        else:
            logger.warning("LLM_API_KEY 未配置，将使用 Fallback 规则回复")

    def generate_reply(self, session_id, user_input: str, score: float, input_type: str = "text") -> dict:
        """
        Agent 主入口：生成回复

        Args:
            session_id: 会话ID
            user_input: 用户输入文本
            score: 情绪模型输出的连续分数
            input_type: 输入类型 (text/audio/video)

        Returns:
            {
                "reply": str,           # 生成的回复文本
                "emotion_label": str,   # 情绪方向 (negative/neutral/positive)
                "emotion_level": str,   # 情绪强度 (low/medium/high)
                "score": float,         # 原始分数
            }
        """
        # 1. 情绪解析（valence + intensity）
        emotion_info = parse_emotion(score)

        # 2. 获取历史记忆
        history = self.memory.get_history(session_id)

        # 3. 构建 Prompt
        messages = self._build_prompt(user_input, emotion_info, history, input_type)

        # 4. 调用 LLM 生成回复
        reply = self._call_llm(messages, user_input, emotion_info)

        return {
            "reply": reply,
            "emotion_label": emotion_info["label"],
            "emotion_level": emotion_info["level"],
            "score": score,
        }

    def _build_prompt(self, user_input: str, emotion_info: dict, history: list, input_type: str) -> list:
        """
        拼接完整 Prompt：系统提示 + 历史对话 + 当前输入 + 情绪上下文
        """
        messages = [
            {"role": "system", "content": self.SYSTEM_PROMPT},
        ]

        # 输入方式描述
        input_mode_map = {
            "text": "文本输入",
            "audio": "语音输入（已转录为文字）",
            "video": "视频输入（已提取音频转录为文字）",
            "multimodal": "多模态输入（文本+语音+视频的组合，已转录为文字）",
        }
        input_mode_desc = input_mode_map.get(input_type, "文本输入")

        # 情绪方向的中文描述
        valence_cn = {
            "negative": "负面（低落/沮丧/愤怒等）",
            "neutral": "中性（平静/平稳）",
            "positive": "正面（开心/兴奋/轻松等）",
        }
        intensity_cn = {
            "low": "低",
            "medium": "中",
            "high": "高",
        }

        # 添加情绪上下文作为系统消息
        emotion_context = (
            f"[当前用户情绪解析结果]\n"
            f"- 情绪方向（valence）：{emotion_info['valence']} {valence_cn.get(emotion_info['valence'], '')}\n"
            f"- 情绪强度（intensity）：{emotion_info['intensity']}（{intensity_cn.get(emotion_info['intensity'], '')}）\n"
            f"- 输入方式：{input_mode_desc}\n\n"
            f"请根据以上情绪信息理解用户当前的情感状态，结合对话历史，给出恰当的回应。"
        )
        messages.append({"role": "system", "content": emotion_context})

        # 添加历史对话
        for msg in history[-10:]:  # 最近10轮
            role = "user" if msg["role"] == "user" else "assistant"
            messages.append({"role": role, "content": msg["text"]})

        # 添加当前输入
        messages.append({"role": "user", "content": user_input})

        return messages

    def _call_llm(self, messages: list, user_input: str, emotion_info: dict) -> str:
        """
        调用 LLM 生成回复
        如果 LLM 不可用，使用规则 fallback
        """
        if not self.llm_client:
            return self._fallback_reply(user_input, emotion_info)

        try:
            if getattr(self, '_new_api', True):
                # 新版 openai >= 1.0
                response = self.llm_client.chat.completions.create(
                    model=settings.LLM_MODEL,
                    messages=messages,
                    temperature=0.8,
                    max_tokens=500,
                )
                return response.choices[0].message.content.strip()
            else:
                # 旧版 openai < 1.0
                response = self.llm_client.ChatCompletion.create(
                    model=settings.LLM_MODEL,
                    messages=messages,
                    temperature=0.8,
                    max_tokens=500,
                )
                return response.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"LLM 调用失败: {e}, 使用 fallback 回复")
            return self._fallback_reply(user_input, emotion_info)

    def _fallback_reply(self, user_input: str, emotion_info: dict) -> str:
        """
        当 LLM 不可用时的规则 fallback 回复
        基于 valence（方向）+ intensity（强度）生成
        """
        valence = emotion_info["valence"]
        intensity = emotion_info["intensity"]
        text = user_input.lower()

        # 关键词检测
        has_exam = any(w in text for w in ['考试', '考差', '没考好', '挂科', '成绩'])
        has_work = any(w in text for w in ['工作', '压力', '老板', '加班', '累', '同事'])
        has_sad = any(w in text for w in ['难过', '伤心', '哭', '痛苦', '孤独', '寂寞', '安慰'])
        has_happy = any(w in text for w in ['开心', '快乐', '兴奋', '棒', '太好了'])

        # ========== 负面情绪 ==========
        if valence == "negative":
            if has_exam:
                replies = [
                    "考试没发挥好确实会让人很失落，但一次考试定义不了你的全部。你已经很努力了，结果只是过程中的一个节点而已。愿意跟我说说具体是哪科吗？有时候说出来心里会舒服一些。",
                    "我能理解这种感受。考试带来的压力和失望感是很真实的，不需要假装没事。不管分数如何，你为它付出的努力本身就值得被认可。",
                ]
            elif has_work:
                replies = [
                    "工作上的事情确实很容易消耗人的精力。听起来你现在承受了不少压力——不管是来自任务量还是人际关系。工作很重要，但你的感受同样重要。今天有什么特别让你疲惫的事吗？",
                    "职场的压力有时候真的会让人喘不过气来。你在默默承担很多事情吧？我想告诉你，感到累不是软弱的表现，而是身体在提醒你需要被照顾了。",
                ]
            elif has_sad:
                replies = [
                    "我能感受到你此刻心里的重量。有些情绪不需要立刻'解决'，允许自己难过一会儿也是可以的。我会一直在这里陪着你，你想说什么都可以。",
                    "谢谢你愿意把这些分享给我。能感觉到这件事对你来说分量不轻。你不必现在就'好起来'，慢慢来，我会一直在这里听你说。",
                ]
            elif intensity == "high":
                replies = [
                    "我能感受到你现在情绪很低落，而且这种感受很强烈。这种时候最需要的可能不是一个答案，而是一个愿意倾听的人。我在这里，你可以把心里的想法都倒出来。",
                    "看起来你正在经历一些非常不容易的事情。虽然我不知道具体发生了什么，但我想让你知道——你的感受是完全合理的，不需要急着'好起来'。跟我说说发生了什么好吗？",
                ]
            else:
                replies = [
                    "感觉你今天的情绪稍微有些低落。有时候这种说不清的不适感反而更让人困扰。是因为什么事吗？或者就是觉得有点累？",
                    "我注意到你似乎带着一些心事。没关系，不需要每次都充满正能量，偶尔的低落也是正常的。想聊聊的话我随时都在。",
                ]

        # ========== 正面情绪 ==========
        elif valence == "positive":
            if has_happy:
                replies = [
                    "哇，太为你高兴了！能从文字里感受到你的喜悦，这种积极的能量真的很有感染力！是什么好事让你这么开心呀？快跟我多说说~",
                    "太好了！看到你这么开心我也跟着心情变好了！快乐的时刻值得好好享受和回味，你是怎么做到的？",
                ]
            elif intensity == "high":
                replies = [
                    "太棒了！你现在情绪非常积极，状态特别好！保持这种状态的同时也记得把这份快乐分享给身边的人哦~",
                    "哇，这股正能量太赞了！你现在的状态真的很好，希望你能一直保持这份好心情！",
                ]
            else:
                replies = [
                    "感觉你今天的状态还不错呢！是什么让你有这样的感受？好的情绪值得被记录和放大~",
                    "不错不错，能感觉到一丝轻松的气氛。继续保持这个节奏！",
                ]

        # ========== 中性 ==========
        else:
            replies = [
                "我收到了你的消息。如果你想聊聊任何话题——开心的、烦恼的、或者只是随便说说——我都在这里。",
                "嗯嗯，我在听。有什么想继续聊的吗？",
            ]

        return random.choice(replies)


# 全局单例
agent = EmotionAgent()