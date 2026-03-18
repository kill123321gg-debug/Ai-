<template>
  <div class="login-page">
    <div class="login-bg">
      <div class="bg-shapes">
        <div class="shape shape-1"></div>
        <div class="shape shape-2"></div>
        <div class="shape shape-3"></div>
      </div>
      <div class="bg-gradient"></div>
    </div>
    
    <div class="login-container">
      <div class="login-brand">
        <div class="brand-icon">
          <svg viewBox="0 0 100 100" class="sport-icon">
            <circle cx="50" cy="50" r="45" fill="none" stroke="currentColor" stroke-width="2.5"/>
            <path d="M25 55 Q50 20 75 55" fill="none" stroke="currentColor" stroke-width="4" stroke-linecap="round"/>
            <circle cx="50" cy="25" r="6" fill="currentColor"/>
            <path d="M30 65 L50 45 L70 65" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
          </svg>
        </div>
        <h1 class="brand-title">Sports AI</h1>
        <p class="brand-subtitle">智能体育考试管理系统</p>
      </div>
      
      <div class="login-card">
        <div class="card-glow"></div>
        
        <div class="card-header">
          <span class="header-dot"></span>
          <h2>欢迎登录</h2>
          <span class="header-dot"></span>
        </div>
        
        <el-form :model="form" :rules="rules" ref="formRef" @submit.prevent="handleLogin" class="login-form">
          <el-form-item prop="username">
            <div class="input-wrapper">
              <div class="input-prefix">
                <svg viewBox="0 0 24 24" width="20" height="20">
                  <circle cx="12" cy="8" r="4" fill="currentColor"/>
                  <path d="M4 20c0-4 4-6 8-6s8 2 8 6" fill="currentColor"/>
                </svg>
              </div>
              <input 
                v-model="form.username" 
                placeholder="请输入用户名"
                class="form-input"
              />
            </div>
          </el-form-item>
          
          <el-form-item prop="password">
            <div class="input-wrapper">
              <div class="input-prefix">
                <svg viewBox="0 0 24 24" width="20" height="20">
                  <rect x="5" y="10" width="14" height="10" rx="2" fill="none" stroke="currentColor" stroke-width="2"/>
                  <path d="M8 10V6a4 4 0 118 0v4" fill="none" stroke="currentColor" stroke-width="2"/>
                </svg>
              </div>
              <input 
                v-model="form.password" 
                type="password" 
                placeholder="请输入密码"
                class="form-input"
                @keyup.enter="handleLogin"
              />
            </div>
          </el-form-item>
          
          <el-button 
            type="primary" 
            class="login-btn"
            @click="handleLogin" 
            :loading="loading"
          >
            <span v-if="!loading">立即登录</span>
            <span v-else>登录中...</span>
          </el-button>
        </el-form>
        
        <div class="login-footer">
          <a class="footer-link" @click="$router.push('/exam')">
            <svg viewBox="0 0 24 24" width="16" height="16">
              <rect x="2" y="4" width="20" height="16" rx="3" fill="currentColor"/>
              <polygon points="10,8 16,12 10,16" fill="#fff"/>
            </svg>
            学生考试入口
          </a>
          <span class="footer-divider"></span>
          <a class="footer-link" @click="$router.push('/student-register')">
            <svg viewBox="0 0 24 24" width="16" height="16">
              <circle cx="12" cy="8" r="4" fill="currentColor"/>
              <path d="M4 20c0-4 4-6 8-6s8 2 8 6" fill="currentColor"/>
              <line x1="12" y1="12" x2="12" y2="18" stroke="currentColor" stroke-width="2"/>
              <line x1="8" y1="22" x2="16" y2="22" stroke="currentColor" stroke-width="2"/>
            </svg>
            学生注册
          </a>
        </div>
      </div>
      
      <div class="login-features">
        <div class="feature-item">
          <div class="feature-icon">
            <svg viewBox="0 0 24 24" width="22" height="22">
              <circle cx="12" cy="12" r="10" fill="none" stroke="currentColor" stroke-width="2"/>
              <circle cx="12" cy="12" r="3" fill="currentColor"/>
            </svg>
          </div>
          <span>AI姿态识别</span>
        </div>
        <div class="feature-item">
          <div class="feature-icon">
            <svg viewBox="0 0 24 24" width="22" height="22">
              <rect x="3" y="8" width="18" height="8" rx="2" fill="currentColor"/>
              <text x="12" y="15" text-anchor="middle" font-size="8" fill="#fff">+</text>
            </svg>
          </div>
          <span>实时计数</span>
        </div>
        <div class="feature-item">
          <div class="feature-icon">
            <svg viewBox="0 0 24 24" width="22" height="22">
              <path d="M3 20 L8 12 L13 16 L21 6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              <circle cx="21" cy="6" r="3" fill="currentColor"/>
            </svg>
          </div>
          <span>智能评分</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { authAPI } from '../api'

const router = useRouter()
const formRef = ref(null)
const loading = ref(false)

const form = reactive({
  username: '',
  password: ''
})

const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }]
}

const handleLogin = async () => {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  
  loading.value = true
  try {
    const res = await authAPI.login(form)
    if (res.code === 200) {
      localStorage.setItem('token', res.data?.id || 'admin')
      localStorage.setItem('username', form.username)
      ElMessage.success('登录成功')
      router.push('/admin/dashboard')
    } else {
      ElMessage.error(res.message || '登录失败')
    }
  } catch (error) {
    ElMessage.error('登录失败，请检查网络')
  }
  loading.value = false
}
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  overflow: hidden;
  background: #fff5e6;
}

.login-bg {
  position: absolute;
  inset: 0;
  z-index: 0;
  overflow: hidden;
}

.bg-shapes {
  position: absolute;
  inset: 0;
}

.shape {
  position: absolute;
  border-radius: 50%;
  opacity: 0.6;
  animation: float 15s ease-in-out infinite;
}

.shape-1 {
  width: 600px;
  height: 600px;
  background: linear-gradient(135deg, #ff9a56 0%, #ff6b35 100%);
  top: -200px;
  right: -100px;
  animation-delay: 0s;
}

.shape-2 {
  width: 400px;
  height: 400px;
  background: linear-gradient(135deg, #ffc857 0%, #ff9a56 100%);
  bottom: -100px;
  left: -100px;
  animation-delay: -5s;
}

.shape-3 {
  width: 300px;
  height: 300px;
  background: linear-gradient(135deg, #ff7eb3 0%, #ff758c 100%);
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  animation-delay: -10s;
  opacity: 0.3;
}

@keyframes float {
  0%, 100% { transform: translate(0, 0) rotate(0deg); }
  25% { transform: translate(20px, -20px) rotate(5deg); }
  50% { transform: translate(0, -30px) rotate(0deg); }
  75% { transform: translate(-20px, -10px) rotate(-5deg); }
}

.bg-gradient {
  position: absolute;
  inset: 0;
  background: 
    linear-gradient(135deg, rgba(255, 245, 230, 0.95) 0%, rgba(255, 240, 220, 0.9) 100%),
    url("data:image/svg+xml,%3Csvg width='60' height='60' viewBox='0 0 60 60' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' fill-rule='evenodd'%3E%3Cg fill='%23ff9a56' fill-opacity='0.05'%3E%3Cpath d='M36 34v-4h-2v4h-4v2h4v4h2v-4h4v-2h-4zm0-30V0h-2v4h-4v2h4v4h2V6h4V4h-4zM6 34v-4H4v4H0v2h4v4h2v-4h4v-2H6zM6 4V0H4v4H0v2h4v4h2V6h4V4H6z'/%3E%3C/g%3E%3C/g%3E%3C/svg%3E");
}

.login-container {
  position: relative;
  z-index: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 35px;
  padding: 20px;
  max-width: 480px;
}

.login-brand {
  text-align: center;
}

.brand-icon {
  width: 90px;
  height: 90px;
  margin: 0 auto 18px;
  color: #ff6b35;
  animation: pulse 3s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% { transform: scale(1); }
  50% { transform: scale(1.08); }
}

.sport-icon {
  width: 100%;
  height: 100%;
  filter: drop-shadow(0 8px 20px rgba(255, 107, 53, 0.3));
}

.brand-title {
  font-size: 48px;
  font-weight: 800;
  margin: 0;
  letter-spacing: 3px;
  background: linear-gradient(135deg, #ff6b35 0%, #ff9a56 50%, #ffc857 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  text-shadow: 0 4px 20px rgba(255, 107, 53, 0.3);
}

.brand-subtitle {
  font-size: 15px;
  color: #8b7355;
  margin: 12px 0 0 0;
  letter-spacing: 4px;
  font-weight: 500;
}

.login-card {
  width: 400px;
  background: rgba(255, 255, 255, 0.95);
  border-radius: 28px;
  padding: 40px 45px;
  box-shadow: 
    0 25px 80px rgba(255, 107, 53, 0.15),
    0 10px 40px rgba(0, 0, 0, 0.08),
    inset 0 1px 0 rgba(255, 255, 255, 0.8);
  position: relative;
  overflow: hidden;
}

.card-glow {
  position: absolute;
  top: -50%;
  left: -50%;
  width: 200%;
  height: 200%;
  background: radial-gradient(circle, rgba(255, 154, 86, 0.1) 0%, transparent 60%);
  pointer-events: none;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 15px;
  margin-bottom: 35px;
}

.header-dot {
  width: 8px;
  height: 8px;
  background: linear-gradient(135deg, #ff6b35, #ffc857);
  border-radius: 50%;
  animation: blink 2s ease-in-out infinite;
}

@keyframes blink {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.4; }
}

.card-header h2 {
  font-size: 22px;
  font-weight: 700;
  color: #2d2d2d;
  margin: 0;
  letter-spacing: 2px;
}

.login-form :deep(.el-form-item) {
  margin-bottom: 22px;
}

.input-wrapper {
  position: relative;
  display: flex;
  align-items: center;
  background: #fff8f3;
  border: 2px solid #ffe8d6;
  border-radius: 16px;
  padding: 0 18px;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.input-wrapper:focus-within {
  border-color: #ff9a56;
  background: #fff;
  box-shadow: 0 0 0 4px rgba(255, 154, 86, 0.15), 0 8px 25px rgba(255, 107, 53, 0.1);
}

.input-prefix {
  color: #ff9a56;
  display: flex;
  align-items: center;
  opacity: 0.8;
}

.form-input {
  flex: 1;
  background: transparent;
  border: none;
  outline: none;
  padding: 16px 14px;
  font-size: 15px;
  color: #2d2d2d;
}

.form-input::placeholder {
  color: #b8a599;
}

.login-btn {
  width: 100%;
  height: 56px;
  background: linear-gradient(135deg, #ff6b35 0%, #ff9a56 100%);
  border: none;
  border-radius: 16px;
  font-size: 17px;
  font-weight: 700;
  color: #fff;
  letter-spacing: 3px;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  margin-top: 15px;
  box-shadow: 0 8px 25px rgba(255, 107, 53, 0.35);
}

.login-btn:hover {
  transform: translateY(-3px);
  box-shadow: 0 15px 40px rgba(255, 107, 53, 0.4);
}

.login-btn:active {
  transform: translateY(-1px);
}

.login-footer {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 20px;
  margin-top: 30px;
  padding-top: 25px;
  border-top: 2px dashed #ffe8d6;
}

.footer-link {
  display: flex;
  align-items: center;
  gap: 7px;
  color: #8b7355;
  font-size: 14px;
  cursor: pointer;
  transition: all 0.3s ease;
  text-decoration: none;
  font-weight: 500;
}

.footer-link:hover {
  color: #ff6b35;
  transform: translateY(-2px);
}

.footer-divider {
  width: 1px;
  height: 16px;
  background: #e0d5c7;
}

.login-features {
  display: flex;
  gap: 35px;
}

.feature-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  color: #8b7355;
  font-size: 13px;
  font-weight: 500;
  transition: all 0.3s ease;
}

.feature-item:hover {
  color: #ff6b35;
  transform: translateY(-3px);
}

.feature-icon {
  width: 50px;
  height: 50px;
  background: linear-gradient(135deg, #fff8f3 0%, #ffe8d6 100%);
  border-radius: 16px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #ff9a56;
  transition: all 0.3s ease;
}

.feature-item:hover .feature-icon {
  background: linear-gradient(135deg, #ff6b35 0%, #ff9a56 100%);
  color: #fff;
  box-shadow: 0 8px 20px rgba(255, 107, 53, 0.3);
}

@media (max-width: 480px) {
  .login-card {
    width: 100%;
    padding: 35px 28px;
    border-radius: 24px;
  }
  
  .brand-title {
    font-size: 36px;
  }
  
  .login-features {
    flex-wrap: wrap;
    justify-content: center;
    gap: 20px;
  }
  
  .shape-1, .shape-2 {
    width: 300px;
    height: 300px;
  }
}
</style>
