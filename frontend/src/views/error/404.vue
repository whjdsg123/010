<template>
  <div class="flex-center" style="height: 100%; flex-direction: column;">
    <div style="font-size: 120px; font-weight: bold; color: #909399;">404</div>
    <div style="font-size: 24px; color: #606266; margin: 20px 0;">抱歉，您访问的页面不存在</div>
    <el-button type="primary" @click="goHome">返回首页</el-button>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'

const router = useRouter()

const goHome = () => {
  router.push('/dashboard')
}
</script>
