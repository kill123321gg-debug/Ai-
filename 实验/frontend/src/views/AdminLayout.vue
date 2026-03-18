<template>
  <el-container class="admin-layout">
    <el-aside width="270px">
      <div class="logo-section">
        <div class="logo-icon">
          <svg viewBox="0 0 100 100" class="logo-svg">
            <circle cx="50" cy="50" r="45" fill="none" stroke="currentColor" stroke-width="2.5"/>
            <path d="M25 55 Q50 20 75 55" fill="none" stroke="currentColor" stroke-width="4" stroke-linecap="round"/>
            <circle cx="50" cy="25" r="6" fill="currentColor"/>
            <path d="M30 65 L50 45 L70 65" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
          </svg>
        </div>
        <div class="logo-text">
          <span class="logo-title">Sports AI</span>
          <span class="logo-subtitle">管理后台</span>
        </div>
      </div>
      
      <el-menu
        :default-active="activeMenu"
        class="el-menu-vertical"
        router
      >
        <el-menu-item index="/admin/dashboard">
          <el-icon><Odometer /></el-icon>
          <span>数据看板</span>
        </el-menu-item>
        <el-menu-item index="/admin/students">
          <el-icon><User /></el-icon>
          <span>学生管理</span>
        </el-menu-item>
        <el-menu-item index="/admin/exams">
          <el-icon><Document /></el-icon>
          <span>考试记录</span>
        </el-menu-item>
        <el-menu-item index="/admin/video">
          <el-icon><VideoCamera /></el-icon>
          <span>视频分析</span>
        </el-menu-item>
      </el-menu>
      
      <div class="sidebar-footer">
        <div class="version-info">
          <span>✨ v1.0.0</span>
        </div>
      </div>
    </el-aside>
    
    <el-container class="main-container">
      <el-header>
        <div class="header-left">
          <h2>{{ pageTitle }}</h2>
        </div>
        <div class="header-right">
          <div class="header-time">
            <span class="time-icon">☀️</span>
            {{ currentTime }}
          </div>
          <div class="user-info">
            <el-icon><User /></el-icon>
            <span>{{ username }}</span>
          </div>
          <el-button type="danger" size="default" class="logout-btn" @click="handleLogout">
            <el-icon><SwitchButton /></el-icon>
            退出
          </el-button>
        </div>
      </el-header>
      <el-main>
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Odometer, User, Document, VideoCamera, SwitchButton } from '@element-plus/icons-vue'
import { authAPI } from '../api'

const route = useRoute()
const router = useRouter()

const activeMenu = computed(() => route.path)
const username = computed(() => localStorage.getItem('username') || '管理员')
const currentTime = ref('')

let timeTimer = null

const updateTime = () => {
  const now = new Date()
  currentTime.value = now.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    weekday: 'short'
  })
}

const pageTitle = computed(() => {
  const titles = {
    '/admin/dashboard': '数据看板',
    '/admin/students': '学生管理',
    '/admin/exams': '考试记录',
    '/admin/video': '视频分析'
  }
  return titles[route.path] || '管理后台'
})

const handleLogout = async () => {
  try {
    await authAPI.logout()
  } catch (e) {}
  localStorage.removeItem('token')
  localStorage.removeItem('username')
  router.push('/login')
}

onMounted(() => {
  updateTime()
  timeTimer = setInterval(updateTime, 1000)
})

onUnmounted(() => {
  if (timeTimer) clearInterval(timeTimer)
})
</script>

<style scoped>
.admin-layout {
  min-height: 100vh;
  background: #fff5e6;
}

.el-aside {
  background: linear-gradient(180deg, #fffaf5 0%, #fff5e6 100%);
  border-right: 1px solid #ffe8d6;
  display: flex;
  flex-direction: column;
  box-shadow: 4px 0 20px rgba(255, 154, 86, 0.1);
}

.logo-section {
  padding: 28px 22px;
  display: flex;
  align-items: center;
  gap: 14px;
  border-bottom: 2px dashed #ffe8d6;
  background: linear-gradient(90deg, rgba(255, 154, 86, 0.08), transparent);
}

.logo-icon {
  width: 48px;
  height: 48px;
  color: #ff6b35;
  flex-shrink: 0;
}

.logo-svg {
  width: 100%;
  height: 100%;
  filter: drop-shadow(0 4px 10px rgba(255, 107, 53, 0.25));
}

.logo-text {
  display: flex;
  flex-direction: column;
}

.logo-title {
  font-size: 20px;
  font-weight: 800;
  color: #ff6b35;
  letter-spacing: 1px;
}

.logo-subtitle {
  font-size: 11px;
  color: #b8a599;
  letter-spacing: 2px;
}

.el-menu-vertical {
  flex: 1;
  border: none;
  background: transparent !important;
  padding: 20px 12px;
}

:deep(.el-menu-item) {
  color: #6b5b4f !important;
  margin: 6px 10px;
  border-radius: 14px;
  padding: 0 20px !important;
  height: 52px;
  line-height: 52px;
  font-size: 14px;
  font-weight: 500;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

:deep(.el-menu-item:hover) {
  background: linear-gradient(135deg, rgba(255, 154, 86, 0.12) 0%, rgba(255, 107, 53, 0.08) 100%) !important;
  color: #ff6b35 !important;
  transform: translateX(4px);
}

:deep(.el-menu-item.is-active) {
  background: linear-gradient(135deg, #ff6b35 0%, #ff9a56 100%) !important;
  color: #fff !important;
  box-shadow: 0 8px 20px rgba(255, 107, 53, 0.3);
  transform: translateX(4px);
}

:deep(.el-menu-item .el-icon) {
  font-size: 18px;
  margin-right: 12px;
}

.sidebar-footer {
  padding: 20px;
  border-top: 2px dashed #ffe8d6;
}

.version-info {
  text-align: center;
  color: #b8a599;
  font-size: 12px;
}

.main-container {
  background: linear-gradient(135deg, #fff9f5 0%, #fff5e6 100%);
}

.el-header {
  background: #fff;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 30px;
  border-bottom: 2px solid #ffe8d6;
  box-shadow: 0 4px 15px rgba(255, 154, 86, 0.08);
  height: 72px !important;
}

.header-left h2 {
  margin: 0;
  color: #2d2d2d;
  font-size: 24px;
  font-weight: 700;
  letter-spacing: 1px;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 20px;
}

.header-time {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #8b7355;
  font-size: 13px;
  padding: 8px 16px;
  background: #fff8f3;
  border-radius: 20px;
  border: 1px solid #ffe8d6;
}

.time-icon {
  font-size: 16px;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #6b5b4f;
  font-size: 14px;
  font-weight: 500;
  padding: 10px 18px;
  background: linear-gradient(135deg, #fff8f3 0%, #ffe8d6 100%);
  border-radius: 24px;
}

.user-info .el-icon {
  color: #ff9a56;
}

.logout-btn {
  background: linear-gradient(135deg, #ff758c 0%, #ff7eb3 100%) !important;
  border: none !important;
  border-radius: 24px !important;
  padding: 12px 22px !important;
  color: #fff !important;
  font-weight: 600 !important;
  display: flex !important;
  align-items: center;
  gap: 6px;
  transition: all 0.3s ease;
  box-shadow: 0 4px 15px rgba(255, 117, 140, 0.3);
}

.logout-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 25px rgba(255, 117, 140, 0.4);
}

.el-main {
  background: transparent;
  padding: 25px;
  min-height: calc(100vh - 72px);
}

:deep(.el-card) {
  background: #fff !important;
  border: 2px solid #ffe8d6 !important;
  border-radius: 20px !important;
  box-shadow: 0 8px 30px rgba(255, 154, 86, 0.1) !important;
}

:deep(.el-card__body) {
  padding: 24px;
}

:deep(.el-button--primary) {
  background: linear-gradient(135deg, #ff6b35 0%, #ff9a56 100%);
  border: none;
  border-radius: 24px;
  padding: 14px 28px;
  color: #fff;
  font-weight: 700;
  box-shadow: 0 6px 20px rgba(255, 107, 53, 0.3);
}

:deep(.el-button--primary:hover) {
  transform: translateY(-3px);
  box-shadow: 0 12px 30px rgba(255, 107, 53, 0.4);
}

:deep(.el-table) {
  background: transparent !important;
  border-radius: 16px;
  overflow: hidden;
}

:deep(.el-table th) {
  background: linear-gradient(135deg, #ff9a56 0%, #ffc857 100%) !important;
  color: #fff !important;
  border-bottom: none !important;
  font-weight: 600;
}

:deep(.el-table td) {
  background: transparent !important;
  border-bottom: 2px dashed #ffe8d6 !important;
  color: #5d4e45;
}

:deep(.el-table tr:hover td) {
  background: rgba(255, 154, 86, 0.08) !important;
}

:deep(.el-input__wrapper) {
  background: #fff8f3 !important;
  border: 2px solid #ffe8d6 !important;
  border-radius: 14px !important;
  box-shadow: none !important;
  transition: all 0.3s ease;
}

:deep(.el-input__wrapper:focus-within) {
  border-color: #ff9a56 !important;
  box-shadow: 0 0 0 4px rgba(255, 154, 86, 0.15) !important;
}

:deep(.el-input__inner) {
  color: #2d2d2d !important;
}

:deep(.el-input__inner::placeholder) {
  color: #b8a599 !important;
}

:deep(.el-select__wrapper) {
  background: #fff8f3 !important;
  border: 2px solid #ffe8d6 !important;
  border-radius: 14px !important;
  box-shadow: none !important;
}

:deep(.el-pagination) {
  --el-pagination-bg-color: #fff8f3;
  --el-pagination-text-color: #6b5b4f;
  --el-pagination-button-bg-color: #fff;
  --el-pagination-button-color: #ff6b35;
}

:deep(.el-dialog) {
  background: #fff !important;
  border: 2px solid #ffe8d6 !important;
  border-radius: 24px !important;
}

:deep(.el-dialog__title) {
  color: #2d2d2d !important;
  font-weight: 700;
}

:deep(.el-form-item__label) {
  color: #6b5b4f !important;
  font-weight: 500;
}
</style>
