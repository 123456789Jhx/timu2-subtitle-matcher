import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

// 字幕
export const parseSubtitles = (data) => api.post('/subtitles/parse', data).then(r => r.data)
export const fetchTasks = () => api.get('/subtitles/tasks').then(r => r.data)
export const fetchTask = (id) => api.get(`/subtitles/tasks/${id}`).then(r => r.data)
export const updateSegment = (id, data) => api.put(`/subtitles/segments/${id}`, data).then(r => r.data)
export const runMatching = (taskId) => api.post(`/subtitles/tasks/${taskId}/match`).then(r => r.data)
export const getMatches = (taskId) => api.get(`/subtitles/tasks/${taskId}/matches`).then(r => r.data)
export const selectMatch = (matchId) => api.post(`/matches/${matchId}/select`).then(r => r.data)

// 素材
export const uploadMaterial = (formData) => api.post('/materials', formData).then(r => r.data)
export const fetchMaterials = (search = '') => api.get('/materials', { params: { search } }).then(r => r.data)
export const updateMaterial = (id, data) => api.put(`/materials/${id}`, data).then(r => r.data)
export const deleteMaterial = (id) => api.delete(`/materials/${id}`).then(r => r.data)

export default api
