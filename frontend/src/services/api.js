import axios from 'axios';

const API = axios.create({ baseURL: 'http://localhost:5000/api' });

// Attach JWT token to every request
API.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// Handle token expiration — redirect to login on 401 (but NOT on login/register routes)
API.interceptors.response.use(
  (response) => response,
  (error) => {
    const url = error.config?.url || '';
    const isAuthRoute = url.includes('/auth/login') || url.includes('/auth/register') || url.includes('/auth/reset-password');
    if (error.response?.status === 401 && !isAuthRoute) {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// Auth
export const register = (data) => API.post('/auth/register', data);
export const login = (data) => API.post('/auth/login', data);
export const getMe = () => API.get('/auth/me');
export const updateProfile = (data) => API.put('/auth/update-profile', data);
export const forgotPassword = (email) => API.post('/auth/forgot-password', { email });
export const resetPassword = (data) => API.post('/auth/reset-password', data);

// Chat
export const sendQuery = (data) => API.post('/chat/query', data);
export const rateResponse = (data) => API.post('/chat/rate', data);
export const escalate = (data) => API.post('/chat/escalate', data);
export const getChatHistory = (sessionId) => API.get(`/chat/history/${sessionId}`);
export const getSavedSessions = () => API.get('/chat/saved');
export const saveSession = (sessionId, title) => API.post(`/chat/save/${sessionId}`, { title });
export const unsaveSession = (sessionId) => API.delete(`/chat/save/${sessionId}`);
export const renameSession = (sessionId, title) => API.put(`/chat/save/${sessionId}`, { title });

// Admin
export const getMetrics = () => API.get('/admin/metrics');
export const listUsers = () => API.get('/admin/users');
export const updateUser = (id, data) => API.put(`/admin/users/${id}`, data);
export const deleteUser = (id) => API.delete(`/admin/users/${id}`);
export const listConversations = (page = 1) => API.get(`/admin/conversations?page=${page}`);
export const getAuditLogs = (page = 1) => API.get(`/admin/audit-logs?page=${page}`);
export const setGuestLimit = (limit) => API.put('/admin/config/guest-limit', { limit });
