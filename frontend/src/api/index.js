import axios from "axios";

const api = axios.create({
  baseURL: "/api",
  timeout: 60000,
});

// 请求拦截器：自动带 token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) {
    config.headers.Authorization = `Token ${token}`;
  }
  return config;
});

// ==================== 认证 ====================

/** 注册 */
export function register(data) {
  return api.post("/auth/register", data);
}

/** 登录 */
export function login(data) {
  return api.post("/auth/login", data);
}

/** 登出 */
export function logout() {
  return api.post("/auth/logout");
}

/** 获取当前用户信息 */
export function getUserInfo() {
  return api.get("/auth/me");
}

// ==================== 个人中心（情绪统计）====================

/** 获取用户情绪统计数据 */
export function getEmotionStats(params = {}) {
  return api.get("/user/emotion-stats", { params });
}

/** 获取用户情绪历史（用于图表）*/
export function getEmotionHistory(days = 30) {
  return api.get(`/user/emotion-history?days=${days}`);
}

// ==================== 会话管理 ====================

/** 创建新会话（游客用）*/
export function createSession(data = {}) {
  return api.post("/session/new", data);
}

/** 获取会话列表（游客用）*/
export function getSessions(userId = "default_user") {
  return api.get("/sessions", { params: { user_id: userId } });
}

/** 获取会话详情（含消息）*/
export function getSessionDetail(sessionId) {
  return api.get(`/session/${sessionId}`);
}

/** 删除会话 */
export function deleteSession(sessionId) {
  return api.delete(`/session/${sessionId}/delete`);
}

/** 已登录用户：获取自己的会话列表 */
export function getUserSessions() {
  return api.get("/user/sessions");
}

/** 已登录用户：创建新会话 */
export function createUserSession(data) {
  return api.post("/user/session/new", data);
}

/** 已登录用户：获取收藏会话列表 */
export function getFavoriteSessions() {
  return api.get("/user/sessions/favorites");
}

/** 切换会话收藏 */
export function toggleFavorite(sessionId) {
  return api.post(`/session/${sessionId}/favorite`);
}

// ==================== 聊天（核心接口）====================

/** 发送消息 - 支持文本/音频/视频 */
export function sendMessage(data) {
  const formData = new FormData();
  formData.append("session_id", data.sessionId);
  if (data.text) formData.append("text", data.text);
  if (data.audio) formData.append("audio", data.audio);
  if (data.video) formData.append("video", data.video);

  return api.post("/chat", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
}

export default api;

// ==================== 管理端 ====================

/** 管理端看板数据 */
export function adminDashboard() {
  return api.get("/admin/dashboard");
}

/** 管理端会话列表 */
export function adminSessions() {
  return api.get("/admin/sessions");
}

/** 管理端删除会话 */
export function adminDeleteSession(sessionId) {
  return api.delete(`/admin/session/${sessionId}/delete`);
}

/** 管理端消息列表（支持搜索筛选）*/
export function adminMessages(params = {}) {
  return api.get("/admin/messages", { params });
}

/** 管理端删除单条消息 */
export function adminDeleteMessage(pk) {
  return api.delete(`/admin/message/${pk}/delete`);
}

/** 管理端模型状态 */
export function adminModelStatus() {
  return api.get("/admin/model-status");
}
