<template>
  <div class="dashboard-container">
    <div class="stat-cards">
      <div class="stat-card">
        <div class="stat-header">
          <div>
            <div class="stat-title">待处理申请</div>
            <div class="stat-value">{{ stats.pendingApplications }}</div>
          </div>
          <el-icon class="stat-icon"><Document /></el-icon>
        </div>
        <div class="stat-footer">
          <span>较上周 <span class="trend-up">+12%</span></span>
        </div>
      </div>

      <div class="stat-card">
        <div class="stat-header">
          <div>
            <div class="stat-title">进行中实习</div>
            <div class="stat-value">{{ stats.activeInternships }}</div>
          </div>
          <el-icon class="stat-icon" style="color: #67c23a"><OfficeBuilding /></el-icon>
        </div>
        <div class="stat-footer">
          <span>本月新增 <span class="trend-up">+8</span> 人</span>
        </div>
      </div>

      <div class="stat-card">
        <div class="stat-header">
          <div>
            <div class="stat-title">待审核报销</div>
            <div class="stat-value">{{ stats.pendingReimbursements }}</div>
          </div>
          <el-icon class="stat-icon" style="color: #e6a23c"><Wallet /></el-icon>
        </div>
        <div class="stat-footer">
          <span>涉及金额 <span>¥{{ stats.pendingAmount }}</span></span>
        </div>
      </div>

      <div class="stat-card">
        <div class="stat-header">
          <div>
            <div class="stat-title">本月就业率</div>
            <div class="stat-value">{{ stats.employmentRate }}%</div>
          </div>
          <el-icon class="stat-icon" style="color: #909399"><Medal /></el-icon>
        </div>
        <div class="stat-footer">
          <span>较上月 <span class="trend-up">+3.5%</span></span>
        </div>
      </div>
    </div>

    <div class="charts-section">
      <div class="chart-card">
        <div class="chart-title">实习申请趋势</div>
        <div ref="applicationChart" class="chart-content"></div>
      </div>

      <div class="chart-card">
        <div class="chart-title">就业类型分布</div>
        <div ref="employmentChart" class="chart-content"></div>
      </div>
    </div>

    <div class="recent-section">
      <div class="recent-card">
        <div class="card-header">
          <span class="card-title">待办事项</span>
          <el-button type="primary" link @click="goToTodos">查看全部</el-button>
        </div>
        <div v-if="recentTodos.length > 0">
          <div v-for="todo in recentTodos" :key="todo.id" class="mb-15 flex-between">
            <div class="flex-1">
              <div>{{ todo.title }}</div>
              <div style="font-size: 12px; color: #909399; margin-top: 4px;">
                截止时间：{{ todo.due_date }}
              </div>
            </div>
            <el-tag :type="getTodoTagType(todo.priority)">{{ todo.priority_display }}</el-tag>
          </div>
        </div>
        <div v-else class="empty-text">暂无待办事项</div>
      </div>

      <div class="recent-card">
        <div class="card-header">
          <span class="card-title">最新消息</span>
          <el-button type="primary" link @click="goToNotifications">查看全部</el-button>
        </div>
        <div v-if="recentNotifications.length > 0">
          <div v-for="notification in recentNotifications" :key="notification.id" class="mb-15">
            <div class="flex-between">
              <div :style="{ color: notification.is_read ? '#909399' : '#303133' }">
                {{ notification.notification?.title }}
              </div>
              <el-tag v-if="!notification.is_read" type="danger" size="small">未读</el-tag>
            </div>
            <div style="font-size: 12px; color: #909399; margin-top: 4px;">
              {{ formatTime(notification.created_at) }}
            </div>
          </div>
        </div>
        <div v-else class="empty-text">暂无消息</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import * as echarts from 'echarts'
import dayjs from 'dayjs'

const router = useRouter()

const applicationChart = ref(null)
const employmentChart = ref(null)

const stats = ref({
  pendingApplications: 15,
  activeInternships: 128,
  pendingReimbursements: 8,
  pendingAmount: '12,500',
  employmentRate: 85.6
})

const recentTodos = ref([
  { id: 1, title: '提交第4周实习周报', due_date: '2026-04-28 18:00', priority: 'HIGH', priority_display: '高优先级' },
  { id: 2, title: '完善就业成果信息', due_date: '2026-04-30 17:00', priority: 'MEDIUM', priority_display: '中优先级' },
  { id: 3, title: '确认实习协议签署', due_date: '2026-05-05 17:00', priority: 'LOW', priority_display: '低优先级' }
])

const recentNotifications = ref([
  { id: 1, is_read: false, notification: { title: '您的实习申请已通过审核' }, created_at: '2026-04-27 10:30:00' },
  { id: 2, is_read: true, notification: { title: '系统提醒：周报提交截止日期临近' }, created_at: '2026-04-26 16:00:00' },
  { id: 3, is_read: true, notification: { title: '报销申请已发放' }, created_at: '2026-04-25 09:15:00' }
])

const getTodoTagType = (priority) => {
  const map = {
    'HIGH': 'danger',
    'MEDIUM': 'warning',
    'LOW': 'info'
  }
  return map[priority] || 'info'
}

const formatTime = (time) => {
  return dayjs(time).format('YYYY-MM-DD HH:mm')
}

const goToTodos = () => {
  router.push('/notifications/todos')
}

const goToNotifications = () => {
  router.push('/notifications/list')
}

const initApplicationChart = () => {
  const chart = echarts.init(applicationChart.value)
  const option = {
    tooltip: {
      trigger: 'axis'
    },
    xAxis: {
      type: 'category',
      data: ['1月', '2月', '3月', '4月', '5月', '6月']
    },
    yAxis: {
      type: 'value'
    },
    series: [
      {
        name: '申请数量',
        type: 'line',
        smooth: true,
        data: [20, 35, 45, 60, 55, 70],
        areaStyle: {
          color: 'rgba(64, 158, 255, 0.3)'
        },
        lineStyle: {
          color: '#409eff'
        },
        itemStyle: {
          color: '#409eff'
        }
      }
    ]
  }
  chart.setOption(option)
}

const initEmploymentChart = () => {
  const chart = echarts.init(employmentChart.value)
  const option = {
    tooltip: {
      trigger: 'item'
    },
    legend: {
      bottom: 10
    },
    series: [
      {
        type: 'pie',
        radius: ['40%', '70%'],
        avoidLabelOverlap: false,
        itemStyle: {
          borderRadius: 10,
          borderColor: '#fff',
          borderWidth: 2
        },
        label: {
          show: false
        },
        data: [
          { value: 45, name: '全职就业' },
          { value: 20, name: '升学' },
          { value: 15, name: '自主创业' },
          { value: 10, name: '出国深造' },
          { value: 10, name: '其他' }
        ]
      }
    ]
  }
  chart.setOption(option)
}

onMounted(() => {
  initApplicationChart()
  initEmploymentChart()
})
</script>
