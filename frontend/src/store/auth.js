import { defineStore } from "pinia";
import { ref, computed } from "vue";
import * as api from "../api";

export const useAuth = defineStore("auth", () => {
  // 从 localStorage 恢复
  const token = ref(localStorage.getItem("token") || null);
  const user = ref(
    localStorage.getItem("user")
      ? JSON.parse(localStorage.getItem("user"))
      : null,
  );
  const loading = ref(false);
  const error = ref(null);

  const isAuthenticated = computed(() => !!token.value && !!user.value);
  const isGuest = computed(() => !isAuthenticated.value);
  const isAdmin = computed(() => {
    if (!user.value) return false;
    return (
      user.value.is_staff === true ||
      user.value.is_admin === true ||
      user.value.role === "admin"
    );
  });

  async function register(username, email, password, password2) {
    loading.value = true;
    error.value = null;
    try {
      const res = await api.register({ username, email, password, password2 });
      const data = res.data;
      token.value = data.token;
      user.value = data.user;
      localStorage.setItem("token", data.token);
      localStorage.setItem("user", JSON.stringify(data.user));
      return data;
    } catch (err) {
      const msg = err.response?.data?.error || err.message || "注册失败";
      error.value = msg;
      throw new Error(msg);
    } finally {
      loading.value = false;
    }
  }

  async function login(username, password) {
    loading.value = true;
    error.value = null;
    try {
      const res = await api.login({ username, password });
      const data = res.data;
      token.value = data.token;
      user.value = data.user;
      localStorage.setItem("token", data.token);
      localStorage.setItem("user", JSON.stringify(data.user));
      return data;
    } catch (err) {
      const msg = err.response?.data?.error || err.message || "登录失败";
      error.value = msg;
      throw new Error(msg);
    } finally {
      loading.value = false;
    }
  }

  async function logout() {
    try {
      if (token.value) {
        await api.logout();
      }
    } catch (err) {
      console.error("Logout error:", err);
    } finally {
      token.value = null;
      user.value = null;
      localStorage.removeItem("token");
      localStorage.removeItem("user");
    }
  }

  return {
    token,
    user,
    loading,
    error,
    isAuthenticated,
    isGuest,
    isAdmin,
    register,
    login,
    logout,
  };
});
