import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000
})

api.interceptors.request.use(
  config => {
    const token = localStorage.getItem('token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  error => {
    return Promise.reject(error)
  }
)

api.interceptors.response.use(
  response => {
    return response.data
  },
  error => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

export const authAPI = {
  login: (data) => api.post('/auth/login', data),
  logout: () => api.post('/auth/logout'),
  check: () => api.get('/auth/check')
}

export const studentAPI = {
  list: (params) => api.get('/students', { params }),
  get: (id) => api.get(`/students/${id}`),
  create: (data) => api.post('/students', data),
  update: (id, data) => api.put(`/students/${id}`, data),
  delete: (id) => api.delete(`/students/${id}`),
  registerFace: (data) => api.post('/students/register-face', data),
  batchImport: (data) => api.post('/students/batch-import', data),
  getClasses: () => api.get('/students/classes'),
  publicRegister: (data) => api.post('/students/register', data, { headers: {} })
}

export const examAPI = {
  list: (params) => api.get('/exams', { params }),
  get: (id) => api.get(`/exams/${id}`),
  update: (id, data) => api.put(`/exams/${id}`, data),
  delete: (id) => api.delete(`/exams/${id}`),
  statistics: () => api.get('/exams/statistics'),
  export: (params) => api.get('/exams/export', { params })
}

export const evaluateAPI = {
  evaluate: (data) => api.post('/evaluate', data),
  preview: (data) => api.post('/evaluate/preview', data),
  stream: (data) => api.post('/evaluate/stream', data, { responseType: 'stream' }),
  check: () => api.get('/evaluate/check'),
  manual: (data) => api.post('/evaluate/manual', data),
  batchManual: (data) => api.post('/evaluate/batch-manual', data)
}

export const aiAPI = {
  initModels: () => api.post('/ai/init-models'),
  verifyFace: (data) => api.post('/ai/verify-face', data),
  startExam: (data) => api.post('/ai/start-exam', data),
  processFrame: (data) => api.post('/ai/process-frame', data),
  endExam: () => api.post('/ai/end-exam'),
  status: () => api.get('/ai/status')
}

export const videoAPI = {
  upload: (formData) => api.post('/video/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  }),
  status: (taskId) => api.get(`/video/status/${taskId}`),
  list: () => api.get('/video/records')
}

export default api
