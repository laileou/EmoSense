import { defineStore } from "pinia";
import { ref, computed } from "vue";
import * as api from "../api";
import { useAuth } from "./auth.js";

export const useChatStore = defineStore("chat", () => {
  const auth = useAuth();

  // ========== 状态 ==========
  const sessions = ref([]);
  const currentSessionId = ref(null);
  const messages = ref([]);
  const loading = ref(false);
  const sending = ref(false);
  const userId = ref("default_user");

  // ========== 计算属性 ==========
  const currentSession = computed(() =>
    sessions.value.find((s) => s.session_id === currentSessionId.value),
  );

  // ========== 会话操作 ==========

  /** 加载会话列表 */
  async function loadSessions() {
    loading.value = true;
    try {
      if (auth.isAuthenticated) {
        const res = await api.getUserSessions();
        sessions.value = (res.data || []).map((s) => ({
          ...s,
          is_favorite: !!s.is_favorite,
        }));
      } else {
        // 游客模式：从 sessionStorage 恢复
        const saved = sessionStorage.getItem("guestSessions");
        sessions.value = saved ? JSON.parse(saved) : [];
      }
    } catch (e) {
      console.error("加载会话列表失败:", e);
    } finally {
      loading.value = false;
    }
  }

  /** 保存游客会话到 sessionStorage */
  function saveGuestSessions() {
    if (!auth.isAuthenticated) {
      sessionStorage.setItem("guestSessions", JSON.stringify(sessions.value));
    }
  }

  /** 创建新会话并切换到它 */
  async function newSession(title = "新对话") {
    try {
      let res;
      if (auth.isAuthenticated) {
        res = await api.createUserSession({ title });
      } else {
        res = await api.createSession({ user_id: userId.value, title });
      }

      const session = res.data;
      sessions.value.unshift(session);
      saveGuestSessions();

      await switchSession(session.session_id);
      return session;
    } catch (e) {
      console.error("创建会话失败:", e);
      throw e;
    }
  }

  /** 切换到指定会话，加载消息 */
  async function switchSession(sessionId) {
    currentSessionId.value = sessionId;
    messages.value = [];
    if (!sessionId) return;

    loading.value = true;
    try {
      const res = await api.getSessionDetail(sessionId);
      messages.value = res.data.messages || [];
    } catch (e) {
      console.error("加载消息失败:", e);
    } finally {
      loading.value = false;
    }
  }

  /** 删除会话 */
  async function removeSession(sessionId) {
    if (!confirm("确认删除该会话？\n此操作不可恢复。")) return;
    try {
      await api.deleteSession(sessionId);
      sessions.value = sessions.value.filter((s) => s.session_id !== sessionId);
      saveGuestSessions();

      if (currentSessionId.value === sessionId) {
        currentSessionId.value = null;
        messages.value = [];
      }
    } catch (e) {
      console.error("删除会话失败:", e);
    }
  }

  /** 切换收藏 */
  async function toggleFavorite(sessionId) {
    if (!auth.isAuthenticated) {
      alert("请先登录才能收藏会话");
      return;
    }

    const idx = sessions.value.findIndex((s) => s.session_id === sessionId);
    if (idx < 0) return;

    const newVal = !sessions.value[idx].is_favorite;
    // 替换整个对象触发响应式
    sessions.value[idx] = { ...sessions.value[idx], is_favorite: newVal };

    try {
      const res = await api.toggleFavorite(sessionId);
      sessions.value[idx] = {
        ...sessions.value[idx],
        is_favorite: res.data.is_favorite,
      };
    } catch (e) {
      sessions.value[idx] = { ...sessions.value[idx], is_favorite: !newVal };
      console.error("切换收藏失败:", e);
      alert("收藏失败，请重试");
    }
  }

  /** 清空会话列表 */
  function clearSessions() {
    sessions.value = [];
    currentSessionId.value = null;
    messages.value = [];
    sessionStorage.removeItem("guestSessions");
  }

  /** 更新本地会话标题 */
  function updateSessionTitle(sessionId, newTitle) {
    const session = sessions.value.find((s) => s.session_id === sessionId);
    if (session && session.title === "新对话") {
      session.title = newTitle;
      saveGuestSessions();
    }
  }

  // ========== 消息操作 ==========

  /** 发送消息（文本/音频/视频/多模态）*/
  async function sendMessage(data) {
    if (!currentSessionId.value) {
      await newSession();
    }

    sending.value = true;
    try {
      // 确定输入类型标签
      const hasAudio = !!data.audio;
      const hasVideo = !!data.video;
      const hasText = !!data.text;
      let inputType = "text";
      if (hasAudio && hasVideo) inputType = "multimodal";
      else if (hasVideo) inputType = "video";
      else if (hasAudio) inputType = "audio";

      // 构建显示文本（有媒体标签时不需要额外文字）
      let displayText = data.text || "";
      // 纯媒体发送（无文字）时文本留空，由 media-tag 展示类型
      if (hasAudio && !hasText && !displayText) {
        // audio only - media-tag 会显示"语音消息"
      }
      if (hasVideo && !hasText && !displayText) {
        // video only - media-tag 会显示"视频消息"
      }

      // 乐观添加用户消息到界面
      const userMsg = {
        role: "user",
        text: displayText,
        input_type: inputType,
        created_at: new Date().toISOString(),
      };
      messages.value.push(userMsg);

      const res = await api.sendMessage({
        sessionId: currentSessionId.value,
        ...data,
      });

      // 添加 AI 回复
      const aiMsg = {
        role: "assistant",
        text: res.data.reply,
        score: res.data.score,
        emotion_label: res.data.emotion_label,
        emotion_level: res.data.emotion_level,
        created_at: new Date().toISOString(),
      };
      messages.value.push(aiMsg);

      // 同步更新会话标题（后端在首条消息后更新了标题）
      if (res.data.session_title) {
        updateSessionTitle(currentSessionId.value, res.data.session_title);
      }

      // 已登录用户重新拉取列表以同步标题
      if (auth.isAuthenticated) {
        await loadSessions();
      }

      return res.data;
    } catch (e) {
      console.error("发送消息失败:", e);
      messages.value.pop();
      throw e;
    } finally {
      sending.value = false;
    }
  }

  return {
    sessions,
    currentSessionId,
    messages,
    loading,
    sending,
    userId,
    currentSession,
    loadSessions,
    newSession,
    switchSession,
    removeSession,
    toggleFavorite,
    clearSessions,
    sendMessage,
  };
});
