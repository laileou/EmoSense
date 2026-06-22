<template>
  <div class="auth-container">
    <div class="auth-card">
      <div class="auth-header">
        <h1>EmotionChat</h1>
        <p>您的情感陪伴助手</p>
      </div>

      <!-- 登录表单 -->
      <div v-if="!isRegister" class="auth-form">
        <h2>登录</h2>

        <div class="form-group">
          <label>用户名</label>
          <input
            v-model="username"
            type="text"
            placeholder="输入用户名"
            @keyup.enter="handleLogin"
          />
        </div>

        <div class="form-group">
          <label>密码</label>
          <input
            v-model="password"
            type="password"
            placeholder="输入密码"
            @keyup.enter="handleLogin"
          />
        </div>

        <button class="submit-btn" @click="handleLogin" :disabled="loading">
          {{ loading ? "登录中..." : "登录" }}
        </button>

        <p class="toggle-auth">
          还没有账户？
          <a href="#" @click.prevent="isRegister = true">立即注册</a>
        </p>
      </div>

      <!-- 注册表单 -->
      <div v-else class="auth-form">
        <h2>注册</h2>

        <div class="form-group">
          <label>用户名</label>
          <input v-model="username" type="text" placeholder="输入用户名" />
        </div>

        <div class="form-group">
          <label>密码</label>
          <input v-model="password" type="password" placeholder="至少6个字符" />
        </div>

        <div class="form-group">
          <label>确认密码</label>
          <input
            v-model="password2"
            type="password"
            placeholder="再次输入密码"
            @keyup.enter="handleRegister"
          />
        </div>

        <button class="submit-btn" @click="handleRegister" :disabled="loading">
          {{ loading ? "注册中..." : "注册" }}
        </button>

        <p class="toggle-auth">
          已有账户？
          <a href="#" @click.prevent="isRegister = false">返回登录</a>
        </p>
      </div>

      <div class="divider">或</div>

      <button class="guest-btn" @click="handleGuestMode">以游客身份继续</button>
      <p class="guest-hint">游客模式下的会话关闭后无法恢复</p>

      <div class="divider">-</div>

      <button class="admin-btn" @click="showAdminLogin = true">
        管理员登录
      </button>

      <!-- 管理员登录模态框 -->
      <div
        v-if="showAdminLogin"
        class="modal-overlay"
        @click.self="showAdminLogin = false"
      >
        <div class="modal-card">
          <h3>管理员登录</h3>
          <div class="form-group">
            <label>账号</label>
            <input
              v-model="adminUsername"
              type="text"
              placeholder="请输入管理员账号"
              @keyup.enter="handleAdminLogin"
            />
          </div>
          <div class="form-group">
            <label>密码</label>
            <input
              v-model="adminPassword"
              type="password"
              placeholder="请输入管理员密码"
              @keyup.enter="handleAdminLogin"
            />
          </div>
          <div v-if="adminError" class="error-message">{{ adminError }}</div>
          <button
            class="submit-btn"
            @click="handleAdminLogin"
            :disabled="loading"
          >
            {{ loading ? "登录中..." : "登录" }}
          </button>
          <button class="modal-close" @click="showAdminLogin = false">
            &times;
          </button>
        </div>
      </div>
    </div>

    <!-- 错误弹窗 -->
    <div
      v-if="showErrorModal"
      class="modal-overlay"
      @click.self="showErrorModal = false"
    >
      <div class="modal-card">
        <h3>&#9888; 提示</h3>
        <p class="modal-error-text">{{ error }}</p>
        <button class="submit-btn" @click="showErrorModal = false">确定</button>
        <button class="modal-close" @click="showErrorModal = false">
          &times;
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
import { useAuth } from "../store/auth.js";

const router = useRouter();
const auth = useAuth();
const { register, login } = auth;

const isRegister = ref(false);
const username = ref("");
const password = ref("");
const password2 = ref("");
const loading = ref(false);
const error = ref(null);

// 管理员登录
const showAdminLogin = ref(false);
const adminUsername = ref("");
const adminPassword = ref("");
const adminError = ref(null);
const showErrorModal = ref(false);

const handleLogin = async () => {
  error.value = null;
  if (!username.value || !password.value) {
    error.value = "请输入用户名和密码";
    showErrorModal.value = true;
    return;
  }

  loading.value = true;
  try {
    await login(username.value, password.value);
    router.push("/chat");
  } catch (err) {
    error.value = err.message;
    showErrorModal.value = true;
  } finally {
    loading.value = false;
  }
};

const handleRegister = async () => {
  error.value = null;
  showErrorModal.value = false;
  if (!username.value) {
    error.value = "请输入用户名";
    showErrorModal.value = true;
    return;
  }
  if (!password.value) {
    error.value = "请输入密码";
    showErrorModal.value = true;
    return;
  }
  if (password.value.length < 6) {
    error.value = "密码至少6个字符";
    showErrorModal.value = true;
    return;
  }
  if (!password2.value) {
    error.value = "请确认密码";
    showErrorModal.value = true;
    return;
  }
  if (password.value !== password2.value) {
    error.value = "两次密码不一致";
    showErrorModal.value = true;
    return;
  }

  loading.value = true;
  try {
    await register(username.value, "", password.value, password2.value);
    router.push("/chat");
  } catch (err) {
    error.value = err.message;
    showErrorModal.value = true;
  } finally {
    loading.value = false;
  }
};

const handleGuestMode = () => {
  router.push("/chat");
};

const handleAdminLogin = async () => {
  adminError.value = null;
  if (!adminUsername.value || !adminPassword.value) {
    adminError.value = "请输入账号和密码";
    return;
  }
  loading.value = true;
  try {
    await login(adminUsername.value, adminPassword.value);
    if (!auth.user?.is_staff) {
      await logout();
      adminError.value = "非管理员无法登录";
      return;
    }
    router.push("/admin");
  } catch (err) {
    adminError.value = "登录失败: " + err.message;
  } finally {
    loading.value = false;
  }
};
</script>

<style scoped>
.auth-container {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 100vh;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.auth-card {
  background: white;
  border-radius: 12px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.2);
  padding: 40px;
  width: 100%;
  max-width: 400px;
}

.auth-header {
  text-align: center;
  margin-bottom: 30px;
}

.auth-header h1 {
  font-size: 28px;
  color: #333;
  margin: 0 0 10px 0;
}

.auth-header p {
  color: #666;
  margin: 0;
  font-size: 14px;
}

.auth-form h2 {
  font-size: 20px;
  color: #333;
  margin-bottom: 20px;
  text-align: center;
}

.form-group {
  margin-bottom: 15px;
}

.form-group label {
  display: block;
  font-size: 14px;
  color: #555;
  margin-bottom: 6px;
}

.form-group input {
  width: 100%;
  padding: 10px 12px;
  border: 1px solid #ddd;
  border-radius: 6px;
  font-size: 14px;
  box-sizing: border-box;
  transition: border-color 0.3s;
}

.form-group input:focus {
  outline: none;
  border-color: #667eea;
  box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
}

.error-message {
  background-color: #ffebee;
  color: #c62828;
  padding: 10px 12px;
  border-radius: 6px;
  margin-bottom: 15px;
  font-size: 14px;
}

.submit-btn {
  width: 100%;
  padding: 12px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 6px;
  font-size: 16px;
  font-weight: 600;
  cursor: pointer;
  transition:
    transform 0.2s,
    box-shadow 0.2s;
}

.submit-btn:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 5px 15px rgba(102, 126, 234, 0.4);
}

.submit-btn:disabled {
  opacity: 0.7;
  cursor: not-allowed;
}

.toggle-auth {
  text-align: center;
  font-size: 14px;
  color: #666;
  margin-top: 15px;
}

.toggle-auth a {
  color: #667eea;
  text-decoration: none;
  font-weight: 600;
}

.toggle-auth a:hover {
  text-decoration: underline;
}

.divider {
  text-align: center;
  color: #ccc;
  margin: 20px 0;
  font-size: 14px;
}

.guest-btn {
  width: 100%;
  padding: 12px;
  background: #f5f5f5;
  color: #333;
  border: 1px solid #ddd;
  border-radius: 6px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}

.guest-btn:hover {
  background: #e8e8e8;
  border-color: #999;
}

.guest-hint {
  text-align: center;
  font-size: 12px;
  color: #999;
  margin-top: 8px;
}

.admin-btn {
  width: 100%;
  padding: 12px;
  background: #1a1a2e;
  color: #fff;
  border: none;
  border-radius: 6px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}
.admin-btn:hover {
  background: #2d2d5e;
}

/* 管理员登录模态框 */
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
.modal-card h3 {
  font-size: 20px;
  font-weight: 700;
  color: #1a1a2e;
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
</style>
