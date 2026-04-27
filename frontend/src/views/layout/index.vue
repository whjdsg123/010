<template>
  <div class="layout-container">
    <aside class="sidebar">
      <div class="sidebar-logo">
        实习就业管理系统
      </div>
      <el-menu
        :default-active="activeMenu"
        background-color="#304156"
        text-color="#bfcbd9"
        active-text-color="#409eff"
        router
        class="sidebar-menu"
      >
        <el-menu-item index="/dashboard">
          <el-icon><HomeFilled /></el-icon>
          <span>首页</span>
        </el-menu-item>

        <el-sub-menu index="internships">
          <template #title>
            <el-icon><OfficeBuilding /></el-icon>
            <span>实习管理</span>
          </template>
          <el-menu-item index="/internships/positions">实习岗位</el-menu-item>
          <el-menu-item index="/internships/applications">实习申请</el-menu-item>
          <el-menu-item index="/internships/progress">实习进度</el-menu-item>
          <el-menu-item index="/internships/reports">实习报告</el-menu-item>
        </el-sub-menu>

        <el-sub-menu index="budget">
          <template #title>
            <el-icon><Wallet /></el-icon>
            <span>补贴管理</span>
          </template>
          <el-menu-item index="/budget/reimbursements">报销申请</el-menu-item>
          <el-menu-item index="/budget/records">发放记录</el-menu-item>
        </el-sub-menu>

        <el-sub-menu index="employment">
          <template #title>
            <el-icon><Medal /></el-icon>
            <span>就业管理</span>
          </template>
          <el-menu-item index="/employment/records">就业成果</el-menu-item>
          <el-menu-item v-if="isAdminOrCareerCenter" index="/employment/review">审核管理</el-menu-item>
          <el-menu-item v-if="isAdminOrCareerCenter" index="/employment/statistics">就业统计</el-menu-item>
        </el-sub-menu>

        <el-sub-menu index="booking">
          <template #title>
            <el-icon><Calendar /></el-icon>
            <span>预约管理</span>
          </template>
          <el-menu-item index="/booking/rooms">房间列表</el-menu-item>
          <el-menu-item index="/booking/my-bookings">我的预约</el-menu-item>
          <el-menu-item v-if="isAdminOrCareerCenter" index="/booking/check-in">签到管理</el-menu-item>
        </el-sub-menu>

        <el-sub-menu index="notifications">
          <template #title>
            <el-icon><Bell /></el-icon>
            <span>消息中心</span>
          </template>
          <el-menu-item index="/notifications/list">消息列表</el-menu-item>
          <el-menu-item index="/notifications/todos">待办事项</el-menu-item>
        </el-sub-menu>

        <el-sub-menu index="user">
          <template #title>
            <el-icon><User /></el-icon>
            <span>个人中心</span>
          </template>
          <el-menu-item index="/user/profile">个人信息</el-menu-item>
          <el-menu-item index="/user/password">修改密码</el-menu-item>
        </el-sub-menu>
      </el-menu>
    </aside>

    <div class="main-container">
      <header class="header-container">
        <div class="header-left">
          <el-breadcrumb separator="/">
            <el-breadcrumb-item v-for="item in breadcrumbs" :key="item.path">
              {{ item.title }}
            </el-breadcrumb-item>
          </el-breadcrumb>
        </div>

        <div class="header-right">
          <div class="notification-icon" @click="goToNotifications">
            <el-icon size="20"><Bell /></el-icon>
            <span v-if="unreadCount > 0" class="unread-badge">{{ unreadCount > 99 ? '99+' : unreadCount }}</span>
          </div>

          <el-dropdown @command="handleCommand">
            <span class="el-dropdown-link">
              <el-icon><User /></el-icon>
              {{ userName }}
              <el-icon><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="profile">个人信息</el-dropdown-item>
                <el-dropdown-item command="password">修改密码</el-dropdown-item>
                <el-dropdown-item divided command="logout">退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </header>

      <main class="content-container">
        <router-view />
      </main>
    </div>
  </div>
</template>

<script setup>
import { computed, watch, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore, useNotificationStore } from '@/store'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const notificationStore = useNotificationStore()

const activeMenu = computed(() => route.path)

const userName = computed(() => {
  return authStore.user?.first_name || authStore.user?.username || '用户'
})

const unreadCount = computed(() => notificationStore.unreadCount)

const isAdminOrCareerCenter = computed(() => {
  const role = authStore.userRole
  return role === 'ADMIN' || role === 'CAREER_CENTER'
})

const breadcrumbs = computed(() => {
  const matched = route.matched.filter((item) => item.meta && item.meta.title)
  return matched.map((item) => ({
    path: item.path,
    title: item.meta.title
  }))
})

const handleCommand = (command) => {
  switch (command) {
    case 'profile':
      router.push('/user/profile')
      break
    case 'password':
      router.push('/user/password')
      break
    case 'logout':
      authStore.logout()
      notificationStore.reset()
      router.push('/login')
      break
  }
}

const goToNotifications = () => {
  router.push('/notifications/list')
}

onMounted(() => {
  notificationStore.fetchUnreadCount()
})

watch(
  () => route.path,
  () => {
    notificationStore.fetchUnreadCount()
  }
)
</script>
