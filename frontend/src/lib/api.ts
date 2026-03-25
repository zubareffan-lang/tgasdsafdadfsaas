import axios from "axios";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export const api = axios.create({ 
  baseURL: `${API_URL}/api/v1`,
  headers: { 'Content-Type': 'application/json' },
  timeout: 10000, 
});

// Интерцептор для токена
api.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("token") || localStorage.getItem("auth-token");
    if (token) config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
}, (error) => Promise.reject(error));

// МОДУЛЬ АВТОРИЗАЦИИ
export const authApi = {
  login: async (email: string, password: string) => {
    const params = new URLSearchParams();
    params.append('username', email); 
    params.append('password', password);
    return api.post("/auth/token", params, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
    });
  },
  register: (userData: any) => api.post("/auth/register", userData),
  getMe: () => api.get("/auth/me"),
  // --- ДОБАВЛЕНО: Метод для обновления профиля (API ключ и модель) ---
  updateProfile: (data: any) => api.patch("/auth/me", data),
};

// МОДУЛЬ АККАУНТОВ
export const accountsApi = {
  list: () => api.get("/accounts"),
  listProxies: async () => {
    try {
      return await api.get("/accounts/proxies");
    } catch (e) {
      console.warn("API прокси недоступно");
      return { data: [] }; 
    }
  },
  importSession: (data: any) => api.post("/accounts/import-session", data),
  addProxy: (data: any) => api.post("/accounts/proxies", data),
  healthCheck: (id?: string) => api.post(id ? `/accounts/${id}/check` : "/accounts/health-check"),
  delete: (id: string | number) => api.delete(`/accounts/${id}`),
};

// МОДУЛЬ КАНАЛОВ (Добавлен метод search для исправления ошибки)
export const channelsApi = {
  list: () => api.get("/channels"),
  analyze: (data: any) => api.post("/channels/analyze", data),
  // Тот самый метод, которого не хватало на странице каналов
  search: async (params: { account_id: string; query: string; limit?: number }) => {
    return api.get("/channels/search", { params });
  },
};

// МОДУЛЬ АВТОМАТИЗАЦИИ (Добавлены методы для постов и управления задачами)
export const automationApi = {
  // Логи и задачи
  getLogs: (limit: number = 10) => api.get("/automation/logs", { params: { limit } }),
  listTasks: () => api.get("/automation/tasks"),
  createTask: (data: any) => api.post("/automation/tasks", data),
  updateTaskStatus: (id: string, status: string) => api.patch(`/automation/tasks/${id}/status`, { status }),
  deleteTask: (id: string) => api.delete(`/automation/tasks/${id}`),
  
  // Отложенные посты (Исправляет ошибку schedulePost is not a function)
  listScheduledPosts: (status?: string) => api.get("/automation/scheduled-posts", { params: { status } }),
  schedulePost: (data: any) => api.post("/automation/scheduled-posts", data),
  cancelScheduledPost: (id: string) => api.delete(`/automation/scheduled-posts/${id}`),
};