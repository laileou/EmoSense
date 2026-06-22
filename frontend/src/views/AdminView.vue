<template>
  <div class="admin-page">
    <!-- ========== 未登录：管理员登录界面 ========== -->
    <div v-if="!auth.isAuthenticated" class="login-container">
      <div class="login-card">
        <div class="login-header">
          <h1>Emotion Support Admin</h1>
          <p>管理员登录后进入工作台</p>
        </div>
        <div class="login-form">
          <div class="form-group">
            <label>账号</label>
            <input
              v-model="adminUsername"
              type="text"
              placeholder="请输入管理员账号"
              @keyup.enter="handleLogin"
            />
          </div>
          <div class="form-group">
            <label>密码</label>
            <input
              v-model="adminPassword"
              type="password"
              placeholder="请输入管理员密码"
              @keyup.enter="handleLogin"
            />
          </div>
          <div v-if="loginError" class="error-msg">{{ loginError }}</div>
          <button class="login-btn" @click="handleLogin" :disabled="logging">
            {{ logging ? "登录中..." : "登 录" }}
          </button>
        </div>
        <div class="login-footer">
          <router-link to="/chat" class="back-link"
            >&larr; 返回聊天</router-link
          >
        </div>
      </div>
    </div>

    <!-- ========== 已登录：管理后台布局 ========== -->
    <template v-else>
      <aside class="sidebar" :class="{ collapsed: sidebarCollapsed }">
        <div class="sidebar-logo">
          <span class="logo-icon">&#128202;</span>
          <span v-if="!sidebarCollapsed" class="logo-text">Emotion Admin</span>
        </div>
        <nav class="menu">
          <a
            v-for="item in menuItems"
            :key="item.key"
            class="menu-item"
            :class="{ active: activeTab === item.key }"
            @click="switchTab(item.key)"
          >
            <span class="menu-icon" v-html="item.icon"></span>
            <span v-if="!sidebarCollapsed" class="menu-label">{{
              item.label
            }}</span>
          </a>
        </nav>
        <button
          class="collapse-btn"
          @click="sidebarCollapsed = !sidebarCollapsed"
          :title="sidebarCollapsed ? '展开菜单' : '收起菜单'"
        >
          {{ sidebarCollapsed ? "&#9654;" : "&#9664;" }}
        </button>
      </aside>

      <div class="main-area">
        <header class="topbar">
          <h1 class="topbar-title">{{ currentTitle }}</h1>
          <div class="topbar-right">
            <span class="admin-info"
              >管理员：{{ auth.user?.username || "admin" }}</span
            >
            <router-link to="/chat" class="back-chat-btn"
              >&larr; 返回聊天</router-link
            >
            <button class="logout-btn" @click="handleLogout">退出登录</button>
          </div>
        </header>

        <main class="content">
          <!-- ===== Dashboard ===== -->
          <div v-if="activeTab === 'dashboard'" class="tab-panel">
            <!-- 统计卡片 -->
            <div class="stat-cards">
              <div class="stat-card" v-for="s in dashStats" :key="s.label">
                <div class="stat-icon" v-html="s.icon"></div>
                <div class="stat-info">
                  <div class="stat-value">{{ s.value }}</div>
                  <div class="stat-label">{{ s.label }}</div>
                </div>
              </div>
            </div>

            <!-- 图表行1：输入类型饼图 + 情绪分布柱状图 -->
            <div class="charts-row">
              <div class="chart-box">
                <h3>输入类型分布</h3>
                <div class="chart-area" ref="pieArea">
                  <canvas ref="pieCanvas"></canvas>
                </div>
              </div>
              <div class="chart-box">
                <h3>情绪分布</h3>
                <div class="chart-area" ref="barArea">
                  <canvas ref="barCanvas"></canvas>
                </div>
              </div>
            </div>

            <!-- 图表行2：7日趋势折线图 -->
            <div class="chart-box full">
              <h3>近7日情绪趋势</h3>
              <div class="chart-area wide" ref="trendArea">
                <canvas ref="trendCanvas"></canvas>
              </div>
            </div>
          </div>

          <!-- ===== 会话管理（重写） ===== -->
          <div v-if="activeTab === 'sessions'" class="tab-panel">
            <!-- 顶部功能区：搜索 + 时间筛选 + 刷新 -->
            <div class="session-toolbar">
              <div class="toolbar-left">
                <div class="search-box">
                  <span class="search-icon">&#128269;</span>
                  <input
                    v-model="searchQuery"
                    class="search-input"
                    placeholder="搜索会话标题 / Session ID..."
                    @input="applyFilters"
                  />
                </div>
                <select
                  v-model="timeFilter"
                  class="time-select"
                  @change="applyFilters"
                >
                  <option value="all">全部时间</option>
                  <option value="today">今天</option>
                  <option value="week">近7天</option>
                </select>
                <span class="result-count"
                  >共 {{ filteredSessions.length }} 条</span
                >
              </div>
              <button
                class="refresh-btn"
                @click="loadSessions"
                :disabled="refreshing"
                title="刷新数据"
              >
                <span :class="{ spin: refreshing }">&#8635;</span>
                {{ refreshing ? "刷新中..." : "刷新" }}
              </button>
            </div>

            <!-- 会话列表表格 -->
            <table class="data-table session-table">
              <thead>
                <tr>
                  <th>Session ID</th>
                  <th>标题</th>
                  <th>消息数</th>
                  <th>创建时间</th>
                  <th>更新时间</th>
                  <th>操作</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="s in displayedSessions" :key="s.id || s.session_id">
                  <td class="mono-cell">{{ shortId(s.session_id) }}</td>
                  <td class="title-cell">{{ s.title || "未命名对话" }}</td>
                  <td>{{ s.message_count ?? 0 }}</td>
                  <td>{{ fmtTime(s.created_at) }}</td>
                  <td>{{ fmtTime(s.updated_at) }}</td>
                  <td class="action-cell">
                    <button class="btn-sm btn-info" @click="viewSession(s)">
                      查看
                    </button>
                    <button
                      class="btn-sm btn-danger"
                      @click="deleteSession(s.session_id || s.id)"
                    >
                      删除
                    </button>
                  </td>
                </tr>
                <tr v-if="!filteredSessions.length && !loadingSessions">
                  <td colspan="6" class="empty">暂无会话记录</td>
                </tr>
                <tr v-if="loadingSessions">
                  <td colspan="6" class="empty">加载中...</td>
                </tr>
              </tbody>
            </table>
            <div
              class="load-more"
              v-if="displayedSessions.length < filteredSessions.length"
            >
              <button class="btn-load-more" @click="sessionDisplayLimit += 20">
                加载更多 ({{ displayedSessions.length }}/{{
                  filteredSessions.length
                }})
              </button>
            </div>
          </div>

          <!-- ===== 消息管理 ===== -->
          <div v-if="activeTab === 'messages'" class="tab-panel">
            <div class="toolbar">
              <input
                v-model="msgSearch"
                class="search-input"
                placeholder="搜索消息内容..."
                @keyup.enter="
                  msgPage = 1;
                  loadMessages();
                "
              />
              <select
                v-model="msgRoleFilter"
                class="time-select"
                @change="
                  msgPage = 1;
                  loadMessages();
                "
              >
                <option value="">全部角色</option>
                <option value="user">用户</option>
                <option value="assistant">AI</option>
              </select>
              <button
                class="btn-sm btn-info"
                @click="
                  msgPage = 1;
                  loadMessages();
                "
              >
                搜索
              </button>
              <span class="result-count">共 {{ msgTotal }} 条</span>
            </div>
            <table class="data-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>所属会话</th>
                  <th>角色</th>
                  <th>内容</th>
                  <th>分数</th>
                  <th>情绪</th>
                  <th>类型</th>
                  <th>时间</th>
                  <th>操作</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="m in msgList" :key="m.id">
                  <td>{{ m.id }}</td>
                  <td class="title-cell">
                    {{ m.session_title || shortId(m.session_id) }}
                  </td>
                  <td>
                    <span class="badge" :class="m.role">{{
                      m.role === "user" ? "用户" : "AI"
                    }}</span>
                  </td>
                  <td
                    class="ellipsis"
                    :class="{ collapsed: !isMsgExpandedTable(m.id) }"
                    @click="toggleMsgExpandTable(m.id)"
                  >
                    {{ m.text }}
                  </td>
                  <td class="mono-cell">
                    {{ m.score != null ? m.score.toFixed(2) : "—" }}
                  </td>
                  <td>{{ m.emotion_label || "—" }}</td>
                  <td>{{ m.input_type || "text" }}</td>
                  <td>{{ fmtTime(m.created_at) }}</td>
                  <td>
                    <button
                      class="btn-sm btn-danger"
                      @click="deleteMessage(m.id)"
                    >
                      删除
                    </button>
                  </td>
                </tr>
                <tr v-if="!msgList.length && !msgLoading">
                  <td colspan="9" class="empty">暂无消息记录</td>
                </tr>
                <tr v-if="msgLoading">
                  <td colspan="9" class="empty">加载中...</td>
                </tr>
              </tbody>
            </table>
            <div
              class="load-more"
              v-if="msgList.length < msgTotal && !msgLoading"
            >
              <button class="btn-load-more" @click="loadMoreMessages">
                加载更多 ({{ msgList.length }}/{{ msgTotal }})
              </button>
            </div>
            <div v-if="msgLoading" class="load-more">
              <span class="loading-text">加载中...</span>
            </div>
          </div>

          <!-- ===== 系统信息 ===== -->
          <div v-if="activeTab === 'settings'" class="tab-panel">
            <!-- 添加表单 -->
            <div class="settings-toolbar">
              <button
                v-if="!showAddForm"
                class="btn-sm btn-info"
                @click="showAddForm = true"
              >
                + 添加
              </button>
            </div>
            <div v-if="showAddForm" class="add-form">
              <input
                v-model="newSettingKey"
                class="setting-input"
                placeholder="配置名称"
                @keyup.enter="submitAdd"
                ref="addKeyInput"
              />
              <input
                v-model="newSettingVal"
                class="setting-input"
                placeholder="配置值"
                @keyup.enter="submitAdd"
              />
              <button class="btn-sm btn-info" @click="submitAdd">确定</button>
              <button class="btn-sm" @click="cancelAdd">取消</button>
            </div>
            <div class="settings-grid">
              <div
                class="setting-item"
                v-for="(item, idx) in settingsArr"
                :key="item._key"
                draggable="true"
                @dragstart="onDragStart(idx, $event)"
                @dragover.prevent="onDragOver(idx)"
                @dragend="onDragEnd"
                :class="{ 'drag-over': dragOverIdx === idx }"
              >
                <span class="drag-handle" title="拖拽排序">&#9776;</span>
                <label class="setting-name">{{ item.key }}</label>
                <input
                  v-model="item.value"
                  class="setting-input"
                  :placeholder="item.value"
                  @blur="updateSetting(item)"
                />
                <button
                  class="btn-sm btn-danger"
                  @click="deleteSetting(item._key)"
                >
                  删除
                </button>
              </div>
              <div v-if="!settingsArr.length" class="empty">暂无配置信息</div>
            </div>
          </div>
        </main>
      </div>
    </template>

    <!-- 会话详情抽屉（全局） -->
    <div
      v-if="sessionDetail"
      class="drawer-overlay"
      @click.self="sessionDetail = null"
    >
      <div class="drawer">
        <div class="drawer-header">
          <h3>{{ sessionDetail.title || "会话详情" }}</h3>
          <button class="drawer-close" @click="sessionDetail = null">
            &times;
          </button>
        </div>
        <div class="drawer-body">
          <p class="detail-meta">
            <b>Session：</b
            ><span class="mono-sm">{{
              sessionDetail.session_id || sessionDetail.id
            }}</span>
          </p>
          <p class="detail-meta">
            <b>创建：</b>{{ fmtTime(sessionDetail.created_at) }}
            &nbsp;|&nbsp;
            <b>更新：</b>{{ fmtTime(sessionDetail.updated_at) }}
          </p>

          <!-- 加载中 -->
          <div v-if="sessionDetail._loading" class="detail-loading">
            <div class="spinner sm"></div>
            正在加载消息...
          </div>

          <!-- 错误提示 -->
          <div v-else-if="sessionDetail._error" class="detail-error">
            <p>&#9888; {{ sessionDetail._error }}</p>
            <button
              class="btn-sm btn-info"
              @click="viewSession(sessionDetail)"
              style="margin-top: 8px"
            >
              &#8635; 重新加载
            </button>
          </div>

          <template v-else>
            <p class="detail-meta">
              <b>消息数：</b>{{ sessionDetail.messages?.length || 0 }} 条
            </p>

            <!-- 消息列表 -->
            <div class="msg-list" v-if="sessionDetail.messages?.length">
              <div
                v-for="(m, i) in sessionDetail.messages"
                :key="i"
                class="msg-item"
                :class="m.role"
              >
                <div class="msg-head">
                  <span class="msg-role-tag" :class="m.role">
                    {{ m.role === "user" ? "用户" : "AI" }}
                  </span>
                  <span class="msg-time">{{ fmtTime(m.created_at) }}</span>
                </div>
                <div class="msg-text" :class="{ collapsed: !isMsgExpanded(i) }">
                  {{ m.content || m.text }}
                </div>
                <button
                  v-if="(m.content || m.text || '').length > 80"
                  class="expand-btn"
                  @click="toggleMsgExpand(i)"
                >
                  {{ isMsgExpanded(i) ? "收起" : "展开全部" }}
                </button>
                <div
                  class="msg-extra"
                  v-if="m.score != null || m.emotion_label"
                >
                  <span
                    v-if="m.score != null"
                    class="score-badge"
                    :class="scoreClass(m.score)"
                  >
                    分数：{{ m.score.toFixed(2) }}
                  </span>
                  <span v-if="m.emotion_label" class="emotion-badge">
                    {{ m.emotion_label }}
                  </span>
                  <span
                    v-if="m.emotion_level"
                    class="level-badge"
                    :class="'lv-' + m.emotion_level"
                  >
                    {{ m.emotion_level }}
                  </span>
                </div>
              </div>
            </div>
            <p v-else class="empty">无消息记录</p>
          </template>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, nextTick } from "vue";
import { useRouter } from "vue-router";
import { useAuth } from "../store/auth.js";
import {
  adminDashboard,
  adminSessions,
  adminDeleteSession,
  adminMessages,
  adminDeleteMessage,
  getSessionDetail,
} from "../api/index.js";

const router = useRouter();
const auth = useAuth();

const sidebarCollapsed = ref(false);
const activeTab = ref("dashboard");

// 登录表单
const adminUsername = ref("");
const adminPassword = ref("");
const loginError = ref(null);
const logging = ref(false);

// 菜单
const menuItems = [
  { key: "dashboard", icon: "&#128202;", label: "Dashboard" },
  { key: "sessions", icon: "&#128172;", label: "会话管理" },
  { key: "messages", icon: "&#128221;", label: "消息管理" },
  { key: "settings", icon: "&#9881;", label: "系统信息" },
];

const titleMap = {
  dashboard: "Dashboard",
  sessions: "会话管理",
  messages: "消息管理",
  settings: "系统信息",
};
const currentTitle = computed(() => titleMap[activeTab.value] || "Dashboard");

// ---- Dashboard ----
const dashStats = ref([
  { label: "今日调用次数", value: "-", icon: "&#128222;" },
  { label: "总会话数", value: "-", icon: "&#128172;" },
  { label: "总消息数", value: "-", icon: "&#128221;" },
  { label: "平均响应时间", value: "-", icon: "&#9201;" },
]);
const pieCanvas = ref(null),
  pieArea = ref(null);
const barCanvas = ref(null),
  barArea = ref(null);
const trendCanvas = ref(null),
  trendArea = ref(null);

// ---- 会话管理 ----
const sessions = ref([]);
const loadingSessions = ref(false);
const refreshing = ref(false);
const searchQuery = ref("");
const timeFilter = ref("all");
const sessionDetail = ref(null);
const detailLoading = ref(false);
const sessionDisplayLimit = ref(20);

// 前端筛选 + 分页显示
const filteredSessions = computed(() => {
  let list = sessions.value;

  // 搜索过滤
  if (searchQuery.value.trim()) {
    const q = searchQuery.value.trim().toLowerCase();
    list = list.filter(
      (s) =>
        (s.title || "").toLowerCase().includes(q) ||
        String(s.session_id || s.id)
          .toLowerCase()
          .includes(q),
    );
  }

  // 时间过滤
  if (timeFilter.value !== "all") {
    const now = new Date();
    let start;
    if (timeFilter.value === "today") {
      start = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    } else if (timeFilter.value === "week") {
      start = new Date(now.getTime() - 7 * 86400000);
    }
    if (start) {
      list = list.filter((s) => {
        const t = new Date(s.created_at || s.updated_at);
        return t >= start;
      });
    }
  }

  return list;
});
const displayedSessions = computed(() =>
  filteredSessions.value.slice(0, sessionDisplayLimit.value),
);

// ---- 消息管理 ----
const msgList = ref([]);
const msgTotal = ref(0);
const msgPage = ref(1);
const msgPageSize = 20;
const msgSearch = ref("");
const msgRoleFilter = ref("");
const msgLoading = ref(false);

// ---- 系统设置 ----
const settingsArr = ref([]);
const showAddForm = ref(false);
const newSettingKey = ref("");
const newSettingVal = ref("");
const dragStartIdx = ref(-1);
const dragOverIdx = ref(-1);
const addKeyInput = ref(null);

let _settingId = 0;

// ============ 方法 ============

function switchTab(key) {
  activeTab.value = key;
  if (key === "dashboard") loadDash();
  else if (key === "sessions") loadSessions();
  else if (key === "messages") loadMessages();
  else if (key === "settings") loadSettings();
}

async function handleLogin() {
  loginError.value = null;
  if (!adminUsername.value || !adminPassword.value) {
    loginError.value = "请输入账号和密码";
    return;
  }
  logging.value = true;
  try {
    await auth.login(adminUsername.value, adminPassword.value);
    adminUsername.value = "";
    adminPassword.value = "";
    loadDash();
  } catch (e) {
    loginError.value = "登录失败：" + (e.response?.data?.error || e.message);
  } finally {
    logging.value = false;
  }
}

async function handleLogout() {
  await auth.logout();
  router.push("/admin");
}

// ---- 数据加载 ----
async function loadDash() {
  try {
    const { data } = await adminDashboard();
    const ms = data.avg_response_ms || 0;
    const respStr =
      ms > 0 ? (ms >= 1000 ? (ms / 1000).toFixed(1) + "s" : ms + "ms") : "—";
    dashStats.value = [
      {
        label: "今日调用次数",
        value: data.today_calls ?? "-",
        icon: "&#128200;", // 图表趋势
      },
      {
        label: "总会话数",
        value: data.total_sessions ?? "-",
        icon: "&#128172;",
      },
      {
        label: "总消息数",
        value: data.total_messages ?? "-",
        icon: "&#128221;",
      },
      { label: "平均响应时间", value: respStr, icon: "&#9201;" },
    ];
    await nextTick();
    drawInputPie(data.input_distribution || {});
    drawEmotionBar(data.emotion_distribution || {});
    drawTrend(data.week_trend || []);
  } catch {}
}

async function loadSessions() {
  loadingSessions.value = true;
  refreshing.value = true;
  try {
    const { data } = await adminSessions();
    sessions.value = Array.isArray(data) ? data : data.sessions || [];
  } catch {
    sessions.value = [];
  } finally {
    loadingSessions.value = false;
    refreshing.value = false;
  }
}

function applyFilters() {
  // 触发 computed 重新计算即可，无需额外操作
}

async function loadMessages() {
  msgLoading.value = true;
  msgPage.value = 1;
  try {
    const params = { page: msgPage.value, page_size: msgPageSize };
    if (msgSearch.value.trim()) params.search = msgSearch.value.trim();
    if (msgRoleFilter.value) params.role = msgRoleFilter.value;
    const { data } = await adminMessages(params);
    msgList.value = data.messages || [];
    msgTotal.value = data.total || 0;
  } catch {
    msgList.value = [];
    msgTotal.value = 0;
  } finally {
    msgLoading.value = false;
  }
}

async function loadMoreMessages() {
  msgPage.value++;
  msgLoading.value = true;
  try {
    const params = { page: msgPage.value, page_size: msgPageSize };
    if (msgSearch.value.trim()) params.search = msgSearch.value.trim();
    if (msgRoleFilter.value) params.role = msgRoleFilter.value;
    const { data } = await adminMessages(params);
    msgList.value.push(...(data.messages || []));
    msgTotal.value = data.total || 0;
  } catch {
    msgPage.value--;
  } finally {
    msgLoading.value = false;
  }
}

async function deleteMessage(pk) {
  if (!confirm("确认删除该消息？")) return;
  try {
    await adminDeleteMessage(pk);
    loadMessages();
  } catch {}
}

function loadSettings() {
  _settingId = 0;
  const data = [
    { key: "系统名称", value: "Emotion Support" },
    { key: "当前版本", value: "v1.0" },
    { key: "情感模型", value: "TVA Fusion" },
    { key: "LLM 模型", value: "Qwen-plus" },
    { key: "支持模态", value: "Text / Audio / Video" },
    { key: "部署环境", value: "AutoDL + Django + Vue" },
    { key: "后端框架", value: "Django 4.2 + DRF 3.14" },
    { key: "前端框架", value: "Vue 3.4 + Vite 5 + Pinia" },
    { key: "认证方式", value: "Token Authentication" },
    { key: "数据库", value: "SQLite" },
    { key: "API 架构", value: "RESTful API" },
    { key: "跨域处理", value: "django-cors-headers" },
  ];
  settingsArr.value = data.map((d) => ({ _key: ++_settingId, ...d }));
}
function submitAdd() {
  const key = newSettingKey.value.trim();
  const val = newSettingVal.value.trim();
  if (!key) return;
  settingsArr.value.push({ _key: ++_settingId, key, value: val || "" });
  newSettingKey.value = "";
  newSettingVal.value = "";
  showAddForm.value = false;
}
function cancelAdd() {
  newSettingKey.value = "";
  newSettingVal.value = "";
  showAddForm.value = false;
}
function updateSetting(item) {
  // value already bound via v-model
}
function deleteSetting(k) {
  const item = settingsArr.value.find((s) => s._key === k);
  if (!item) return;
  if (!confirm(`确认删除配置「${item.key}」？`)) return;
  settingsArr.value = settingsArr.value.filter((s) => s._key !== k);
}
function onDragStart(idx, e) {
  dragStartIdx.value = idx;
  e.dataTransfer.effectAllowed = "move";
}
function onDragOver(idx) {
  dragOverIdx.value = idx;
  if (dragStartIdx.value === idx || dragStartIdx.value < 0) return;
  const arr = [...settingsArr.value];
  const [moved] = arr.splice(dragStartIdx.value, 1);
  arr.splice(idx, 0, moved);
  settingsArr.value = arr;
  dragStartIdx.value = idx;
}
function onDragEnd() {
  dragStartIdx.value = -1;
  dragOverIdx.value = -1;
}

// ---- 查看会话详情 ----
async function viewSession(s) {
  const sid = s.session_id || s.id;
  console.log("[Admin] 查看会话:", sid);
  // 先立即打开抽屉
  sessionDetail.value = { ...s, messages: [], _loading: true };
  detailLoading.value = true;

  // 用 AbortController 控制超时（10秒）
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 10000);

  try {
    // 直接用 axios 调用，避免共享实例可能的问题
    const token = localStorage.getItem("token");
    const headers = {};
    if (token) headers["Authorization"] = `Token ${token}`;
    const res = await fetch(`/api/session/${sid}`, {
      headers,
      signal: controller.signal,
    });
    clearTimeout(timer);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    console.log("[Admin] 会话详情返回:", data);
    sessionDetail.value = {
      ...s,
      ...(data.session || data),
      messages: data.messages || [],
      _loading: false,
    };
  } catch (e) {
    clearTimeout(timer);
    const msg = e.name === "AbortError" ? "请求超时（10秒）" : e.message;
    console.error("[Admin] 加载会话详情失败:", msg);
    sessionDetail.value = {
      ...sessionDetail.value,
      _loading: false,
      _error: `加载失败: ${msg}`,
    };
  } finally {
    detailLoading.value = false;
  }
}

// ---- 删除会话 ----
async function deleteSession(id) {
  if (!confirm("确认删除该会话？\n（级联删除：会话及其所有消息将一起删除）"))
    return;
  try {
    await adminDeleteSession(id);
    sessions.value = sessions.value.filter(
      (s) => (s.session_id || s.id) !== id,
    );
    if (
      sessionDetail.value &&
      (sessionDetail.value.session_id || sessionDetail.value.id) === id
    ) {
      sessionDetail.value = null;
    }
  } catch {}
}

// ---- 工具函数 ----
const expandedMessages = ref(new Set());
const expandedTableMsgs = ref(new Set());

function isMsgExpanded(i) {
  return expandedMessages.value.has(i);
}
function toggleMsgExpand(i) {
  const s = new Set(expandedMessages.value);
  if (s.has(i)) s.delete(i);
  else s.add(i);
  expandedMessages.value = s;
}
function isMsgExpandedTable(id) {
  return expandedTableMsgs.value.has(id);
}
function toggleMsgExpandTable(id) {
  const s = new Set(expandedTableMsgs.value);
  if (s.has(id)) s.delete(id);
  else s.add(id);
  expandedTableMsgs.value = s;
}

function shortId(id) {
  if (!id) return "-";
  const str = String(id);
  return str.length > 6 ? str.slice(0, 6) + "..." : str;
}

function fmtTime(t) {
  if (!t) return "-";
  const d = new Date(t);
  return d.toLocaleString("zh-CN", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function scoreClass(score) {
  if (score >= 0.2) return "score-pos";
  if (score <= -0.2) return "score-neg";
  return "score-neu";
}

// ---- 图表绘制 ----
function initCanvas(cRef, aRef) {
  const canvas = cRef.value,
    area = aRef.value;
  if (!canvas || !area) return null;
  const dpr = window.devicePixelRatio || 1;
  const rect = area.getBoundingClientRect();
  const W = rect.width || 400,
    H = rect.height || 260;
  canvas.width = W * dpr;
  canvas.height = H * dpr;
  canvas.style.width = W + "px";
  canvas.style.height = H + "px";
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, W, H);
  return { ctx, W, H };
}
function noData(ctx, W, H) {
  ctx.fillStyle = "#ccc";
  ctx.font = "14px sans-serif";
  ctx.textAlign = "center";
  ctx.fillText("暂无数据", W / 2, H / 2);
}

// 输入类型饼图
function drawInputPie(dist) {
  const r = initCanvas(pieCanvas, pieArea);
  if (!r) return;
  const { ctx, W, H } = r;
  const entries = Object.entries(dist);
  if (!entries.length) {
    noData(ctx, W, H);
    return;
  }

  const labelMap = { text: "文本", audio: "语音", video: "视频" };
  const colors = { text: "#6366f1", audio: "#f59e0b", video: "#ef4444" };
  const cx = W / 2,
    cy = H / 2 - 5,
    radius = Math.min(W, H) / 2 - 40;
  let angle = -Math.PI / 2;
  const total = entries.reduce((s, e) => s + e[1], 0);

  entries.forEach(([label, val]) => {
    const slice = (val / total) * Math.PI * 2;
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.arc(cx, cy, radius, angle, angle + slice);
    ctx.fillStyle = colors[label] || "#8b5cf6";
    ctx.fill();
    const mid = angle + slice / 2;
    const lx = cx + (radius + 24) * Math.cos(mid),
      ly = cy + (radius + 24) * Math.sin(mid);
    ctx.fillStyle = "#333";
    ctx.font = "12px sans-serif";
    ctx.textAlign = "center";
    ctx.fillText(`${labelMap[label] || label} ${val}`, lx, ly + 4);
    angle += slice;
  });
  // 中心空洞
  ctx.beginPath();
  ctx.arc(cx, cy, radius * 0.45, 0, Math.PI * 2);
  ctx.fillStyle = "#fff";
  ctx.fill();
  ctx.fillStyle = "#333";
  ctx.font = "bold 16px sans-serif";
  ctx.textAlign = "center";
  ctx.fillText(total, cx, cy + 2);
  ctx.font = "10px sans-serif";
  ctx.fillStyle = "#888";
  ctx.fillText("总输入", cx, cy + 16);
}

// 情绪分布柱状图
function drawEmotionBar(dist) {
  const r = initCanvas(barCanvas, barArea);
  if (!r) return;
  const { ctx, W, H } = r;
  const items = [
    { key: "positive", label: "积极", color: "#10b981" },
    { key: "neutral", label: "中性", color: "#6366f1" },
    { key: "negative", label: "消极", color: "#ef4444" },
  ];
  const vals = items.map((it) => dist[it.key] || 0);
  if (!vals.some((v) => v > 0)) {
    noData(ctx, W, H);
    return;
  }

  const pad = { t: 20, r: 20, b: 40, l: 50 };
  const cw = W - pad.l - pad.r,
    ch = H - pad.t - pad.b;
  const maxVal = Math.max(...vals, 1);
  const bw = Math.min(cw / items.length - 30, 60);

  // Y轴
  ctx.strokeStyle = "#f0f0f0";
  ctx.lineWidth = 1;
  ctx.fillStyle = "#999";
  ctx.font = "11px sans-serif";
  ctx.textAlign = "right";
  for (let i = 0; i <= 4; i++) {
    const v = Math.round((maxVal / 4) * i),
      y = pad.t + ch - (v / maxVal) * ch;
    ctx.beginPath();
    ctx.moveTo(pad.l, y);
    ctx.lineTo(W - pad.r, y);
    ctx.stroke();
    ctx.fillText(v.toString(), pad.l - 8, y + 4);
  }

  // 柱子
  items.forEach((it, i) => {
    const v = vals[i];
    const x = pad.l + (i + 0.5) * (cw / items.length) - bw / 2;
    const h = (v / maxVal) * ch;
    const y = pad.t + ch - h;
    // 渐变
    const g = ctx.createLinearGradient(x, y, x, pad.t + ch);
    g.addColorStop(0, it.color);
    g.addColorStop(1, it.color + "44");
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.roundRect(x, y, bw, h, [4, 4, 0, 0]);
    ctx.fill();
    // 数值
    ctx.fillStyle = "#333";
    ctx.font = "bold 13px sans-serif";
    ctx.textAlign = "center";
    ctx.fillText(v.toString(), x + bw / 2, y - 6);
    // 标签
    ctx.fillStyle = "#666";
    ctx.font = "12px sans-serif";
    ctx.fillText(it.label, x + bw / 2, pad.t + ch + 18);
  });
}

// 7日趋势折线图（双轴：调用次数 + 平均分数）
function drawTrend(trend) {
  const r = initCanvas(trendCanvas, trendArea);
  if (!r) return;
  const { ctx, W, H } = r;
  if (!trend.length) {
    noData(ctx, W, H);
    return;
  }

  const pad = { t: 24, r: 50, b: 40, l: 50 };
  const cw = W - pad.l - pad.r,
    ch = H - pad.t - pad.b,
    n = trend.length;
  const maxCalls = Math.max(...trend.map((t) => t.calls || 0), 1);

  // 左Y轴 - 调用次数
  ctx.strokeStyle = "#f0f0f0";
  ctx.lineWidth = 1;
  ctx.fillStyle = "#6366f1";
  ctx.font = "10px sans-serif";
  ctx.textAlign = "right";
  for (let i = 0; i <= 4; i++) {
    const v = Math.round((maxCalls / 4) * i),
      y = pad.t + ch - (v / maxCalls) * ch;
    ctx.beginPath();
    ctx.moveTo(pad.l, y);
    ctx.lineTo(W - pad.r, y);
    ctx.stroke();
    ctx.fillText(v.toString(), pad.l - 8, y + 3);
  }

  // 右Y轴 - 情绪分数
  ctx.fillStyle = "#10b981";
  ctx.textAlign = "left";
  [-1, -0.5, 0, 0.5, 1].forEach((v) => {
    const y = pad.t + ch - ((v + 1) / 2) * ch;
    ctx.fillText(v.toFixed(1), W - pad.r + 8, y + 3);
  });

  // X轴
  ctx.fillStyle = "#999";
  ctx.font = "11px sans-serif";
  ctx.textAlign = "center";
  trend.forEach((t, i) => {
    const x = pad.l + (i / (n - 1 || 1)) * cw;
    ctx.fillText(t.date || "", x, pad.t + ch + 18);
  });

  // 调用次数柱状
  const bw = Math.min(cw / n - 8, 24);
  trend.forEach((t, i) => {
    const x = pad.l + (i / (n - 1 || 1)) * cw - bw / 2;
    const h = ((t.calls || 0) / maxCalls) * ch;
    ctx.fillStyle = "rgba(99,102,241,0.15)";
    ctx.fillRect(x, pad.t + ch - h, bw, h);
  });

  // 情绪分数折线
  ctx.beginPath();
  ctx.strokeStyle = "#10b981";
  ctx.lineWidth = 2.5;
  ctx.lineJoin = "round";
  ctx.lineCap = "round";
  trend.forEach((t, i) => {
    const x = pad.l + (i / (n - 1 || 1)) * cw;
    const y = pad.t + ch - (((t.avg_score || 0) + 1) / 2) * ch;
    i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
  });
  ctx.stroke();

  // 数据点
  trend.forEach((t, i) => {
    const x = pad.l + (i / (n - 1 || 1)) * cw;
    const y = pad.t + ch - (((t.avg_score || 0) + 1) / 2) * ch;
    ctx.beginPath();
    ctx.arc(x, y, 4, 0, Math.PI * 2);
    ctx.fillStyle = "#fff";
    ctx.fill();
    ctx.strokeStyle = "#10b981";
    ctx.lineWidth = 2;
    ctx.stroke();
  });

  // 图例
  ctx.font = "11px sans-serif";
  ctx.fillStyle = "#6366f1";
  ctx.fillRect(pad.l, 4, 14, 3);
  ctx.fillStyle = "#666";
  ctx.textAlign = "left";
  ctx.fillText("调用次数", pad.l + 18, 9);
  ctx.fillStyle = "#10b981";
  ctx.fillRect(pad.l + 90, 4, 14, 3);
  ctx.fillStyle = "#666";
  ctx.fillText("平均情绪分数", pad.l + 108, 9);
}

onMounted(() => {
  if (auth.isAuthenticated) loadDash();
});

watch(
  () => auth.isAuthenticated,
  (v) => {
    if (v) loadDash();
  },
);
</script>

<style scoped>
.admin-page {
  display: flex;
  height: 100vh;
  background: #f5f7fa;
}

/* ========== 登录界面 ========== */
.login-container {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  height: 100vh;
  background: linear-gradient(135deg, #e0e7ff 0%, #c7d2fe 50%, #e0e7ff 100%);
}
.login-card {
  background: #fff;
  border-radius: 16px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
  padding: 48px 40px;
  width: 100%;
  max-width: 400px;
}
.login-header {
  text-align: center;
  margin-bottom: 32px;
}
.login-header h1 {
  font-size: 26px;
  color: #4338ca;
  margin: 0 0 8px;
  font-weight: 800;
}
.login-header p {
  color: #888;
  margin: 0;
  font-size: 14px;
}
.login-form .form-group {
  margin-bottom: 18px;
}
.login-form .form-group label {
  display: block;
  font-size: 14px;
  color: #555;
  margin-bottom: 6px;
  font-weight: 500;
}
.login-form .form-group input {
  width: 100%;
  padding: 12px 14px;
  border: 1px solid #ddd;
  border-radius: 8px;
  font-size: 14px;
  box-sizing: border-box;
  outline: none;
  transition: border-color 0.2s;
}
.login-form .form-group input:focus {
  border-color: #6366f1;
  box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.1);
}
.error-msg {
  background: #fee2e2;
  color: #dc2626;
  padding: 10px 14px;
  border-radius: 8px;
  margin-bottom: 16px;
  font-size: 13px;
}
.login-btn {
  width: 100%;
  padding: 13px;
  background: linear-gradient(135deg, #6366f1, #4f46e5);
  color: #fff;
  border: none;
  border-radius: 8px;
  font-size: 16px;
  font-weight: 700;
  cursor: pointer;
  transition: opacity 0.2s;
}
.login-btn:hover:not(:disabled) {
  opacity: 0.9;
}
.login-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}
.login-footer {
  text-align: center;
  margin-top: 24px;
}
.back-link {
  color: #999;
  text-decoration: none;
  font-size: 14px;
}
.back-link:hover {
  color: #6366f1;
}

/* ========== 侧边栏 ========== */
.sidebar {
  width: 220px;
  min-width: 220px;
  background: #f0f0f8;
  color: #555;
  display: flex;
  flex-direction: column;
  transition:
    width 0.25s,
    min-width 0.25s;
}
.sidebar.collapsed {
  width: 64px;
  min-width: 64px;
}
.sidebar-logo {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 18px 16px;
  border-bottom: 1px solid #e0e0e8;
  height: 56px;
}
.logo-icon {
  font-size: 22px;
  flex-shrink: 0;
}
.logo-text {
  font-size: 15px;
  font-weight: 700;
  white-space: nowrap;
  overflow: hidden;
}
.menu {
  flex: 1;
  padding: 10px 8px;
  display: flex;
  flex-direction: column;
  gap: 3px;
}
.menu-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 11px 14px;
  border-radius: 8px;
  color: #888;
  text-decoration: none;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.15s;
  white-space: nowrap;
  overflow: hidden;
}
.menu-item:hover {
  background: rgba(99, 102, 241, 0.08);
  color: #4338ca;
}
.menu-item.active {
  background: rgba(99, 102, 241, 0.15);
  color: #4338ca;
  font-weight: 600;
}
.menu-icon {
  font-size: 17px;
  width: 24px;
  text-align: center;
  flex-shrink: 0;
}
.menu-label {
  overflow: hidden;
  text-overflow: ellipsis;
}
.collapse-btn {
  margin: 10px 8px;
  padding: 8px;
  border: 1px solid #ccc;
  background: transparent;
  color: #999;
  border-radius: 6px;
  cursor: pointer;
  font-size: 12px;
  text-align: center;
  transition: all 0.15s;
}
.collapse-btn:hover {
  border-color: #6366f1;
  color: #6366f1;
  background: rgba(99, 102, 241, 0.06);
}

/* ========== 主区域 ========== */
.main-area {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
  overflow: hidden;
}
.topbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  height: 56px;
  padding: 0 28px;
  background: #fff;
  border-bottom: 1px solid #e5e7eb;
  flex-shrink: 0;
}
.topbar-title {
  margin: 0;
  font-size: 18px;
  font-weight: 700;
  color: #333;
}
.topbar-right {
  display: flex;
  align-items: center;
  gap: 16px;
}
.admin-info {
  font-size: 13px;
  color: #666;
}
.back-chat-btn {
  padding: 6px 14px;
  border: 1px solid #ddd;
  background: #fff;
  border-radius: 6px;
  font-size: 13px;
  color: #555;
  text-decoration: none;
  cursor: pointer;
  transition: all 0.15s;
}
.back-chat-btn:hover {
  border-color: #6366f1;
  color: #6366f1;
  background: #f5f3ff;
}
.logout-btn {
  padding: 6px 18px;
  border: 1px solid #fecaca;
  background: #fef2f2;
  color: #dc2626;
  border-radius: 6px;
  cursor: pointer;
  font-size: 13px;
  font-weight: 600;
  transition: all 0.15s;
}
.logout-btn:hover {
  background: #fee2e2;
  border-color: #fca5a5;
}
.content {
  flex: 1;
  overflow-y: auto;
  padding: 24px 28px;
}

.tab-panel {
  animation: fadeIn 0.2s;
}
@keyframes fadeIn {
  from {
    opacity: 0;
  }
  to {
    opacity: 1;
  }
}

/* Dashboard */
.stat-cards {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 24px;
}
.stat-card {
  background: #fff;
  border-radius: 12px;
  padding: 18px 20px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
  display: flex;
  align-items: center;
  gap: 14px;
}
.stat-icon {
  font-size: 28px;
}
.stat-info {
  flex: 1;
}
.stat-value {
  font-size: 22px;
  font-weight: 800;
  color: #1e293b;
}
.stat-label {
  font-size: 12px;
  color: #888;
  margin-top: 2px;
}
.charts-row {
  display: flex;
  gap: 20px;
  margin-bottom: 20px;
}
.chart-box {
  background: #fff;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
  flex: 1;
  min-width: 280px;
}
.chart-box.full {
  flex: unset;
  width: 100%;
}
.chart-box h3 {
  margin: 0 0 12px;
  font-size: 15px;
  color: #333;
}
.chart-area {
  position: relative;
  width: 100%;
  height: 260px;
}
.chart-area.wide {
  height: 300px;
}
.chart-area canvas {
  display: block;
}

/* ========== 会话管理工具栏 ========== */
.session-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  flex-wrap: wrap;
  gap: 10px;
}
.toolbar-left {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.search-box {
  position: relative;
  display: flex;
  align-items: center;
}
.search-icon {
  position: absolute;
  left: 12px;
  font-size: 14px;
  color: #aaa;
  pointer-events: none;
}
.search-input {
  padding: 8px 14px 8px 34px;
  border: 1px solid #ddd;
  border-radius: 8px;
  font-size: 13px;
  outline: none;
  min-width: 240px;
}
.search-input:focus {
  border-color: #6366f1;
}
.time-select {
  padding: 8px 12px;
  border: 1px solid #ddd;
  border-radius: 8px;
  font-size: 13px;
  outline: none;
  background: #fff;
  cursor: pointer;
}
.time-select:focus {
  border-color: #6366f1;
}
.result-count {
  font-size: 13px;
  color: #888;
}
.refresh-btn {
  padding: 8px 18px;
  border: 1px solid #ddd;
  background: #fff;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  color: #555;
  transition: all 0.15s;
}
.refresh-btn:hover {
  background: #f5f5f5;
  border-color: #bbb;
  color: #333;
}
.refresh-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}
.spin {
  display: inline-block;
  animation: spin 0.8s linear infinite;
}
@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}
.spinner {
  width: 20px;
  height: 20px;
  border: 2px solid #eee;
  border-top-color: #6366f1;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

/* 表格 */
.data-table {
  border-collapse: collapse;
  width: 100%;
  background: #fff;
  border-radius: 10px;
  overflow: hidden;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
}
.data-table th {
  background: #f8f9fb;
  padding: 12px 14px;
  text-align: left;
  font-size: 13px;
  color: #555;
  font-weight: 600;
}
.data-table td {
  padding: 10px 14px;
  font-size: 13px;
  color: #333;
  border-top: 1px solid #f0f0f0;
}
.data-table tr:hover td {
  background: #fafbfc;
}
.mono-cell {
  font-family: monospace;
  font-size: 12px;
  color: #6366f1;
}
.ellipsis {
  max-width: 200px;
  overflow: hidden;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  cursor: pointer;
  word-break: break-word;
}
.ellipsis.collapsed {
  -webkit-line-clamp: 2;
}
.ellipsis:not(.collapsed) {
  -webkit-line-clamp: unset;
}
.title-cell {
  max-width: 200px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.action-cell {
  white-space: nowrap;
}
.empty {
  text-align: center;
  color: #aaa;
  padding: 24px !important;
}

.btn-sm {
  padding: 4px 12px;
  border-radius: 6px;
  border: none;
  font-size: 12px;
  cursor: pointer;
  font-weight: 600;
  transition: opacity 0.15s;
  margin-right: 6px;
  white-space: nowrap;
}
.btn-sm:hover {
  opacity: 0.85;
}
.btn-info {
  background: #e0e7ff;
  color: #4338ca;
}
.btn-danger {
  background: #fee2e2;
  color: #dc2626;
}

/* 抽屉 */
.drawer-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.35);
  z-index: 100;
  display: flex;
  justify-content: flex-end;
}
.drawer {
  width: 480px;
  max-width: 90vw;
  background: #fff;
  height: 100vh;
  overflow-y: auto;
  box-shadow: -4px 0 20px rgba(0, 0, 0, 0.1);
  display: flex;
  flex-direction: column;
}
.drawer-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 18px 24px;
  border-bottom: 1px solid #eee;
}
.drawer-header h3 {
  margin: 0;
  font-size: 16px;
  max-width: 320px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.drawer-close {
  background: none;
  border: none;
  font-size: 22px;
  cursor: pointer;
  color: #999;
}
.drawer-body {
  padding: 20px 24px;
}
.detail-loading {
  display: flex;
  align-items: center;
  gap: 10px;
  color: #888;
  font-size: 14px;
  padding: 30px 0;
  justify-content: center;
}
.detail-error {
  color: #dc2626;
  font-size: 13px;
  padding: 10px 0;
}
.detail-meta {
  margin: 0 0 6px;
  font-size: 13px;
  color: #666;
}
.detail-meta b {
  color: #333;
}
.mono-sm {
  font-family: monospace;
  font-size: 11px;
  color: #6366f1;
  word-break: break-all;
}

.msg-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-top: 14px;
}
.msg-item {
  padding: 12px 16px;
  border-radius: 10px;
  font-size: 13px;
  line-height: 1.5;
}
.msg-item.user {
  background: #eef2ff;
  border-left: 3px solid #6366f1;
}
.msg-item.assistant {
  background: #f0fdf4;
  border-left: 3px solid #10b981;
}
.msg-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}
.msg-role-tag {
  display: inline-block;
  padding: 2px 10px;
  border-radius: 10px;
  font-size: 11px;
  font-weight: 700;
}
.msg-role-tag.user {
  background: #c7d2fe;
  color: #3730a3;
}
.msg-role-tag.assistant {
  background: #bbf7d0;
  color: #166534;
}
.msg-time {
  font-size: 11px;
  color: #aaa;
}
.msg-text {
  color: #222;
  word-break: break-word;
}
.msg-text.collapsed {
  overflow: hidden;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  max-height: 3em;
}
.expand-btn {
  background: none;
  border: none;
  color: #6366f1;
  font-size: 12px;
  cursor: pointer;
  padding: 2px 0;
  margin-top: 2px;
}
.expand-btn:hover {
  text-decoration: underline;
}
.msg-extra {
  display: flex;
  gap: 8px;
  margin-top: 8px;
  flex-wrap: wrap;
}
.score-badge {
  padding: 2px 8px;
  border-radius: 8px;
  font-size: 11px;
  font-weight: 600;
  font-family: monospace;
}
.score-pos {
  background: #dcfce7;
  color: #166534;
}
.score-neu {
  background: #fef3c7;
  color: #92400e;
}
.score-neg {
  background: #fee2e2;
  color: #991b1b;
}
.emotion-badge {
  padding: 2px 8px;
  border-radius: 8px;
  font-size: 11px;
  background: #f3e8ff;
  color: #7c3aed;
}
.level-badge {
  padding: 2px 8px;
  border-radius: 8px;
  font-size: 11px;
  font-weight: 600;
}
.lv-high {
  background: #fee2e2;
  color: #dc2626;
}
.lv-medium {
  background: #fef3c7;
  color: #d97706;
}
.lv-low {
  background: #dcfce7;
  color: #16a34a;
}

/* 系统信息 */
.settings-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 14px;
}
.setting-item {
  background: #fff;
  border-radius: 10px;
  padding: 16px 20px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.setting-item label {
  font-weight: 600;
  color: #555;
  font-size: 14px;
  white-space: nowrap;
  margin-right: 12px;
}
.setting-body {
  flex: 1;
  display: flex;
  flex-direction: row;
  gap: 8px;
  min-width: 0;
  align-items: center;
}
.setting-name {
  font-weight: 600;
  color: #333;
  font-size: 13px;
  flex-shrink: 0;
}
.setting-input {
  flex: 1;
  padding: 6px 10px;
  border: 1px solid #ddd;
  border-radius: 6px;
  font-size: 13px;
  color: #1e293b;
  outline: none;
  transition: border-color 0.2s;
  min-width: 0;
}
.setting-input:focus {
  border-color: #6366f1;
  box-shadow: 0 0 0 2px rgba(99, 102, 241, 0.1);
}
.settings-toolbar {
  margin-bottom: 14px;
}
.add-form {
  display: flex;
  gap: 8px;
  margin-bottom: 14px;
  flex-wrap: wrap;
}
.drag-handle {
  cursor: grab;
  color: #bbb;
  font-size: 16px;
  padding: 0 4px;
  user-select: none;
  flex-shrink: 0;
}
.drag-handle:hover {
  color: #666;
}
.setting-item.drag-over {
  border-color: #6366f1;
  background: #eef2ff;
}

/* 加载更多 */
.load-more {
  text-align: center;
  padding: 20px 0;
}
.btn-load-more {
  padding: 8px 28px;
  border-radius: 8px;
  border: 1px solid #ddd;
  background: #fff;
  color: #666;
  font-size: 13px;
  cursor: pointer;
  transition: all 0.2s;
}
.btn-load-more:hover {
  border-color: #6366f1;
  color: #6366f1;
  background: #eef2ff;
}
.loading-text {
  color: #aaa;
  font-size: 13px;
}
</style>
