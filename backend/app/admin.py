from django.contrib import admin
from .models import Session, Message


@admin.register(Session)
class SessionAdmin(admin.ModelAdmin):
    list_display = ('session_id', 'user', 'title', 'created_at', 'updated_at')
    list_filter = ('user', 'created_at')
    search_fields = ('title', 'session_id')


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('id', 'session', 'role', 'score', 'emotion_label', 'input_type', 'created_at')
    list_filter = ('role', 'input_type', 'emotion_label')
    search_fields = ('text',)
