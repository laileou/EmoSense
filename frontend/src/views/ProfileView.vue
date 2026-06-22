<template>
  <div class="profile-container">
    <header class="profile-header">
      <button class="back-btn" @click="$router.push('/chat')">
        &#8592; 返回聊天
      </button>
      <h1 class="logo">EmotionChat</h1>
      <div class="header-right">
        <span class="user-name">{{ auth.user?.username }}</span>
        <button class="logout-btn" @click="handleLogout">登出</button>
      </div>
    </header>

    <!-- 加载状态 -->
    <div v-if="loading" class="loading-state">
      <div class="spinner"></div>
      <p>加载中...</p>
    </div>

    <!-- 主内容 -->
    <main v-else class="profile-main">
      <!-- 统计卡片 -->
      <section class="stats-cards">
        <div class="stat-card" v-for="s in statCards" :key="s.label">
          <div class="stat-value" :class="s.cls">{{ s.value }}</div>
          <div class="stat-label">{{ s.label }}</div>
        </div>
      </section>

      <!-- 1. 情绪变化趋势（折线+面积） -->
      <section class="card">
        <h3 class="card-title">情绪变化趋势</h3>
        <div class="chart-area" ref="trendArea">
          <canvas ref="trendCanvas"></canvas>
        </div>
        <div class="chart-legend">
          <span class="legend-item"
            ><i style="background: #6366f1"></i> 每日平均</span
          >
          <span class="legend-item"><i style="background: #ddd"></i> 零线</span>
        </div>
      </section>

      <!-- 2. 情绪波动范围（面积图：min~max 区间） -->
      <section class="card">
        <h3 class="card-title">情绪波动范围</h3>
        <div class="chart-area" ref="rangeArea">
          <canvas ref="rangeCanvas"></canvas>
        </div>
        <div class="chart-legend">
          <span class="legend-item"
            ><i style="background: rgba(99, 102, 241, 0.2)"></i>
            最低~最高区间</span
          >
          <span class="legend-item"
            ><i style="background: #6366f1"></i> 平均值</span
          >
        </div>
      </section>

      <!-- 3. 饼图 + 雷达图并排 -->
      <div class="card-row">
        <section class="card half">
          <h3 class="card-title">情绪类型分布</h3>
          <div class="chart-area small" ref="pieArea">
            <canvas ref="pieCanvas"></canvas>
          </div>
        </section>
        <section class="card half">
          <h3 class="card-title">情绪维度雷达</h3>
          <div class="chart-area small" ref="radarArea">
            <canvas ref="radarCanvas"></canvas>
          </div>
        </section>
      </div>

      <!-- 4. 情绪强度柱状图 + 散点图 -->
      <div class="card-row">
        <section class="card half">
          <h3 class="card-title">情绪强度变化</h3>
          <div class="chart-area small" ref="barArea">
            <canvas ref="barCanvas"></canvas>
          </div>
        </section>
        <section class="card half">
          <h3 class="card-title">情绪得分分布</h3>
          <div class="chart-area small" ref="scatterArea">
            <canvas ref="scatterCanvas"></canvas>
          </div>
        </section>
      </div>

      <!-- 5. 情绪频率条形统计 -->
      <section class="card">
        <h3 class="card-title">情绪频率统计</h3>
        <div v-if="hasDistribution" class="dist-bars">
          <div
            v-for="(count, label) in stats.emotion_distribution"
            :key="label"
            class="dist-row"
          >
            <span class="dist-label">{{ label }}</span>
            <div class="dist-bar-track">
              <div
                class="dist-bar-fill"
                :style="{ width: (count / maxDistCount) * 100 + '%' }"
                :class="distColor(label)"
              ></div>
            </div>
            <span class="dist-count">{{ count }}次</span>
          </div>
        </div>
        <div v-else class="empty">暂无数据</div>
      </section>

      <!-- 6. 最近情绪记录 -->
      <section class="card">
        <h3 class="card-title">最近情绪记录</h3>
        <div v-if="stats.recent_messages.length" class="recent-list">
          <div
            v-for="(msg, i) in stats.recent_messages"
            :key="i"
            class="recent-item"
          >
            <div class="recent-text">{{ msg.text }}</div>
            <div class="recent-meta">
              <span
                class="emotion-tag"
                :class="levelClass(msg.emotion_level)"
                >{{ msg.emotion_label }}</span
              >
              <span class="mono">{{ msg.score.toFixed(2) }}</span>
              <span class="time-text">{{ relTime(msg.created_at) }}</span>
              <span class="session-text">{{ msg.session_title }}</span>
            </div>
          </div>
        </div>
        <div v-else class="empty">暂无记录</div>
      </section>

      <!-- 7. 收藏会话 -->
      <section class="card">
        <h3 class="card-title">&#9733; 收藏会话</h3>
        <div v-if="favSessions.length" class="fav-sessions">
          <div
            v-for="(s, i) in displayedFavSessions"
            :key="s.session_id"
            class="fav-item"
            @click="goToSession(s.session_id)"
          >
            <span class="fav-title">{{ s.title }}</span>
            <span class="fav-time">{{ relTime(s.updated_at) }}</span>
          </div>
          <div v-if="favSessions.length > favDisplayLimit" class="fav-toggle">
            <button class="toggle-btn" @click="toggleFavDisplay">
              {{ favShowAll ? "收起" : `展开全部 (${favSessions.length})` }}
            </button>
          </div>
        </div>
        <div v-else class="empty">暂无收藏会话</div>
      </section>

      <!-- 8. 个性化情绪分析与推荐 -->
      <section class="card summary-card">
        <h3 class="card-title">&#128172; 个性化情绪分析与推荐</h3>
        <div class="summary-body" v-html="localSummaryHtml"></div>
      </section>
    </main>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick } from "vue";
import { useRouter } from "vue-router";
import { useAuth } from "../store/auth.js";
import * as api from "../api";

const router = useRouter();
const auth = useAuth();

const loading = ref(true);
const stats = ref({
  total_messages: 0,
  avg_score: 0,
  emotion_distribution: {},
  daily_trend: [],
  recent_messages: [],
  period_days: 30,
});

// canvas refs
const trendCanvas = ref(null),
  trendArea = ref(null);
const rangeCanvas = ref(null),
  rangeArea = ref(null);
const pieCanvas = ref(null),
  pieArea = ref(null);
const radarCanvas = ref(null),
  radarArea = ref(null);
const barCanvas = ref(null),
  barArea = ref(null);
const scatterCanvas = ref(null),
  scatterArea = ref(null);

// ---- 收藏会话 ----
const favSessions = ref([]);
const favDisplayLimit = ref(5);
const favShowAll = ref(false);

const displayedFavSessions = computed(() =>
  favShowAll.value
    ? favSessions.value
    : favSessions.value.slice(0, favDisplayLimit.value),
);

function toggleFavDisplay() {
  favShowAll.value = !favShowAll.value;
}

function goToSession(sessionId) {
  router.push(`/chat?session=${sessionId}`);
}

const summaryLoading = ref(false);
const aiSummaryHtml = ref("");

// ---- computed ----
const hasDistribution = computed(
  () => Object.keys(stats.value.emotion_distribution || {}).length > 0,
);
const maxDistCount = computed(() =>
  Math.max(...Object.values(stats.value.emotion_distribution || {}), 1),
);
const dominantEmotion = computed(() => {
  const e = Object.entries(stats.value.emotion_distribution || {});
  if (!e.length) return null;
  return e.sort((a, b) => b[1] - a[1])[0][0];
});
const statCards = computed(() => {
  const s = stats.value,
    t = s.daily_trend || [];
  // 情绪稳定性：标准差越小越稳定
  let stability = "-";
  if (t.length >= 2) {
    const scores = t.map((d) => d.avg_score || 0);
    const mean = scores.reduce((a, b) => a + b, 0) / scores.length;
    const variance =
      scores.reduce((a, v) => a + (v - mean) ** 2, 0) / scores.length;
    const sd = Math.sqrt(variance);
    stability = sd < 0.15 ? "稳定" : sd < 0.35 ? "波动" : "剧烈";
  }
  // 正面比例
  let posRatio = "-";
  if (t.length) {
    const posCount = t.filter((d) => (d.avg_score || 0) > 0.1).length;
    posRatio = Math.round((posCount / t.length) * 100) + "%";
  }
  return [
    { value: s.total_messages, label: "总对话数", cls: "" },
    {
      value: s.avg_score.toFixed(2),
      label: "平均情绪分数",
      cls: s.avg_score >= 0.2 ? "pos" : s.avg_score <= -0.2 ? "neg" : "neu",
    },
    { value: t.length || s.period_days, label: "统计天数", cls: "" },
    { value: dominantEmotion.value || "-", label: "主要情绪", cls: "neu" },
    {
      value: stability,
      label: "情绪稳定性",
      cls: stability === "稳定" ? "pos" : stability === "剧烈" ? "neg" : "neu",
    },
    { value: posRatio, label: "正面天数占比", cls: "" },
  ];
});

// ---- 个性化本地总结 ----
const localSummaryHtml = computed(() => {
  const s = stats.value,
    sc = s.avg_score,
    dom = dominantEmotion.value || "未知";
  const t = s.daily_trend || [];

  // 整体评估
  let overallColor, overallWord;
  if (sc >= 0.3) {
    overallColor = "#16a34a";
    overallWord = "积极阳光";
  } else if (sc >= 0) {
    overallColor = "#6366f1";
    overallWord = "平稳中性";
  } else if (sc >= -0.3) {
    overallColor = "#d97706";
    overallWord = "略显低落";
  } else {
    overallColor = "#dc2626";
    overallWord = "较为低落";
  }

  let h = `<h4>整体评估</h4>`;
  h += `<p>您近期的情绪状态为<b style="color:${overallColor}">${overallWord}</b>，平均得分 ${sc.toFixed(2)}，主要表现为「${dom}」。`;

  // 趋势
  if (t.length >= 3) {
    const r3 = t.slice(-3).map((d) => d.avg_score || 0);
    const o3 = t.slice(-6, -3).map((d) => d.avg_score || 0);
    if (o3.length) {
      const ra = r3.reduce((a, b) => a + b, 0) / r3.length;
      const oa = o3.reduce((a, b) => a + b, 0) / o3.length;
      const diff = ra - oa;
      if (diff > 0.1)
        h += `近期情绪呈<b style="color:#16a34a">上升趋势</b>（+${diff.toFixed(2)}），情况在好转。`;
      else if (diff < -0.1)
        h += `近期情绪呈<b style="color:#dc2626">下降趋势</b>（${diff.toFixed(2)}），需要多关注自己。`;
      else h += `近期情绪保持<b>相对稳定</b>。`;
    }
  }
  h += `</p>`;

  // 波动分析
  if (t.length >= 2) {
    const scores = t.map((d) => d.avg_score || 0);
    const mean = scores.reduce((a, b) => a + b, 0) / scores.length;
    const sd = Math.sqrt(
      scores.reduce((a, v) => a + (v - mean) ** 2, 0) / scores.length,
    );
    h += `<h4>波动分析</h4><p>情绪波动幅度：${sd < 0.15 ? "<b style='color:#16a34a'>较小</b>，情绪管理良好" : sd < 0.35 ? "<b style='color:#d97706'>中等</b>，有一定起伏" : "<b style='color:#dc2626'>较大</b>，建议关注情绪调节"}。`;
    // 最高/最低天
    const maxDay = t.reduce((a, b) =>
      (b.avg_score || 0) > (a.avg_score || 0) ? b : a,
    );
    const minDay = t.reduce((a, b) =>
      (b.avg_score || 0) < (a.avg_score || 0) ? b : a,
    );
    h += `情绪最佳日：<b style="color:#16a34a">${maxDay.date}</b>（${maxDay.avg_score}），最差日：<b style="color:#dc2626">${minDay.date}</b>（${minDay.avg_score}）。</p>`;
  }

  // 个性化推荐
  h += `<h4>个性化推荐</h4><div class="rec-grid">`;
  const recs = getRecommendations(sc, t, dom);
  recs.forEach((r) => {
    h += `<div class="rec-item"><span class="rec-icon">${r.icon}</span><div class="rec-content"><div class="rec-title">${r.title}</div><div class="rec-desc">${r.desc}</div></div></div>`;
  });
  h += `</div>`;

  return h;
});

function getRecommendations(score, trend, dom) {
  const recs = [];
  const l = (dom || "").toLowerCase();

  if (score <= -0.2) {
    recs.push({
      icon: "&#127947;",
      title: "适度运动",
      desc: "每天20分钟有氧运动能有效改善低落情绪",
    });
    recs.push({
      icon: "&#128214;",
      title: "情绪日记",
      desc: "每天记录3件感恩/开心的小事，培养积极视角",
    });
    recs.push({
      icon: "&#128172;",
      title: "倾诉交流",
      desc: "与信任的人聊聊感受，不要独自承受",
    });
  } else if (score <= 0.2) {
    recs.push({
      icon: "&#127748;",
      title: "正念冥想",
      desc: "每天5分钟呼吸练习，帮助情绪稳定",
    });
    recs.push({
      icon: "&#127912;",
      title: "培养兴趣",
      desc: "尝试一个新的爱好，给生活增添色彩",
    });
    recs.push({
      icon: "&#129309;",
      title: "社交互动",
      desc: "保持规律社交，人际连结是情绪的稳定器",
    });
  } else {
    recs.push({
      icon: "&#127881;",
      title: "分享快乐",
      desc: "你的积极状态能感染身边的人，传递正能量",
    });
    recs.push({
      icon: "&#128218;",
      title: "持续成长",
      desc: "尝试挑战新目标，让积极情绪有更多来源",
    });
    recs.push({
      icon: "&#128150;",
      title: "关爱他人",
      desc: "在保持自身积极的同时，关注身边人的情绪",
    });
  }

  if (l.includes("焦虑") || l.includes("紧张")) {
    recs.push({
      icon: "&#127788;",
      title: "深呼吸放松",
      desc: "4-7-8呼吸法：吸气4秒、屏息7秒、呼气8秒",
    });
  }
  if (l.includes("愤怒") || l.includes("烦躁")) {
    recs.push({
      icon: "&#127754;",
      title: "冷静技巧",
      desc: "感到烦躁时暂停6秒，数6个深呼吸再回应",
    });
  }
  if (trend.length >= 3) {
    const recent = trend.slice(-3).map((d) => d.avg_score || 0);
    const older = trend.slice(-6, -3).map((d) => d.avg_score || 0);
    if (
      older.length &&
      recent.reduce((a, b) => a + b, 0) / recent.length <
        older.reduce((a, b) => a + b, 0) / older.length - 0.1
    ) {
      recs.push({
        icon: "&#128736;",
        title: "寻求专业帮助",
        desc: "如果低落持续，建议咨询专业心理咨询师",
      });
    }
  }

  return recs.slice(0, 4);
}

// ---- helpers ----
function scoreClass(s) {
  return s >= 0.2 ? "pos" : s <= -0.2 ? "neg" : "neu";
}
function levelClass(l) {
  return `lv-${l || "low"}`;
}
function distColor(label) {
  const l = (label || "").toLowerCase();
  if (l.includes("兴奋") || l.includes("开心") || l.includes("愉快"))
    return "c-pos";
  if (l.includes("低落") || l.includes("沮丧") || l.includes("负面"))
    return "c-neg";
  return "c-neu";
}
function relTime(iso) {
  if (!iso) return "";
  const d = new Date(iso),
    now = new Date(),
    m = Math.floor((now - d) / 60000);
  if (m < 1) return "刚刚";
  if (m < 60) return `${m}分钟前`;
  if (m < 1440) return `${Math.floor(m / 60)}小时前`;
  return d.toLocaleDateString("zh-CN");
}

// ---- load ----
async function loadStats() {
  loading.value = true;
  try {
    const [statsRes, favRes] = await Promise.all([
      api.getEmotionStats({ days: 30 }),
      api.getFavoriteSessions().catch(() => ({ data: [] })),
    ]);
    stats.value = statsRes.data;
    favSessions.value = favRes.data || [];
  } catch (e) {
    console.error("加载失败:", e);
  }
  loading.value = false;
  await nextTick();
  drawTrend();
  drawRange();
  drawPie();
  drawRadar();
  drawBar();
  drawScatter();
}

// ==================== Canvas 工具 ====================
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
function noData(ctx, W, H, text = "暂无数据") {
  ctx.fillStyle = "#ccc";
  ctx.font = "14px sans-serif";
  ctx.textAlign = "center";
  ctx.fillText(text, W / 2, H / 2);
}

// ---- 1. 折线趋势图 ----
function drawTrend() {
  const r = initCanvas(trendCanvas, trendArea);
  if (!r) return;
  const { ctx, W, H } = r;
  const data = stats.value.daily_trend || [];
  if (!data.length) {
    noData(ctx, W, H, "暂无趋势数据，去聊聊天吧~");
    return;
  }
  const pad = { t: 20, r: 20, b: 40, l: 50 };
  const cw = W - pad.l - pad.r,
    ch = H - pad.t - pad.b,
    n = data.length;

  // Y轴
  ctx.strokeStyle = "#f0f0f0";
  ctx.lineWidth = 1;
  ctx.fillStyle = "#999";
  ctx.font = "11px sans-serif";
  ctx.textAlign = "right";
  [-1, -0.5, 0, 0.5, 1].forEach((v) => {
    const y = pad.t + ch - ((v + 1) / 2) * ch;
    ctx.beginPath();
    ctx.moveTo(pad.l, y);
    ctx.lineTo(W - pad.r, y);
    ctx.stroke();
    ctx.fillText(v.toString(), pad.l - 8, y + 4);
  });
  ctx.save();
  ctx.translate(14, H / 2);
  ctx.rotate(-Math.PI / 2);
  ctx.textAlign = "center";
  ctx.fillStyle = "#666";
  ctx.fillText("情绪分数", 0, 0);
  ctx.restore();

  // X轴
  ctx.textAlign = "center";
  ctx.fillStyle = "#999";
  const step = n > 14 ? Math.ceil(n / 14) : 1;
  data.forEach((d, i) => {
    if (i % step && i !== n - 1) return;
    const x = pad.l + (i / (n - 1 || 1)) * cw;
    ctx.fillText((d.date || "").slice(5), x, H - pad.b + 18);
  });

  // 零线
  const zy = pad.t + ch / 2;
  ctx.strokeStyle = "#ccc";
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.moveTo(pad.l, zy);
  ctx.lineTo(W - pad.r, zy);
  ctx.stroke();

  // 面积
  ctx.beginPath();
  data.forEach((d, i) => {
    const x = pad.l + (i / (n - 1 || 1)) * cw,
      y = pad.t + ch - ((d.avg_score + 1) / 2) * ch;
    i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
  });
  ctx.lineTo(pad.l + cw, zy);
  ctx.lineTo(pad.l, zy);
  ctx.closePath();
  const g = ctx.createLinearGradient(0, pad.t, 0, H - pad.b);
  g.addColorStop(0, "rgba(99,102,241,0.25)");
  g.addColorStop(0.5, "rgba(99,102,241,0.05)");
  g.addColorStop(1, "rgba(99,102,241,0.15)");
  ctx.fillStyle = g;
  ctx.fill();

  // 折线
  ctx.beginPath();
  ctx.strokeStyle = "#6366f1";
  ctx.lineWidth = 2.5;
  ctx.lineJoin = "round";
  ctx.lineCap = "round";
  data.forEach((d, i) => {
    const x = pad.l + (i / (n - 1 || 1)) * cw,
      y = pad.t + ch - ((d.avg_score + 1) / 2) * ch;
    i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
  });
  ctx.stroke();

  // 数据点
  data.forEach((d, i) => {
    const x = pad.l + (i / (n - 1 || 1)) * cw,
      y = pad.t + ch - ((d.avg_score + 1) / 2) * ch;
    ctx.beginPath();
    ctx.arc(x, y, 4, 0, Math.PI * 2);
    ctx.fillStyle = "#fff";
    ctx.fill();
    ctx.strokeStyle = "#6366f1";
    ctx.lineWidth = 2;
    ctx.stroke();
  });
}

// ---- 2. 波动范围图（min-max区间面积） ----
function drawRange() {
  const r = initCanvas(rangeCanvas, rangeArea);
  if (!r) return;
  const { ctx, W, H } = r;
  const data = stats.value.daily_trend || [];
  if (!data.length) {
    noData(ctx, W, H, "暂无波动数据");
    return;
  }
  const pad = { t: 20, r: 20, b: 40, l: 50 };
  const cw = W - pad.l - pad.r,
    ch = H - pad.t - pad.b,
    n = data.length;

  // Y轴
  ctx.strokeStyle = "#f0f0f0";
  ctx.lineWidth = 1;
  ctx.fillStyle = "#999";
  ctx.font = "11px sans-serif";
  ctx.textAlign = "right";
  [-1, -0.5, 0, 0.5, 1].forEach((v) => {
    const y = pad.t + ch - ((v + 1) / 2) * ch;
    ctx.beginPath();
    ctx.moveTo(pad.l, y);
    ctx.lineTo(W - pad.r, y);
    ctx.stroke();
    ctx.fillText(v.toString(), pad.l - 8, y + 4);
  });
  // 零线
  const zy = pad.t + ch / 2;
  ctx.strokeStyle = "#ccc";
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.moveTo(pad.l, zy);
  ctx.lineTo(W - pad.r, zy);
  ctx.stroke();
  // X轴
  ctx.textAlign = "center";
  ctx.fillStyle = "#999";
  const step = n > 14 ? Math.ceil(n / 14) : 1;
  data.forEach((d, i) => {
    if (i % step && i !== n - 1) return;
    const x = pad.l + (i / (n - 1 || 1)) * cw;
    ctx.fillText((d.date || "").slice(5), x, H - pad.b + 18);
  });

  // min-max 区间填充
  const toY = (v) => pad.t + ch - ((v + 1) / 2) * ch;
  const toX = (i) => pad.l + (i / (n - 1 || 1)) * cw;

  ctx.beginPath();
  data.forEach((d, i) => {
    const x = toX(i);
    i === 0
      ? ctx.moveTo(x, toY(d.max_score || d.avg_score || 0))
      : ctx.lineTo(x, toY(d.max_score || d.avg_score || 0));
  });
  for (let i = n - 1; i >= 0; i--) {
    const x = toX(i);
    ctx.lineTo(x, toY(data[i].min_score || data[i].avg_score || 0));
  }
  ctx.closePath();
  ctx.fillStyle = "rgba(99,102,241,0.15)";
  ctx.fill();

  // 平均值线
  ctx.beginPath();
  ctx.strokeStyle = "#6366f1";
  ctx.lineWidth = 2;
  ctx.lineJoin = "round";
  data.forEach((d, i) => {
    const x = toX(i),
      y = toY(d.avg_score || 0);
    i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
  });
  ctx.stroke();

  // 最高/最低标注
  data.forEach((d, i) => {
    const x = toX(i);
    // max点
    ctx.beginPath();
    ctx.arc(x, toY(d.max_score || d.avg_score || 0), 3, 0, Math.PI * 2);
    ctx.fillStyle = "rgba(99,102,241,0.5)";
    ctx.fill();
    // min点
    ctx.beginPath();
    ctx.arc(x, toY(d.min_score || d.avg_score || 0), 3, 0, Math.PI * 2);
    ctx.fillStyle = "rgba(220,38,38,0.4)";
    ctx.fill();
  });
}

// ---- 3. 饼图 ----
function drawPie() {
  const r = initCanvas(pieCanvas, pieArea);
  if (!r) return;
  const { ctx, W, H } = r;
  const entries = Object.entries(stats.value.emotion_distribution || {});
  if (!entries.length) {
    noData(ctx, W, H, "暂无分布数据");
    return;
  }
  const colors = [
    "#6366f1",
    "#f59e0b",
    "#10b981",
    "#ef4444",
    "#3b82f6",
    "#8b5cf6",
    "#ec4899",
    "#14b8a6",
  ];
  const cx = W / 2,
    cy = H / 2 - 5,
    radius = Math.min(W, H) / 2 - 40;
  let angle = -Math.PI / 2;
  const total = entries.reduce((s, e) => s + e[1], 0);
  entries.forEach(([label, val], i) => {
    const slice = (val / total) * Math.PI * 2;
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.arc(cx, cy, radius, angle, angle + slice);
    ctx.fillStyle = colors[i % colors.length];
    ctx.fill();
    const mid = angle + slice / 2;
    const lx = cx + (radius + 22) * Math.cos(mid),
      ly = cy + (radius + 22) * Math.sin(mid);
    ctx.fillStyle = "#333";
    ctx.font = "11px sans-serif";
    ctx.textAlign = "center";
    ctx.fillText(`${label}(${val})`, lx, ly + 4);
    angle += slice;
  });
  ctx.fillStyle = "#fff";
  ctx.beginPath();
  ctx.arc(cx, cy, radius * 0.42, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "#333";
  ctx.font = "bold 14px sans-serif";
  ctx.textAlign = "center";
  ctx.fillText(`${total}条`, cx, cy - 3);
  ctx.font = "10px sans-serif";
  ctx.fillStyle = "#888";
  ctx.fillText("总记录", cx, cy + 13);
}

// ---- 4. 雷达图 ----
function drawRadar() {
  const r = initCanvas(radarCanvas, radarArea);
  if (!r) return;
  const { ctx, W, H } = r;
  const dist = stats.value.emotion_distribution || {};
  const entries = Object.entries(dist);
  if (entries.length < 3) {
    noData(ctx, W, H, "需要至少3种情绪类型");
    return;
  }

  const cx = W / 2,
    cy = H / 2,
    maxR = Math.min(W, H) / 2 - 40;
  const n = entries.length;
  const total = entries.reduce((s, e) => s + e[1], 0);
  const colors = [
    "#6366f1",
    "#f59e0b",
    "#10b981",
    "#ef4444",
    "#3b82f6",
    "#8b5cf6",
    "#ec4899",
    "#14b8a6",
  ];

  // 画网格
  for (let level = 1; level <= 4; level++) {
    const lr = (level / 4) * maxR;
    ctx.beginPath();
    for (let i = 0; i <= n; i++) {
      const a = -Math.PI / 2 + (i % n) * ((Math.PI * 2) / n);
      const x = cx + lr * Math.cos(a),
        y = cy + lr * Math.sin(a);
      i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
    }
    ctx.strokeStyle = "#f0f0f0";
    ctx.lineWidth = 1;
    ctx.stroke();
  }

  // 画轴线 + 标签
  for (let i = 0; i < n; i++) {
    const a = -Math.PI / 2 + i * ((Math.PI * 2) / n);
    const ex = cx + maxR * Math.cos(a),
      ey = cy + maxR * Math.sin(a);
    ctx.beginPath();
    ctx.moveTo(cx, cy);
    ctx.lineTo(ex, ey);
    ctx.strokeStyle = "#e0e0e0";
    ctx.stroke();
    // 标签
    const lx = cx + (maxR + 20) * Math.cos(a),
      ly = cy + (maxR + 20) * Math.sin(a);
    ctx.fillStyle = "#555";
    ctx.font = "11px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(entries[i][0], lx, ly);
  }

  // 画数据区域
  ctx.beginPath();
  entries.forEach(([_, val], i) => {
    const a = -Math.PI / 2 + i * ((Math.PI * 2) / n);
    const ratio = val / total;
    const r = ratio * maxR * 3; // 放大显示
    const x = cx + Math.min(r, maxR) * Math.cos(a),
      y = cy + Math.min(r, maxR) * Math.sin(a);
    i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
  });
  ctx.closePath();
  ctx.fillStyle = "rgba(99,102,241,0.2)";
  ctx.fill();
  ctx.strokeStyle = "#6366f1";
  ctx.lineWidth = 2;
  ctx.stroke();

  // 数据点
  entries.forEach(([_, val], i) => {
    const a = -Math.PI / 2 + i * ((Math.PI * 2) / n);
    const ratio = val / total;
    const rv = Math.min(ratio * maxR * 3, maxR);
    const x = cx + rv * Math.cos(a),
      y = cy + rv * Math.sin(a);
    ctx.beginPath();
    ctx.arc(x, y, 4, 0, Math.PI * 2);
    ctx.fillStyle = colors[i % colors.length];
    ctx.fill();
    ctx.strokeStyle = "#fff";
    ctx.lineWidth = 1.5;
    ctx.stroke();
  });
}

// ---- 5. 柱状图 ----
function drawBar() {
  const r = initCanvas(barCanvas, barArea);
  if (!r) return;
  const { ctx, W, H } = r;
  const data = stats.value.daily_trend || [];
  if (!data.length) {
    noData(ctx, W, H);
    return;
  }
  const pad = { t: 16, r: 16, b: 36, l: 40 };
  const cw = W - pad.l - pad.r,
    ch = H - pad.t - pad.b;
  const n = data.length;
  const maxV = Math.max(...data.map((d) => Math.abs(d.avg_score || 0)), 0.5);
  ctx.strokeStyle = "#f0f0f0";
  ctx.lineWidth = 1;
  ctx.fillStyle = "#999";
  ctx.font = "10px sans-serif";
  ctx.textAlign = "right";
  for (let i = 0; i <= 4; i++) {
    const v = (maxV * i) / 4,
      y = pad.t + ch - (v / maxV) * ch;
    ctx.beginPath();
    ctx.moveTo(pad.l, y);
    ctx.lineTo(W - pad.r, y);
    ctx.stroke();
    ctx.fillText(v.toFixed(1), pad.l - 5, y + 3);
  }
  const zeroY = pad.t + ch;
  ctx.strokeStyle = "#ccc";
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.moveTo(pad.l, zeroY);
  ctx.lineTo(W - pad.r, zeroY);
  ctx.stroke();
  const bw = Math.max(Math.floor(cw / n) - 4, 8);
  data.forEach((d, i) => {
    const x = pad.l + (i / (n - 1 || 1)) * cw - bw / 2;
    const v = d.avg_score || 0;
    const h = (Math.abs(v) / maxV) * ch;
    const y = v >= 0 ? zeroY - h : zeroY;
    ctx.fillStyle = v >= 0 ? "rgba(22,163,74,0.7)" : "rgba(220,38,38,0.7)";
    ctx.fillRect(x, y, bw, h);
    if (n <= 15 || i % Math.ceil(n / 10) === 0 || i === n - 1) {
      ctx.fillStyle = "#999";
      ctx.font = "9px sans-serif";
      ctx.textAlign = "center";
      ctx.fillText((d.date || "").slice(5), x + bw / 2, H - pad.b + 14);
    }
  });
}

// ---- 6. 散点图（每条消息的得分） ----
function drawScatter() {
  const r = initCanvas(scatterCanvas, scatterArea);
  if (!r) return;
  const { ctx, W, H } = r;
  const msgs = stats.value.recent_messages || [];
  const data = stats.value.daily_trend || [];
  if (!msgs.length && !data.length) {
    noData(ctx, W, H, "暂无得分数据");
    return;
  }

  const pad = { t: 16, r: 16, b: 36, l: 40 };
  const cw = W - pad.l - pad.r,
    ch = H - pad.t - pad.b;

  // Y轴：-1到1
  ctx.strokeStyle = "#f0f0f0";
  ctx.lineWidth = 1;
  ctx.fillStyle = "#999";
  ctx.font = "10px sans-serif";
  ctx.textAlign = "right";
  [-1, -0.5, 0, 0.5, 1].forEach((v) => {
    const y = pad.t + ch - ((v + 1) / 2) * ch;
    ctx.beginPath();
    ctx.moveTo(pad.l, y);
    ctx.lineTo(W - pad.r, y);
    ctx.stroke();
    ctx.fillText(v.toFixed(1), pad.l - 5, y + 3);
  });
  // 零线
  const zy = pad.t + ch / 2;
  ctx.strokeStyle = "#ccc";
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(pad.l, zy);
  ctx.lineTo(W - pad.r, zy);
  ctx.stroke();

  // 散点
  if (msgs.length) {
    const n = msgs.length;
    msgs.forEach((m, i) => {
      const x = pad.l + (i / (n - 1 || 1)) * cw;
      const y = pad.t + ch - (((m.score || 0) + 1) / 2) * ch;
      ctx.beginPath();
      ctx.arc(x, y, 5, 0, Math.PI * 2);
      ctx.fillStyle =
        (m.score || 0) >= 0 ? "rgba(22,163,74,0.6)" : "rgba(220,38,38,0.6)";
      ctx.fill();
      ctx.strokeStyle = "#fff";
      ctx.lineWidth = 1;
      ctx.stroke();
    });
    // X轴
    ctx.fillStyle = "#999";
    ctx.font = "9px sans-serif";
    ctx.textAlign = "center";
    msgs.forEach((m, i) => {
      if (i % Math.ceil(n / 8) !== 0 && i !== n - 1) return;
      const x = pad.l + (i / (n - 1 || 1)) * cw;
      ctx.fillText(relTime(m.created_at).slice(0, 5), x, H - pad.b + 14);
    });
  }
}

async function handleLogout() {
  if (confirm("确定要登出吗？")) {
    await auth.logout();
    router.push("/chat");
  }
}
onMounted(() => {
  loadStats();
});
</script>

<style scoped>
.profile-container {
  display: flex;
  flex-direction: column;
  height: 100vh;
  overflow-y: auto;
  background: #f5f7fa;
}
.profile-container::-webkit-scrollbar {
  width: 6px;
}
.profile-container::-webkit-scrollbar-track {
  background: transparent;
}
.profile-container::-webkit-scrollbar-thumb {
  background: rgba(0, 0, 0, 0.15);
  border-radius: 3px;
}
.profile-container::-webkit-scrollbar-thumb:hover {
  background: rgba(0, 0, 0, 0.3);
}
.profile-header {
  background: #fff;
  border-bottom: 1px solid #e8e8e8;
  padding: 0 24px;
  display: flex;
  align-items: center;
  height: 60px;
  gap: 16px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
}
.back-btn {
  background: none;
  border: 1px solid #ddd;
  border-radius: 8px;
  padding: 6px 14px;
  cursor: pointer;
  font-size: 14px;
  color: #555;
}
.back-btn:hover {
  background: #f5f5f5;
  border-color: #aaa;
}
.logo {
  font-size: 20px;
  font-weight: 700;
  color: #333;
  margin: 0;
  flex: 1;
}
.header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}
.user-name {
  font-size: 14px;
  font-weight: 600;
  color: #555;
}
.logout-btn {
  padding: 6px 16px;
  border: 1px solid #ddd;
  border-radius: 6px;
  background: #fff;
  cursor: pointer;
  font-size: 13px;
  color: #666;
}
.logout-btn:hover {
  border-color: #f44336;
  color: #f44336;
}

.profile-main {
  max-width: 900px;
  width: 100%;
  margin: 0 auto;
  padding: 24px;
}

.stats-cards {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 14px;
  margin-bottom: 24px;
}
.stat-card {
  background: #fff;
  border-radius: 12px;
  padding: 18px;
  text-align: center;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
}
.stat-value {
  font-size: 24px;
  font-weight: 700;
  margin-bottom: 2px;
  color: #333;
}
.stat-value.pos {
  color: #16a34a;
}
.stat-value.neg {
  color: #dc2626;
}
.stat-value.neu {
  color: #6366f1;
}
.stat-label {
  font-size: 12px;
  color: #888;
}

.card {
  background: #fff;
  border-radius: 12px;
  padding: 24px;
  margin-bottom: 20px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
}
.card-title {
  font-size: 17px;
  font-weight: 600;
  color: #333;
  margin: 0 0 16px;
}
.card-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin-bottom: 20px;
}
.half {
  margin-bottom: 0;
}

.chart-area {
  position: relative;
  width: 100%;
  height: 300px;
}
.chart-area.small {
  height: 260px;
}
.chart-area canvas {
  display: block;
}
.chart-legend {
  display: flex;
  justify-content: center;
  gap: 24px;
  margin-top: 8px;
}
.legend-item {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: #888;
}
.legend-item i {
  width: 20px;
  height: 3px;
  border-radius: 2px;
  display: inline-block;
}

.dist-bars {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.dist-row {
  display: flex;
  align-items: center;
  gap: 12px;
}
.dist-label {
  width: 90px;
  font-size: 13px;
  color: #555;
  text-align: right;
  flex-shrink: 0;
}
.dist-bar-track {
  flex: 1;
  height: 22px;
  background: #f0f0f0;
  border-radius: 11px;
  overflow: hidden;
}
.dist-bar-fill {
  height: 100%;
  border-radius: 11px;
  transition: width 0.6s;
  min-width: 4px;
}
.c-pos {
  background: linear-gradient(90deg, #86efac, #22c55e);
}
.c-neg {
  background: linear-gradient(90deg, #fca5a5, #ef4444);
}
.c-neu {
  background: linear-gradient(90deg, #c7d2fe, #6366f1);
}
.dist-count {
  width: 42px;
  font-size: 12px;
  color: #888;
  text-align: right;
}

.recent-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.recent-item {
  padding: 14px 16px;
  background: #fafafa;
  border-radius: 10px;
  border-left: 3px solid #6366f1;
}
.recent-text {
  font-size: 14px;
  color: #333;
  margin-bottom: 8px;
  line-height: 1.5;
}
.recent-meta {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}
.emotion-tag {
  padding: 2px 10px;
  border-radius: 10px;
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
.mono {
  font-family: monospace;
  font-size: 12px;
  color: #888;
}
.time-text {
  font-size: 11px;
  color: #aaa;
}
.session-text {
  font-size: 11px;
  color: #bbb;
  max-width: 120px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* 收藏会话 */
.fav-sessions {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.fav-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  background: #fafafa;
  border-radius: 10px;
  cursor: pointer;
  transition: background 0.15s;
  border: 1px solid #f0f0f0;
}
.fav-item:hover {
  background: #eef2ff;
  border-color: #c7d2fe;
}
.fav-title {
  font-size: 14px;
  color: #333;
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  flex: 1;
  margin-right: 12px;
}
.fav-time {
  font-size: 11px;
  color: #bbb;
  flex-shrink: 0;
}
.fav-toggle {
  text-align: center;
  padding-top: 4px;
}
.toggle-btn {
  background: none;
  border: 1px solid #ddd;
  border-radius: 8px;
  padding: 6px 20px;
  font-size: 13px;
  color: #666;
  cursor: pointer;
  transition: all 0.15s;
}
.toggle-btn:hover {
  border-color: #6366f1;
  color: #6366f1;
  background: #eef2ff;
}

/* 总结 */
.summary-card {
  border-top: 3px solid #6366f1;
}
.summary-loading {
  display: flex;
  align-items: center;
  gap: 10px;
  color: #888;
  font-size: 14px;
  padding: 20px;
}
.summary-body {
  font-size: 14px;
  line-height: 1.8;
  color: #444;
}
.summary-body h4 {
  font-size: 15px;
  color: #1a1a2e;
  margin: 18px 0 8px;
  padding-bottom: 4px;
  border-bottom: 2px solid #eef2ff;
}
.summary-body p {
  margin: 0 0 8px;
}

.rec-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
  margin-top: 12px;
}
.rec-item {
  display: flex;
  gap: 10px;
  padding: 12px;
  background: #f8f9fb;
  border-radius: 10px;
}
.rec-icon {
  font-size: 24px;
  flex-shrink: 0;
}
.rec-title {
  font-weight: 700;
  font-size: 13px;
  color: #1a1a2e;
  margin-bottom: 2px;
}
.rec-desc {
  font-size: 12px;
  color: #666;
  line-height: 1.5;
}

.ai-section {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid #eef2ff;
}
.ai-title {
  font-size: 15px;
  color: #6366f1;
  margin: 0 0 8px;
  font-weight: 700;
}

.gen-btn {
  display: block;
  width: 100%;
  max-width: 280px;
  margin: 16px auto 0;
  padding: 11px 0;
  background: linear-gradient(135deg, #6366f1, #4f46e5);
  color: #fff;
  border: none;
  border-radius: 10px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
}
.gen-btn:hover {
  opacity: 0.9;
}

.loading-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 400px;
  color: #999;
}
.spinner {
  width: 36px;
  height: 36px;
  border: 3px solid #eee;
  border-top-color: #6366f1;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
  margin-bottom: 16px;
}
.spinner.sm {
  width: 20px;
  height: 20px;
  border-width: 2px;
  margin-bottom: 0;
}
@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}
.empty {
  text-align: center;
  color: #bbb;
  padding: 40px;
  font-size: 14px;
}

@media (max-width: 700px) {
  .stats-cards {
    grid-template-columns: repeat(2, 1fr);
  }
  .card-row {
    grid-template-columns: 1fr;
  }
  .rec-grid {
    grid-template-columns: 1fr;
  }
  .dist-label {
    width: 70px;
    font-size: 12px;
  }
}
</style>
