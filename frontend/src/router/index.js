import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/store'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/login/index.vue'),
    meta: { title: '登录', requiresAuth: false }
  },
  {
    path: '/',
    component: () => import('@/views/layout/index.vue'),
    redirect: '/dashboard',
    children: [
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('@/views/dashboard/index.vue'),
        meta: { title: '首页' }
      },
      {
        path: 'internships',
        name: 'Internships',
        redirect: '/internships/positions',
        meta: { title: '实习管理' },
        children: [
          {
            path: 'positions',
            name: 'InternshipPositions',
            component: () => import('@/views/internships/positions.vue'),
            meta: { title: '实习岗位' }
          },
          {
            path: 'applications',
            name: 'InternshipApplications',
            component: () => import('@/views/internships/applications.vue'),
            meta: { title: '实习申请' }
          },
          {
            path: 'progress',
            name: 'InternshipProgress',
            component: () => import('@/views/internships/progress.vue'),
            meta: { title: '实习进度' }
          },
          {
            path: 'reports',
            name: 'InternshipReports',
            component: () => import('@/views/internships/reports.vue'),
            meta: { title: '实习报告' }
          }
        ]
      },
      {
        path: 'budget',
        name: 'Budget',
        redirect: '/budget/reimbursements',
        meta: { title: '补贴管理' },
        children: [
          {
            path: 'reimbursements',
            name: 'Reimbursements',
            component: () => import('@/views/budget/reimbursements.vue'),
            meta: { title: '报销申请' }
          },
          {
            path: 'records',
            name: 'PaymentRecords',
            component: () => import('@/views/budget/records.vue'),
            meta: { title: '发放记录' }
          }
        ]
      },
      {
        path: 'employment',
        name: 'Employment',
        redirect: '/employment/records',
        meta: { title: '就业管理' },
        children: [
          {
            path: 'records',
            name: 'EmploymentRecords',
            component: () => import('@/views/employment/records.vue'),
            meta: { title: '就业成果' }
          },
          {
            path: 'review',
            name: 'EmploymentReview',
            component: () => import('@/views/employment/review.vue'),
            meta: { title: '审核管理' }
          },
          {
            path: 'statistics',
            name: 'EmploymentStatistics',
            component: () => import('@/views/employment/statistics.vue'),
            meta: { title: '就业统计' }
          }
        ]
      },
      {
        path: 'booking',
        name: 'Booking',
        redirect: '/booking/rooms',
        meta: { title: '预约管理' },
        children: [
          {
            path: 'rooms',
            name: 'BookingRooms',
            component: () => import('@/views/booking/rooms.vue'),
            meta: { title: '房间列表' }
          },
          {
            path: 'my-bookings',
            name: 'MyBookings',
            component: () => import('@/views/booking/my-bookings.vue'),
            meta: { title: '我的预约' }
          },
          {
            path: 'check-in',
            name: 'CheckIn',
            component: () => import('@/views/booking/check-in.vue'),
            meta: { title: '签到管理' }
          }
        ]
      },
      {
        path: 'notifications',
        name: 'Notifications',
        redirect: '/notifications/list',
        meta: { title: '消息中心' },
        children: [
          {
            path: 'list',
            name: 'NotificationList',
            component: () => import('@/views/notifications/list.vue'),
            meta: { title: '消息列表' }
          },
          {
            path: 'todos',
            name: 'TodoList',
            component: () => import('@/views/notifications/todos.vue'),
            meta: { title: '待办事项' }
          }
        ]
      },
      {
        path: 'user',
        name: 'User',
        redirect: '/user/profile',
        meta: { title: '个人中心' },
        children: [
          {
            path: 'profile',
            name: 'UserProfile',
            component: () => import('@/views/user/profile.vue'),
            meta: { title: '个人信息' }
          },
          {
            path: 'password',
            name: 'ChangePassword',
            component: () => import('@/views/user/password.vue'),
            meta: { title: '修改密码' }
          }
        ]
      }
    ]
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'NotFound',
    component: () => import('@/views/error/404.vue'),
    meta: { title: '页面不存在' }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to, from, next) => {
  document.title = `${to.meta.title || ''} - 实习就业管理系统`
  
  const authStore = useAuthStore()
  const requiresAuth = to.meta.requiresAuth !== false
  
  if (requiresAuth && !authStore.isAuthenticated) {
    next('/login')
  } else {
    next()
  }
})

export default router
