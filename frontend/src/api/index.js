import axios from 'axios'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/store'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

api.interceptors.request.use(
  (config) => {
    const authStore = useAuthStore()
    if (authStore.token) {
      config.headers.Authorization = `Token ${authStore.token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

api.interceptors.response.use(
  (response) => {
    return response
  },
  (error) => {
    const authStore = useAuthStore()
    
    if (error.response) {
      switch (error.response.status) {
        case 401:
          authStore.logout()
          ElMessage.error('登录已过期，请重新登录')
          window.location.href = '/login'
          break
        case 403:
          ElMessage.error('无权限访问')
          break
        case 404:
          ElMessage.error('资源不存在')
          break
        case 500:
          ElMessage.error('服务器错误')
          break
        default:
          ElMessage.error(error.response.data?.detail || '请求失败')
      }
    } else {
      ElMessage.error('网络错误，请检查网络连接')
    }
    
    return Promise.reject(error)
  }
)

export const userApi = {
  login: (data) => api.post('/auth/', data),
  getCurrentUser: () => api.get('/users/users/me/'),
  updateCurrentUser: (data) => api.patch('/users/users/me/', data),
  getStudentProfile: () => api.get('/users/student-profiles/my-profile/'),
  getTeacherProfile: () => api.get('/users/teacher-profiles/my-profile/'),
  getEnterpriseProfile: () => api.get('/users/enterprise-profiles/my-profile/')
}

export const internshipApi = {
  getPositions: (params) => api.get('/internships/positions/', { params }),
  getPosition: (id) => api.get(`/internships/positions/${id}/`),
  getMyPositions: () => api.get('/internships/positions/my-positions/'),
  getMatchPositions: () => api.get('/internships/positions/match-positions/'),
  approvePosition: (id) => api.post(`/internships/positions/${id}/approve/`),
  
  getApplications: (params) => api.get('/internships/applications/', { params }),
  getApplication: (id) => api.get(`/internships/applications/${id}/`),
  createApplication: (data) => api.post('/internships/applications/', data),
  updateApplicationStatus: (id, data) => api.post(`/internships/applications/${id}/update-status/`, data),
  
  getAgreements: (params) => api.get('/internships/agreements/', { params }),
  getAgreement: (id) => api.get(`/internships/agreements/${id}/`),
  signAgreement: (id, data) => api.post(`/internships/agreements/${id}/sign/`, data),
  
  getProgress: (params) => api.get('/internships/progress/', { params }),
  getProgressById: (id) => api.get(`/internships/progress/${id}/`),
  startInternship: (id) => api.post(`/internships/progress/${id}/start/`),
  completeInternship: (id) => api.post(`/internships/progress/${id}/complete/`),
  
  getReports: (params) => api.get('/internships/reports/', { params }),
  getReport: (id) => api.get(`/internships/reports/${id}/`),
  createReport: (data) => api.post('/internships/reports/', data),
  submitReport: (id) => api.post(`/internships/reports/${id}/submit/`),
  reviewReport: (id, data) => api.post(`/internships/reports/${id}/review/`, data),
  
  getAttendance: (params) => api.get('/internships/attendance/', { params }),
  checkIn: () => api.post('/internships/attendance/check-in/'),
  checkOut: () => api.post('/internships/attendance/check-out/')
}

export const budgetApi = {
  getStandards: (params) => api.get('/budget/standards/', { params }),
  getStandard: (id) => api.get(`/budget/standards/${id}/`),
  
  getAllocations: (params) => api.get('/budget/allocations/', { params }),
  getAllocation: (id) => api.get(`/budget/allocations/${id}/`),
  approveAllocation: (id) => api.post(`/budget/allocations/${id}/approve/`),
  
  getFrozen: (params) => api.get('/budget/frozen/', { params }),
  getFrozenById: (id) => api.get(`/budget/frozen/${id}/`),
  releaseFrozen: (id, data) => api.post(`/budget/frozen/${id}/release/`, data),
  
  getReimbursements: (params) => api.get('/budget/reimbursements/', { params }),
  getReimbursement: (id) => api.get(`/budget/reimbursements/${id}/`),
  createReimbursement: (data) => api.post('/budget/reimbursements/', data),
  submitReimbursement: (id) => api.post(`/budget/reimbursements/${id}/submit/`),
  reviewReimbursement: (id, data) => api.post(`/budget/reimbursements/${id}/review/`, data),
  payReimbursement: (id, data) => api.post(`/budget/reimbursements/${id}/pay/`, data),
  
  getPayments: (params) => api.get('/budget/payments/', { params }),
  getPayment: (id) => api.get(`/budget/payments/${id}/`),
  
  getTransactions: (params) => api.get('/budget/transactions/', { params })
}

export const employmentApi = {
  getRecords: (params) => api.get('/employment/records/', { params }),
  getRecord: (id) => api.get(`/employment/records/${id}/`),
  createRecord: (data) => api.post('/employment/records/', data),
  updateRecord: (id, data) => api.patch(`/employment/records/${id}/`, data),
  submitRecord: (id) => api.post(`/employment/records/${id}/submit/`),
  checkDuplicate: (id, data) => api.post(`/employment/records/${id}/check-duplicate/`, data),
  reviewRecord: (id, data) => api.post(`/employment/records/${id}/review/`, data),
  verifyRecord: (id, data) => api.post(`/employment/records/${id}/verify/`, data),
  getMyRecords: () => api.get('/employment/records/my-records/'),
  getPendingReview: () => api.get('/employment/records/pending-review/'),
  
  getArchives: (params) => api.get('/employment/archives/', { params }),
  getArchive: (id) => api.get(`/employment/archives/${id}/`),
  
  getStatistics: (params) => api.get('/employment/statistics/', { params }),
  getStatisticsById: (id) => api.get(`/employment/statistics/${id}/`),
  generateStatistics: (data) => api.post('/employment/statistics/generate/', data),
  
  getDuplicateLogs: (params) => api.get('/employment/duplicate-logs/', { params }),
  getVerifications: (params) => api.get('/employment/verifications/', { params })
}

export const bookingApi = {
  getRooms: (params) => api.get('/booking/rooms/', { params }),
  getRoom: (id) => api.get(`/booking/rooms/${id}/`),
  getAvailableRooms: (params) => api.get('/booking/rooms/available/', { params }),
  getRoomAvailability: (id, params) => api.get(`/booking/rooms/${id}/availability/`, { params }),
  
  getTimeSlots: (params) => api.get('/booking/time-slots/', { params }),
  
  getBookings: (params) => api.get('/booking/bookings/', { params }),
  getBooking: (id) => api.get(`/booking/bookings/${id}/`),
  createBooking: (data) => api.post('/booking/bookings/', data),
  cancelBooking: (id, data) => api.post(`/booking/bookings/${id}/cancel/`, data),
  approveBooking: (id) => api.post(`/booking/bookings/${id}/approve/`),
  checkInBooking: (id, data) => api.post(`/booking/bookings/${id}/check-in/`, data),
  checkOutBooking: (id, data) => api.post(`/booking/bookings/${id}/check-out/`, data),
  getMyBookings: (params) => api.get('/booking/bookings/my-bookings/', { params }),
  getUpcomingBookings: () => api.get('/booking/bookings/upcoming/'),
  
  getCheckInRecords: (params) => api.get('/booking/check-in-records/', { params }),
  
  getMaintenances: (params) => api.get('/booking/maintenances/', { params }),
  getBlacklists: (params) => api.get('/booking/blacklists/', { params })
}

export const notificationApi = {
  getNotifications: (params) => api.get('/notifications/notifications/', { params }),
  getNotification: (id) => api.get(`/notifications/notifications/${id}/`),
  createNotification: (data) => api.post('/notifications/notifications/', data),
  sendNotification: (id) => api.post(`/notifications/notifications/${id}/send/`),
  getMyNotifications: (params) => api.get('/notifications/notifications/my-notifications/', { params }),
  getUnreadCount: () => api.get('/notifications/notifications/unread-count/'),
  
  getUserNotifications: (params) => api.get('/notifications/user-notifications/', { params }),
  getUserNotification: (id) => api.get(`/notifications/user-notifications/${id}/`),
  markRead: (id) => api.post(`/notifications/user-notifications/${id}/mark-read/`),
  markUnread: (id) => api.post(`/notifications/user-notifications/${id}/mark-unread/`),
  toggleStar: (id) => api.post(`/notifications/user-notifications/${id}/toggle-star/`),
  deleteNotification: (id) => api.post(`/notifications/user-notifications/${id}/delete/`),
  markAllRead: () => api.post('/notifications/user-notifications/mark-all-read/'),
  
  getTodos: (params) => api.get('/notifications/todos/', { params }),
  getTodo: (id) => api.get(`/notifications/todos/${id}/`),
  createTodo: (data) => api.post('/notifications/todos/', data),
  updateTodo: (id, data) => api.patch(`/notifications/todos/${id}/`, data),
  deleteTodo: (id) => api.delete(`/notifications/todos/${id}/`),
  getMyTodos: (params) => api.get('/notifications/todos/my-todos/', { params }),
  getOverdueTodos: () => api.get('/notifications/todos/overdue/'),
  getUpcomingTodos: (params) => api.get('/notifications/todos/upcoming/', { params }),
  completeTodo: (id, data) => api.post(`/notifications/todos/${id}/complete/`, data),
  cancelTodo: (id) => api.post(`/notifications/todos/${id}/cancel/`),
  
  getTemplates: (params) => api.get('/notifications/templates/', { params }),
  getLogs: (params) => api.get('/notifications/logs/', { params })
}

export default api
