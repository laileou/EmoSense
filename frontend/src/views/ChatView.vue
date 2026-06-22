<template>
  <div class="chat-container">
    <!-- ========== 左侧边栏：会话列表 ========== -->
    <aside class="sidebar" :class="{ collapsed: sidebarCollapsed }">
      <div class="sidebar-header">
        <h2 class="logo">EmotionChat</h2>
        <div class="sidebar-actions">
          <button
            v-if="auth.isAuthenticated"
            class="home-btn"
            @click="goToProfile"
            title="个人中心"
          >
            &#9786;
          </button>
          <button
            class="new-chat-btn"
            @click="handleNewSession"
            title="新建对话"
          >
            <span>+</span>
          </button>
        </div>
      </div>

      <!-- 用户状态信息 -->
      <div v-if="auth.isAuthenticated" class="user-status">
        <span class="status-label">已登录</span>
        <span class="username">{{ auth.user.username }}</span>
      </div>
      <div v-else class="user-status guest">
        <span class="status-label">游客模式</span>
        <span class="hint">关闭后数据无法恢复</span>
      </div>

      <div class="session-list">
        <div
          v-for="session in store.sessions"
          :key="session.session_id"
          class="session-item"
          :class="{
            active: store.currentSessionId === session.session_id,
            favorite: session.is_favorite,
            empty: session.title === '新对话',
          }"
          @click="store.switchSession(session.session_id)"
        >
          <span class="session-title">{{ session.title }}</span>
          <div class="session-actions">
            <button
              class="fav-btn"
              :class="{ starred: session.is_favorite }"
              @click.stop="store.toggleFavorite(session.session_id)"
              title="收藏"
            >
              &#9733;
            </button>
            <button
              class="delete-btn"
              @click.stop="confirmDelete(session)"
              title="删除对话"
            >
              &times;
            </button>
          </div>
        </div>

        <div
          v-if="store.sessions.length === 0 && !store.loading"
          class="empty-sessions"
        >
          暂无对话，点击 + 开始新对话
        </div>
      </div>

      <!-- 底部菜单 -->
      <div class="sidebar-footer">
        <button
          v-if="!auth.isAuthenticated"
          class="login-btn"
          @click="goToAuth"
        >
          登录保存会话
        </button>
        <button
          v-if="!auth.isAuthenticated"
          class="admin-btn"
          @click="showAdminLogin = true"
          title="管理员登录"
        >
          &#9881; 管理员登录
        </button>
        <template v-if="auth.isAuthenticated">
          <button
            v-if="auth.isAdmin"
            class="workspace-btn"
            @click="goToAdmin"
            title="管理工作台"
          >
            &#9881; 工作台
          </button>
          <button class="logout-btn" @click="handleLogout">登出</button>
        </template>
      </div>
    </aside>

    <!-- ========== 右侧：聊天区域 ========== -->
    <main class="chat-main">
      <!-- 顶部栏 -->
      <header class="chat-header">
        <button
          class="toggle-sidebar"
          @click="sidebarCollapsed = !sidebarCollapsed"
        >
          &#9776;
        </button>
        <h3>{{ currentTitle }}</h3>
        <div class="header-spacer"></div>
      </header>

      <!-- 消息列表 -->
      <div class="messages-area" ref="messagesRef">
        <!-- 空状态 -->
        <div
          v-if="!store.currentSessionId || store.messages.length === 0"
          class="empty-state"
        >
          <div class="empty-icon">&#128172;</div>
          <p>你好，我是你的情感陪伴助手</p>
          <p class="sub">支持文本、语音、视频输入，我能理解你的情绪</p>
          <div class="quick-tips">
            <button
              v-for="tip in quickTips"
              :key="tip"
              class="tip-btn"
              @click="sendText(tip)"
            >
              {{ tip }}
            </button>
          </div>
        </div>

        <!-- 消息列表 -->
        <div v-else class="messages-list">
          <div
            v-for="(msg, index) in store.messages"
            :key="index"
            class="message-wrapper"
            :class="msg.role"
          >
            <div class="avatar" :class="msg.role">
              <svg
                v-if="msg.role === 'user'"
                class="avatar-icon"
                viewBox="0 0 24 24"
                width="20"
                height="20"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
                <circle cx="12" cy="7" r="4" />
              </svg>
              <svg
                v-else
                class="avatar-icon"
                viewBox="0 0 24 24"
                width="20"
                height="20"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <path
                  d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"
                />
              </svg>
            </div>
            <div class="message-content">
              <div class="bubble">
                <p v-if="msg.text" class="text">{{ msg.text }}</p>
                <!-- AI 消息展示情绪信息 -->
                <div
                  v-if="msg.role === 'assistant' && msg.emotion_label"
                  class="emotion-tag"
                >
                  <span class="emotion-label">{{ msg.emotion_label }}</span>
                  <span class="emotion-level" :class="msg.emotion_level">
                    {{
                      msg.emotion_level === "high"
                        ? "强"
                        : msg.emotion_level === "medium"
                          ? "中"
                          : "弱"
                    }}
                  </span>
                  <span class="score-bar">
                    <span
                      class="score-fill"
                      :style="{
                        width: Math.abs(msg.score || 0) * 50 + '%',
                        backgroundColor:
                          (msg.score || 0) >= 0 ? '#4caf50' : '#f44336',
                      }"
                    ></span>
                    <span class="score-value">{{
                      (msg.score || 0).toFixed(2)
                    }}</span>
                  </span>
                </div>
              </div>
              <!-- 附件标识（气泡外下方） -->
              <div
                v-if="
                  msg.role === 'user' &&
                  msg.input_type &&
                  msg.input_type !== 'text'
                "
                class="media-tag"
              >
                <svg
                  v-if="
                    msg.input_type === 'audio' ||
                    msg.input_type === 'multimodal'
                  "
                  class="media-icon"
                  viewBox="0 0 24 24"
                  width="12"
                  height="12"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2.5"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                >
                  <path
                    d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"
                  />
                  <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
                  <line x1="12" y1="19" x2="12" y2="23" />
                </svg>
                <span v-if="msg.input_type === 'audio'">语音消息</span>
                <svg
                  v-if="
                    msg.input_type === 'video' ||
                    msg.input_type === 'multimodal'
                  "
                  class="media-icon"
                  viewBox="0 0 24 24"
                  width="12"
                  height="12"
                  fill="none"
                  stroke="currentColor"
                  stroke-width="2.5"
                  stroke-linecap="round"
                  stroke-linejoin="round"
                >
                  <polygon points="23 7 16 12 23 17 23 7" />
                  <rect x="1" y="5" width="15" height="14" rx="2" ry="2" />
                </svg>
                <span v-if="msg.input_type === 'video'">视频消息</span>
                <span v-if="msg.input_type === 'multimodal'">多媒体消息</span>
              </div>
              <span class="time">{{ formatTime(msg.created_at) }}</span>
            </div>
          </div>

          <!-- 正在输入指示器 -->
          <div v-if="store.sending" class="message-wrapper assistant">
            <div class="avatar assistant">
              <svg
                class="avatar-icon"
                viewBox="0 0 24 24"
                width="20"
                height="20"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <path
                  d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"
                />
              </svg>
            </div>
            <div class="message-content">
              <div class="bubble typing">
                <span class="dot"></span>
                <span class="dot"></span>
                <span class="dot"></span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- ========== 输入区域（多模态）========== -->
      <div class="input-area">
        <!-- 发送成功提示 -->
        <transition name="toast">
          <div
            v-if="sendSuccess"
            class="toast success"
            @click="sendSuccess = false"
          >
            &#10003; 发送成功
          </div>
        </transition>
        <!-- 发送失败提示 -->
        <transition name="toast">
          <div v-if="sendError" class="toast error" @click="sendError = null">
            &#10007; {{ sendError }}
          </div>
        </transition>
        <!-- 文件预览（支持多个文件） -->
        <div v-if="audioFile || videoFile" class="file-preview-list">
          <div v-if="audioFile" class="file-preview-item audio">
            <svg
              class="media-icon"
              viewBox="0 0 24 24"
              width="14"
              height="14"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z" />
              <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
              <line x1="12" y1="19" x2="12" y2="23" />
            </svg>
            <span class="file-name">{{ audioFile.name }}</span>
            <button @click="audioFile = null">&times;</button>
          </div>
          <div v-if="videoFile" class="file-preview-item video">
            <svg
              class="media-icon"
              viewBox="0 0 24 24"
              width="14"
              height="14"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
            >
              <polygon points="23 7 16 12 23 17 23 7" />
              <rect x="1" y="5" width="15" height="14" rx="2" ry="2" />
            </svg>
            <span class="file-name">{{ videoFile.name }}</span>
            <button @click="videoFile = null">&times;</button>
          </div>
        </div>

        <div class="input-row">
          <!-- 多模态按钮 -->
          <div class="input-actions">
            <label class="action-btn" title="发送语音">
              <input
                type="file"
                accept="audio/*"
                @change="onAudioSelect"
                style="display: none"
              />
              <svg
                class="icon-audio"
                viewBox="0 0 24 24"
                width="20"
                height="20"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <path
                  d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"
                />
                <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
                <line x1="12" y1="19" x2="12" y2="23" />
              </svg>
            </label>
            <label class="action-btn" title="发送视频">
              <input
                type="file"
                accept="video/*"
                @change="onVideoSelect"
                style="display: none"
              />
              <svg
                class="icon-video"
                viewBox="0 0 24 24"
                width="20"
                height="20"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
              >
                <polygon points="23 7 16 12 23 17 23 7" />
                <rect x="1" y="5" width="15" height="14" rx="2" ry="2" />
              </svg>
            </label>
          </div>

          <!-- 文本输入框 -->
          <input
            ref="textInput"
            v-model="inputText"
            type="text"
            class="text-input"
            placeholder="输入消息... (支持文本 + 语音 + 视频)"
            @keydown.enter.exact="handleSend"
            :disabled="store.sending"
          />

          <!-- 发送按钮 -->
          <button
            class="send-btn"
            @click="handleSend"
            :disabled="
              store.sending || (!inputText.trim() && !audioFile && !videoFile)
            "
          >
            {{ store.sending ? "..." : "发送" }}
          </button>
        </div>
      </div>
    </main>

    <!-- 管理员登录模态框 -->
    <div
      v-if="showAdminLogin"
      class="modal-overlay"
      @click.self="showAdminLogin = false"
    >
      <div class="modal-card">
        <h3 class="modal-title">管理员登录</h3>
        <div class="modal-form">
          <div class="form-group">
            <label>账号</label>
            <input
              v-model="adminUsername"
              type="text"
              placeholder="请输入管理员账号"
              @keyup.enter="submitAdminLogin"
            />
          </div>
          <div class="form-group">
            <label>密码</label>
            <input
              v-model="adminPassword"
              type="password"
              placeholder="请输入管理员密码"
              @keyup.enter="submitAdminLogin"
            />
          </div>
          <div v-if="adminError" class="admin-error">{{ adminError }}</div>
          <button
            class="admin-submit-btn"
            @click="submitAdminLogin"
            :disabled="adminLogging"
          >
            {{ adminLogging ? "登录中..." : "登录" }}
          </button>
        </div>
        <button class="modal-close" @click="showAdminLogin = false">
          &times;
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, nextTick, onMounted } from "vue";
import { useRouter, useRoute } from "vue-router";
import { useChatStore } from "../store/chat";
import { useAuth } from "../store/auth.js";

const router = useRouter();
const route = useRoute();
const store = useChatStore();
const auth = useAuth();

const sidebarCollapsed = ref(false);
const inputText = ref("");
const audioFile = ref(null);
const videoFile = ref(null);
const messagesRef = ref(null);
const textInput = ref(null);

// 管理员登录模态框
const showAdminLogin = ref(false);
const sendSuccess = ref(false);
const sendError = ref(null);
const adminUsername = ref("");
const adminPassword = ref("");
const adminError = ref(null);
const adminLogging = ref(false);

const quickTips = ["我今天心情不太好", "工作压力好大啊", "分享一件开心的事"];

const currentTitle = computed(() => {
  if (!store.currentSessionId) return "EmotionChat";
  return store.currentSession?.title || "对话中";
});

// ========== 初始化 ==========
onMounted(() => {
  // 如果URL中有session参数，则加载该会话
  const sessionId = route.query.session;
  if (sessionId) {
    store.switchSession(sessionId);
  }
  store.loadSessions();

  // 自动focus输入框
  if (textInput.value) {
    textInput.value.focus();
  }
});

// ========== 操作方法 ==========

async function handleNewSession() {
  // 如果已有空对话（标题为"新对话"），跳转到它，不重复创建
  const existingEmpty = store.sessions.find((s) => s.title === "新对话");
  if (existingEmpty) {
    await store.switchSession(existingEmpty.session_id);
  } else {
    store.currentSessionId = null;
    store.messages = [];
    await store.newSession();
  }
  await nextTick();
  if (textInput.value) textInput.value.focus();
}

function confirmDelete(session) {
  if (confirm(`确认删除会话「${session.title}」？\n此操作不可恢复。`)) {
    store.removeSession(session.session_id);
  }
}

function goToAuth() {
  router.push("/auth");
}

function goToProfile() {
  router.push("/profile");
}

function goToAdmin() {
  router.push("/admin");
}

async function handleLogout() {
  if (confirm("确定要登出吗？")) {
    await auth.logout();
    store.clearSessions();
    router.push("/chat");
  }
}

async function submitAdminLogin() {
  adminError.value = null;
  if (!adminUsername.value || !adminPassword.value) {
    adminError.value = "请输入账号和密码";
    return;
  }
  adminLogging.value = true;
  try {
    await auth.login(adminUsername.value, adminPassword.value);
    // 登录后检查是否为管理员
    if (!auth.user?.is_staff) {
      await auth.logout();
      adminError.value = "非管理员无法登录";
      return;
    }
    showAdminLogin.value = false;
    adminUsername.value = "";
    adminPassword.value = "";
    router.push("/admin");
  } catch (e) {
    adminError.value = "登录失败: " + (e.response?.data?.error || e.message);
  } finally {
    adminLogging.value = false;
  }
}

function onAudioSelect(e) {
  const file = e.target.files[0];
  if (file) {
    audioFile.value = file;
    e.target.value = "";
  }
}

function onVideoSelect(e) {
  const file = e.target.files[0];
  if (file) {
    videoFile.value = file;
    e.target.value = "";
  }
}

async function handleSend() {
  const text = inputText.value.trim();

  if (!text && !audioFile.value && !videoFile.value) return;

  try {
    const data = {};
    if (text) data.text = text;
    if (audioFile.value) data.audio = audioFile.value;
    if (videoFile.value) data.video = videoFile.value;

    await store.sendMessage(data);

    // 清空输入
    inputText.value = "";
    audioFile.value = null;
    videoFile.value = null;

    // 显示成功提示
    sendSuccess.value = true;
    sendError.value = null;
    setTimeout(() => {
      sendSuccess.value = false;
    }, 2500);

    // 滚动到底部
    await nextTick();
    scrollToBottom();
  } catch (e) {
    sendError.value = e.response?.data?.error || e.message || "发送失败";
    sendSuccess.value = false;
    // 错误提示也自动消失
    setTimeout(() => {
      sendError.value = null;
    }, 4000);
    console.error("发送失败:", e);
  }
}

function sendText(text) {
  inputText.value = text;
  handleSend();
}

// ========== 工具函数 ==========

function formatTime(isoStr) {
  if (!isoStr) return "";
  const d = new Date(isoStr);
  return `${d.getHours().toString().padStart(2, "0")}:${d.getMinutes().toString().padStart(2, "0")}`;
}

function scrollToBottom() {
  if (messagesRef.value) {
    messagesRef.value.scrollTop = messagesRef.value.scrollHeight;
  }
}
</script>

<style scoped>
.chat-container {
  display: flex;
  width: 100%;
  height: 100vh;
  overflow: hidden;
}

/* ========== 侧边栏 ========== */
.sidebar {
  width: 280px;
  min-width: 280px;
  background: #e8ebf2;
  color: #444;
  display: flex;
  flex-direction: column;
  transition: margin-left 0.3s ease;
}
.sidebar.collapsed {
  margin-left: -280px;
}

.sidebar-header {
  padding: 16px 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid #e2e4ea;
}
.logo {
  font-size: 18px;
  font-weight: 700;
  color: #333;
  margin: 0;
}
.sidebar-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}
.home-btn {
  width: 32px;
  height: 32px;
  border-radius: 8px;
  border: 1px solid #ddd;
  background: #fff;
  color: #666;
  cursor: pointer;
  font-size: 16px;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s;
}
.home-btn:hover {
  border-color: #6366f1;
  color: #6366f1;
  background: rgba(255, 255, 255, 0.05);
}
.new-chat-btn {
  width: 32px;
  height: 32px;
  border-radius: 8px;
  border: 1px dashed #ccc;
  background: #fff;
  color: #888;
  cursor: pointer;
  font-size: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s;
}
.new-chat-btn:hover {
  border-color: #6366f1;
  color: #6366f1;
}

/* 用户状态 */
.user-status {
  padding: 12px 16px;
  margin: 0 8px 12px 8px;
  background: #fff;
  border-radius: 8px;
  font-size: 12px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
}
.user-status.guest {
  background: #fef2f2;
  border: 1px solid #fecaca;
}
.status-label {
  font-weight: 600;
  color: #333;
}
.user-status.guest .status-label {
  color: #dc2626;
}
.username {
  color: #888;
  font-size: 11px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.hint {
  color: #999;
  font-size: 11px;
}

.session-list {
  flex: 1;
  overflow-y: auto;
  padding: 8px;
}
.session-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 14px;
  border-radius: 10px;
  cursor: pointer;
  transition: background 0.15s;
  margin-bottom: 4px;
  background: #fff;
  border: 1px solid #e8e8e8;
}
.session-item:hover {
  background: rgba(99, 102, 241, 0.08);
  border-color: rgba(99, 102, 241, 0.2);
}
.session-item.active {
  background: rgba(99, 102, 241, 0.12);
  border-color: rgba(99, 102, 241, 0.3);
}
.session-item.favorite {
  border-color: transparent;
}
.session-item.favorite.active {
  background: rgba(99, 102, 241, 0.12);
}
.session-item.empty {
  border-color: #6366f1;
  background: #eef2ff;
  border-width: 1.5px;
}
.session-title {
  font-size: 14px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  flex: 1;
  margin-right: 8px;
}
.session-actions {
  display: flex;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
}
.fav-btn {
  background: none;
  border: none;
  color: #ddd;
  cursor: pointer;
  font-size: 16px;
  padding: 0 4px;
  transition: all 0.15s;
  line-height: 1;
}
.fav-btn:hover {
  color: #f59e0b;
}
.fav-btn.starred {
  color: #f59e0b;
}
.delete-btn {
  opacity: 0;
  background: none;
  border: none;
  color: #888;
  cursor: pointer;
  font-size: 18px;
  padding: 0 4px;
  transition: opacity 0.15s;
}
.session-item:hover .delete-btn {
  opacity: 1;
}
.delete-btn:hover {
  color: #f44336;
}

.empty-sessions {
  text-align: center;
  color: #666;
  padding: 40px 16px;
  font-size: 13px;
}

/* 侧边栏底部菜单 */
.sidebar-footer {
  padding: 12px 8px;
  border-top: 1px solid #e2e4ea;
}
.login-btn,
.logout-btn,
.admin-btn,
.workspace-btn {
  width: 100%;
  padding: 10px 12px;
  border: 1px solid #ddd;
  background: #fff;
  color: #555;
  border-radius: 6px;
  cursor: pointer;
  font-size: 13px;
  font-weight: 600;
  transition: all 0.2s;
}
.login-btn:hover {
  border-color: #667eea;
  color: #667eea;
  background: rgba(102, 126, 234, 0.1);
}
.logout-btn:hover {
  border-color: #f44336;
  color: #f44336;
  background: rgba(244, 67, 54, 0.1);
}
.admin-btn:hover {
  border-color: #ff9800;
  color: #ff9800;
  background: rgba(255, 152, 0, 0.1);
}
.workspace-btn:hover {
  border-color: #6366f1;
  color: #6366f1;
  background: rgba(99, 102, 241, 0.1);
}

/* ========== 主聊天区 ========== */
.chat-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  background: #fff;
  min-width: 0;
}

.chat-header {
  display: flex;
  align-items: center;
  padding: 12px 24px;
  border-bottom: 1px solid #e8e8e8;
  gap: 12px;
}
.toggle-sidebar {
  background: none;
  border: none;
  font-size: 20px;
  cursor: pointer;
  color: #666;
  padding: 4px 8px;
  border-radius: 6px;
}
.toggle-sidebar:hover {
  background: #f0f0f0;
}
.chat-header h3 {
  font-size: 16px;
  font-weight: 600;
  color: #333;
}
.header-spacer {
  flex: 1;
}

/* ========== 消息区 ========== */
.messages-area {
  flex: 1;
  overflow-y: auto;
  padding: 24px;
}

/* 发送提示 Toast */
.toast {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 18px;
  border-radius: 10px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  margin-bottom: 8px;
  animation: toastIn 0.3s ease;
}
.toast.success {
  background: #dcfce7;
  color: #166534;
  border: 1px solid #bbf7d0;
}
.toast.error {
  background: #fee2e2;
  color: #991b1b;
  border: 1px solid #fecaca;
}
.toast-enter-active {
  animation: toastIn 0.3s ease;
}
.toast-leave-active {
  animation: toastOut 0.25s ease;
}
@keyframes toastIn {
  from {
    opacity: 0;
    transform: translateY(-10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
@keyframes toastOut {
  from {
    opacity: 1;
    transform: translateY(0);
  }
  to {
    opacity: 0;
    transform: translateY(-10px);
  }
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: #999;
}
.empty-icon {
  font-size: 64px;
  margin-bottom: 16px;
}
.empty-state p {
  font-size: 18px;
  margin-bottom: 8px;
  color: #666;
}
.empty-state .sub {
  font-size: 14px;
  color: #aaa;
  margin-bottom: 32px;
}
.quick-tips {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  justify-content: center;
}
.tip-btn {
  padding: 10px 20px;
  border: 1px solid #ddd;
  border-radius: 20px;
  background: #fafafa;
  cursor: pointer;
  font-size: 14px;
  color: #555;
  transition: all 0.2s;
}
.tip-btn:hover {
  border-color: #6366f1;
  color: #6366f1;
  background: #eef2ff;
}

.messages-list {
  max-width: 800px;
  margin: 0 auto;
}

.message-wrapper {
  display: flex;
  gap: 12px;
  margin-bottom: 24px;
}
.message-wrapper.user {
  flex-direction: row-reverse;
}

.avatar {
  width: 38px;
  height: 38px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.avatar-icon {
  display: block;
}
.message-wrapper.user .avatar {
  background: #6366f1;
  color: #fff;
}
.message-wrapper.assistant .avatar {
  background: #fef2f2;
  color: #e11d48;
}

.bubble {
  max-width: 70%;
  padding: 12px 18px;
  border-radius: 18px;
  line-height: 1.6;
  font-size: 15px;
}
.media-tag {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 10px;
  border-radius: 6px;
  font-size: 11px;
  font-weight: 600;
  margin-top: 4px;
  white-space: nowrap;
  line-height: 1.6;
  background: rgba(99, 102, 241, 0.08);
  color: #6366f1;
  border: 1px solid rgba(99, 102, 241, 0.15);
}
.media-icon {
  display: block;
  flex-shrink: 0;
}
.message-wrapper.user .bubble {
  background: #6366f1;
  color: #fff;
  border-top-right-radius: 4px;
  width: fit-content;
  max-width: none;
}
.message-wrapper.assistant .bubble {
  background: #f3f4f6;
  color: #333;
  border-top-left-radius: 4px;
}

.bubble .text {
  word-break: break-word;
  white-space: pre-wrap;
}

.time {
  font-size: 11px;
  color: #bbb;
  margin-top: 4px;
  display: block;
}
.message-wrapper.user .time {
  text-align: right;
}

/* 情绪标签 */
.emotion-tag {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-top: 8px;
  padding: 4px 10px;
  background: rgba(0, 0, 0, 0.04);
  border-radius: 12px;
  font-size: 12px;
  flex-wrap: wrap;
}
.emotion-label {
  font-weight: 600;
  color: #444;
}
.emotion-level {
  padding: 1px 8px;
  border-radius: 8px;
  font-size: 11px;
  font-weight: 500;
}
.emotion.level-high {
  background: #fee2e2;
  color: #dc2626;
}
.emotion.level-medium {
  background: #fef3c7;
  color: #d97706;
}
.emotion.level-low {
  background: #dcfce7;
  color: #16a34a;
}

.score-bar {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  margin-left: 4px;
}
.score-fill {
  height: 6px;
  width: 40px;
  border-radius: 3px;
  display: inline-block;
  transition: width 0.5s ease;
}
.score-value {
  font-family: monospace;
  font-size: 11px;
  color: #888;
}

/* 打字动画 */
.typing {
  display: flex;
  gap: 5px;
  padding: 16px 22px !important;
  min-width: 80px;
}
.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #aaa;
  animation: bounce 1.4s infinite both;
}
.dot:nth-child(2) {
  animation-delay: 0.2s;
}
.dot:nth-child(3) {
  animation-delay: 0.4s;
}
@keyframes bounce {
  0%,
  80%,
  100% {
    transform: scale(0.6);
    opacity: 0.4;
  }
  40% {
    transform: scale(1);
    opacity: 1;
  }
}

/* ========== 输入区 ========== */
.input-area {
  padding: 16px 24px;
  border-top: 1px solid #e8e8e8;
  background: #fafafa;
}

.file-preview-list {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 8px;
}
.file-preview-item {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 10px;
  border-radius: 8px;
  font-size: 12px;
  max-width: 220px;
}
.file-preview-item.audio {
  background: #eef2ff;
  color: #4f46e5;
  border: 1px solid #c7d2fe;
}
.file-preview-item.video {
  background: #fef2f2;
  color: #dc2626;
  border: 1px solid #fecaca;
}
.file-preview-item .file-name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.file-preview-item button {
  background: none;
  border: none;
  cursor: pointer;
  font-size: 14px;
  color: #999;
  flex-shrink: 0;
  padding: 0 2px;
}
.file-preview-item button:hover {
  color: #f44336;
}

.input-row {
  display: flex;
  align-items: center;
  gap: 10px;
}

.input-actions {
  display: flex;
  gap: 4px;
}
.action-btn {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  border: 1px solid #ddd;
  background: #fff;
  cursor: pointer;
  font-size: 18px;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s;
}
.action-btn:hover {
  border-color: #6366f1;
  background: #eef2ff;
}

.text-input {
  flex: 1;
  height: 44px;
  border: 1px solid #ddd;
  border-radius: 12px;
  padding: 0 16px;
  font-size: 15px;
  outline: none;
  transition: border-color 0.2s;
  background: #fff;
}
.text-input:focus {
  border-color: #6366f1;
  box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.1);
}
.text-input:disabled {
  background: #f5f5f5;
}

.send-btn {
  height: 44px;
  padding: 0 22px;
  border-radius: 12px;
  border: none;
  background: #6366f1;
  color: #fff;
  font-size: 15px;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s;
  white-space: nowrap;
}
.send-btn:hover:not(:disabled) {
  background: #4f46e5;
}
.send-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

/* ========== 管理员登录模态框 ========== */
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}
.modal-card {
  background: #fff;
  border-radius: 12px;
  padding: 32px;
  width: 360px;
  max-width: 90vw;
  position: relative;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.2);
}
.modal-title {
  font-size: 20px;
  font-weight: 700;
  color: #333;
  margin: 0 0 24px 0;
  text-align: center;
}
.modal-close {
  position: absolute;
  top: 12px;
  right: 12px;
  background: none;
  border: none;
  font-size: 22px;
  color: #999;
  cursor: pointer;
  padding: 4px 8px;
  line-height: 1;
}
.modal-close:hover {
  color: #333;
}
.modal-form .form-group {
  margin-bottom: 16px;
}
.modal-form .form-group label {
  display: block;
  font-size: 14px;
  color: #555;
  margin-bottom: 6px;
}
.modal-form .form-group input {
  width: 100%;
  padding: 10px 12px;
  border: 1px solid #ddd;
  border-radius: 6px;
  font-size: 14px;
  box-sizing: border-box;
  outline: none;
  transition: border-color 0.2s;
}
.modal-form .form-group input:focus {
  border-color: #ff9800;
  box-shadow: 0 0 0 3px rgba(255, 152, 0, 0.1);
}
.admin-error {
  background: #ffebee;
  color: #c62828;
  padding: 10px 12px;
  border-radius: 6px;
  margin-bottom: 16px;
  font-size: 13px;
}
.admin-submit-btn {
  width: 100%;
  padding: 12px;
  background: #6366f1;
  color: #fff;
  border: none;
  border-radius: 6px;
  font-size: 15px;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s;
}
.admin-submit-btn:hover:not(:disabled) {
  background: #4f46e5;
}
.admin-submit-btn:disabled {
  opacity: 0.7;
  cursor: not-allowed;
}
</style>
