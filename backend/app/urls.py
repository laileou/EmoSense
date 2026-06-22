"""
App URL 路由配置
"""

from django.urls import path
from .views import (
    # 会话管理（游客模式）
    SessionCreateView,
    SessionListView,
    SessionDetailView,
    SessionDeleteView,
    # 聊天
    ChatView,
    # 用户认证
    UserRegisterView,
    UserLoginView,
    UserLogoutView,
    UserDetailView,
    # 已登录用户的会话管理
    UserSessionListView,
    UserSessionCreateView,
    UserFavoriteSessionsView,
    SessionFavoriteToggleView,
    # 个人中心
    UserEmotionStatsView,
    # 管理端
    AdminDashboardView,
    AdminSessionListView,
    AdminSessionDeleteView,
    AdminMessageListView,
    AdminMessageDeleteView,
    AdminModelStatusView,
)

urlpatterns = [
    # ===== 用户认证 =====
    path('auth/register', UserRegisterView.as_view(), name='user-register'),
    path('auth/login', UserLoginView.as_view(), name='user-login'),
    path('auth/logout', UserLogoutView.as_view(), name='user-logout'),
    path('auth/me', UserDetailView.as_view(), name='user-detail'),

    # ===== 会话管理（游客模式） =====
    path('session/new', SessionCreateView.as_view(), name='session-create'),
    path('sessions', SessionListView.as_view(), name='session-list'),
    path('session/<uuid:session_id>', SessionDetailView.as_view(), name='session-detail'),
    path('session/<uuid:session_id>/delete', SessionDeleteView.as_view(), name='session-delete'),

    # ===== 已登录用户的会话管理 =====
    path('user/sessions', UserSessionListView.as_view(), name='user-session-list'),
    path('user/session/new', UserSessionCreateView.as_view(), name='user-session-create'),
    path('user/sessions/favorites', UserFavoriteSessionsView.as_view(), name='user-favorite-sessions'),
    path('session/<uuid:session_id>/favorite', SessionFavoriteToggleView.as_view(), name='session-favorite-toggle'),

    # ===== 个人中心（情绪统计） =====
    path('user/emotion-stats', UserEmotionStatsView.as_view(), name='user-emotion-stats'),

    # ===== 聊天（核心接口） =====
    path('chat', ChatView.as_view(), name='chat'),

    # ===== 管理端 =====
    path('admin/dashboard', AdminDashboardView.as_view(), name='admin-dashboard'),
    path('admin/sessions', AdminSessionListView.as_view(), name='admin-sessions'),
    path('admin/session/<uuid:session_id>/delete', AdminSessionDeleteView.as_view(), name='admin-session-delete'),
    path('admin/messages', AdminMessageListView.as_view(), name='admin-messages'),
    path('admin/message/<int:pk>/delete', AdminMessageDeleteView.as_view(), name='admin-message-delete'),
    path('admin/model-status', AdminModelStatusView.as_view(), name='admin-model-status'),
]
