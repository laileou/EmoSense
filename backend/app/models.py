import uuid

from django.db import models
from django.contrib.auth.models import User


class Session(models.Model):
    """会话 - 一条聊天记录的容器"""
    session_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sessions')
    title = models.CharField(max_length=200, default='新对话')
    is_favorite = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        return f"{self.title} ({self.session_id})"


class Message(models.Model):
    """消息 - 单条对话记录"""
    ROLE_CHOICES = [
        ('user', '用户'),
        ('assistant', '助手'),
    ]

    id = models.BigAutoField(primary_key=True)
    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name='messages')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    text = models.TextField()
    # 情绪相关字段
    score = models.FloatField(null=True, blank=True)  # 模型输出的连续情绪分数
    emotion_label = models.CharField(max_length=50, null=True, blank=True)  # 映射后的情绪标签
    emotion_level = models.CharField(max_length=20, null=True, blank=True)  # high/medium/low
    # 输入类型
    input_type = models.CharField(max_length=20, default='text')  # text/audio/video
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"[{self.role}] {self.text[:30]}"
