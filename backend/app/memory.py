"""
Memory 记忆模块 - 多轮对话历史管理
负责存储和检索会话的对话记录
"""

from .models import Session, Message


class MemoryManager:
    """
    对话记忆管理器
    提供 Session 级别的消息存取接口
    """

    def get_history(self, session_id, limit: int = 50) -> list[dict]:
        """
        获取某个会话的历史对话记录

        Returns:
            [{"role": "user|assistant", "text": "..."}, ...]
        """
        messages = Message.objects.filter(session_id=session_id).order_by('created_at')[:limit]
        return [
            {"role": msg.role, "text": msg.text}
            for msg in messages
        ]

    def save_message(self, session_id, role: str, text: str, **kwargs) -> Message:
        """
        保存一条消息到会话中

        Args:
            session_id: 会话ID
            role: user / assistant
            text: 消息文本
            **kwargs: 其他字段 (score, emotion_label, emotion_level, input_type)

        Returns:
            创建的 Message 对象
        """
        session = Session.objects.get(session_id=session_id)
        message = Message.objects.create(
            session=session,
            role=role,
            text=text,
            **kwargs,
        )
        # 更新会话时间戳
        session.save(update_fields=['updated_at'])
        return message

    def get_session_messages(self, session_id) -> list[dict]:
        """
        获取会话的所有消息（含元数据，用于前端展示）
        """
        messages = Message.objects.filter(session_id=session_id).order_by('created_at')
        return [
            {
                "id": msg.id,
                "role": msg.role,
                "text": msg.text,
                "score": msg.score,
                "emotion_label": msg.emotion_label,
                "emotion_level": msg.emotion_level,
                "input_type": msg.input_type,
                "created_at": msg.created_at.isoformat(),
            }
            for msg in messages
        ]
