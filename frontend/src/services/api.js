import axios from "axios";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:5000/api";

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    "Content-Type": "application/json",
  },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("spai_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      const path = window.location.pathname;
      if (path !== "/login") {
        localStorage.removeItem("spai_token");
        localStorage.removeItem("spai_user");
        window.dispatchEvent(new Event("spai-auth-expired"));
      }
    }
    return Promise.reject(error);
  }
);

export const authApi = {
  login: (payload) => api.post("/auth/login", payload),
  register: (payload) => api.post("/auth/register", payload),
  logout: () => api.post("/auth/logout"),
  getMe: () => api.get("/auth/me"),
};

export const usersApi = {
  list: () => api.get("/users"),
  create: (payload) => api.post("/users", payload),
  update: (id, payload) => api.patch(`/users/${id}`, payload),
};

export const dashboardApi = {
  getSummary: () => api.get("/dashboard/summary"),
};

export const inventoryApi = {
  listParts: (params) => api.get("/inventory/parts", { params }),
  createPart: (payload) => api.post("/inventory/parts", payload),
  updatePart: (id, payload) => api.put(`/inventory/parts/${id}`, payload),
  deletePart: (id) => api.delete(`/inventory/parts/${id}`),
  adjustStock: (id, payload) => api.post(`/inventory/parts/${id}/stock`, payload),
  listTransactions: (params) => api.get("/inventory/transactions", { params }),
};

export const machinesApi = {
  list: (params) => api.get("/machines", { params }),
  create: (payload) => api.post("/machines", payload),
  update: (id, payload) => api.put(`/machines/${id}`, payload),
  logHours: (id, payload) => api.post(`/machines/${id}/hours`, payload),
};

export const maintenanceApi = {
  listRecords: (params) => api.get("/maintenance/records", { params }),
  createRecord: (payload) => api.post("/maintenance/records", payload),
  updateRecord: (id, payload) => api.put(`/maintenance/records/${id}`, payload),
  getPriorities: () => api.get("/maintenance/priorities"),
  recalculatePriorities: () => api.post("/maintenance/priorities/recalculate"),
};

export const aiApi = {
  listPredictions: (params) => api.get("/ai/predictions", { params }),
  runBatchPrediction: () => api.post("/ai/predict-demand", {}),
  getPartForecastDetail: (partId) => api.get(`/ai/predict-demand/${partId}`),
};

export const purchaseRequestsApi = {
  list: (params) => api.get("/purchase-requests", { params }),
  create: (payload) => api.post("/purchase-requests", payload),
  approve: (id, payload = {}) => api.patch(`/purchase-requests/${id}/approve`, payload),
  reject: (id, payload = {}) => api.patch(`/purchase-requests/${id}/reject`, payload),
  process: (id, payload) => api.patch(`/purchase-requests/${id}/process`, payload),
};

export default api;
