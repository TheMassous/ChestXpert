/**
 * API Client
 * Axios instance configured for ChestXpert API
 */
import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

// Create axios instance
const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor - Add auth token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor - Handle errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Unauthorized - clear token and redirect to login
      localStorage.removeItem('token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// ============ AUTH API ============

export const authAPI = {
  login: async (email, password) => {
    const formData = new FormData();
    formData.append('username', email);
    formData.append('password', password);
    
    const response = await api.post('/auth/login', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return response.data;
  },
  
  loginJSON: async (email, password) => {
    const response = await api.post('/auth/login/json', { email, password });
    return response.data;
  },
  
  register: async (name, email, password, role = 'radiologist') => {
    const response = await api.post('/auth/register', {
      name,
      email,
      password,
      role,
    });
    return response.data;
  },
  
  getCurrentUser: async () => {
    const response = await api.get('/auth/me');
    return response.data;
  },
};

// ============ PATIENT API ============

export const patientAPI = {
  getAll: async (skip = 0, limit = 100) => {
    const response = await api.get(`/patients/?skip=${skip}&limit=${limit}`);
    return response.data;
  },
  
  getById: async (patientId) => {
    const response = await api.get(`/patients/${patientId}`);
    return response.data;
  },
  
  create: async (patientData) => {
    const response = await api.post('/patients/', patientData);
    return response.data;
  },
  
  update: async (patientId, patientData) => {
    const response = await api.put(`/patients/${patientId}`, patientData);
    return response.data;
  },
  
  delete: async (patientId) => {
    await api.delete(`/patients/${patientId}`);
  },
};

// ============ ANALYSIS API ============

export const analysisAPI = {
  uploadImage: async (file, patientId) => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('patient_id', patientId);
    
    const response = await api.post('/analysis/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return response.data;
  },
  
  runAnalysis: async (imageId) => {
    const response = await api.post(`/analysis/run?image_id=${imageId}`);
    return response.data;
  },
  
  getTriageList: async () => {
    const response = await api.get('/analysis/triage');
    return response.data;
  },
  
  getAnalysisDetails: async (analysisId) => {
    const response = await api.get(`/analysis/${analysisId}`);
    return response.data;
  },
  
  validateAnalysis: async (analysisId, validated, notes = null) => {
    const response = await api.put(`/analysis/${analysisId}/validate`, {
      validated,
      validation_notes: notes,
    });
    return response.data;
  },
  
  deleteAnalysis: async (analysisId) => {
    await api.delete(`/analysis/${analysisId}`);
  },
  
  generateReport: async (analysisId) => {
    const response = await api.post(`/analysis/${analysisId}/generate-report`);
    return response.data;
  },
};

// ============ HEALTH CHECK ============

export const healthCheck = async () => {
  const response = await api.get('/health');
  return response.data;
};

export default api;
