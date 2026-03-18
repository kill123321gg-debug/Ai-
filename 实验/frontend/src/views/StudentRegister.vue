<template>
  <div class="register-container">
    <el-card class="register-card">
      <template #header>
        <div class="card-header">
          <h2>学生注册</h2>
          <p class="subtitle">请填写基本信息并采集人脸照片</p>
        </div>
      </template>
      
      <el-steps :active="step" finish-status="success" align-center>
        <el-step title="填写信息" />
        <el-step title="采集人脸" />
      </el-steps>
      
      <div class="step-content">
        <el-form v-if="step === 0" :model="form" :rules="rules" ref="formRef" label-width="80px">
          <el-form-item label="学号" prop="student_no">
            <el-input v-model="form.student_no" placeholder="请输入学号" />
          </el-form-item>
          <el-form-item label="姓名" prop="name">
            <el-input v-model="form.name" placeholder="请输入姓名" />
          </el-form-item>
          <el-form-item label="班级">
            <el-input v-model="form.class_name" placeholder="请输入班级" />
          </el-form-item>
          <el-form-item label="性别">
            <el-radio-group v-model="form.gender">
              <el-radio value="男">男</el-radio>
              <el-radio value="女">女</el-radio>
            </el-radio-group>
          </el-form-item>
          <el-form-item>
            <el-button type="primary" @click="nextStep" style="width: 100%;">
              下一步：采集人脸
            </el-button>
          </el-form-item>
        </el-form>
        
        <div v-if="step === 1" class="face-capture">
          <div class="camera-box">
            <video ref="videoRef" autoplay playsinline></video>
            <canvas ref="canvasRef" style="display: none;"></canvas>
            <div v-if="!cameraStarted" class="camera-tip">
              点击下方按钮开启摄像头
            </div>
            <div class="face-guide" v-if="cameraStarted">
              <div class="guide-circle"></div>
              <span>请将脸部置于圆圈内</span>
            </div>
          </div>
          
          <div class="capture-btns">
            <el-button v-if="!cameraStarted" type="primary" @click="startCamera">
              开启摄像头
            </el-button>
            <template v-else>
              <el-button type="success" @click="captureFace">
                拍照录入
              </el-button>
              <el-button @click="retakePhoto" v-if="capturedImage">
                重新拍照
              </el-button>
              <el-button type="info" @click="skipFace">
                跳过（可后续录入）
              </el-button>
            </template>
          </div>
          
          <div v-if="capturedImage" class="preview-box">
            <img :src="capturedImage" alt="已拍摄照片" />
          </div>
          
          <el-button v-if="capturedImage || step === 1" type="primary" @click="handleRegister" :loading="loading" style="width: 100%; margin-top: 20px;">
            完成注册
          </el-button>
        </div>
      </div>
      
      <div class="login-link">
        <span>已有账号？</span>
        <el-link type="primary" @click="$router.push('/exam')">直接登录</el-link>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { studentAPI } from '../api'

const router = useRouter()
const formRef = ref(null)
const step = ref(0)
const loading = ref(false)
const videoRef = ref(null)
const canvasRef = ref(null)
const cameraStarted = ref(false)
const capturedImage = ref(null)
let videoStream = null

const form = reactive({
  student_no: '',
  name: '',
  class_name: '',
  gender: '男'
})

const rules = {
  student_no: [
    { required: true, message: '请输入学号', trigger: 'blur' }
  ],
  name: [
    { required: true, message: '请输入姓名', trigger: 'blur' }
  ]
}

const nextStep = async () => {
  const valid = await formRef.value.validate().catch(() => false)
  if (valid) {
    step.value = 1
  }
}

const startCamera = async () => {
  try {
    videoStream = await navigator.mediaDevices.getUserMedia({
      video: { width: 640, height: 480, facingMode: 'user' }
    })
    if (videoRef.value) {
      videoRef.value.srcObject = videoStream
      await new Promise(resolve => {
        videoRef.value.onloadedmetadata = () => {
          videoRef.value.play()
          resolve()
        }
      })
      cameraStarted.value = true
    }
  } catch (e) {
    ElMessage.error('无法访问摄像头，请检查权限')
  }
}

const captureFace = () => {
  if (!videoRef.value || !canvasRef.value) return
  
  const canvas = canvasRef.value
  canvas.width = videoRef.value.videoWidth
  canvas.height = videoRef.value.videoHeight
  canvas.getContext('2d').drawImage(videoRef.value, 0, 0)
  capturedImage.value = canvas.toDataURL('image/jpeg')
  
  if (videoStream) {
    videoStream.getTracks().forEach(t => t.stop())
    cameraStarted.value = false
  }
}

const retakePhoto = () => {
  capturedImage.value = null
  startCamera()
}

const skipFace = () => {
  step.value = 2
}

const handleRegister = async () => {
  loading.value = true
  
  const image = capturedImage.value ? capturedImage.value.split(',')[1] : null
  
  try {
    const res = await studentAPI.publicRegister({
      student_no: form.student_no,
      name: form.name,
      class_name: form.class_name,
      gender: form.gender,
      image
    })
    
    if (res.code === 200) {
      ElMessage.success('注册成功！')
      localStorage.setItem('student', JSON.stringify(res.data))
      router.push('/exam')
    } else {
      ElMessage.error(res.message || '注册失败')
    }
  } catch (e) {
    ElMessage.error('注册失败，请稍后重试')
  }
  
  loading.value = false
}

onUnmounted(() => {
  if (videoStream) {
    videoStream.getTracks().forEach(t => t.stop())
  }
})
</script>

<style scoped>
.register-container {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 100vh;
  background: linear-gradient(135deg, #fff9f5 0%, #fff5e6 100%);
  padding: 20px;
  position: relative;
  overflow: hidden;
}

.register-container::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: 
    radial-gradient(ellipse at 20% 80%, rgba(255, 154, 86, 0.08) 0%, transparent 50%),
    radial-gradient(ellipse at 80% 20%, rgba(255, 200, 100, 0.08) 0%, transparent 50%),
    radial-gradient(ellipse at 60% 70%, rgba(103, 194, 58, 0.08) 0%, transparent 40%);
  pointer-events: none;
}

.register-card {
  width: 520px;
  max-width: 100%;
  border-radius: 24px;
  box-shadow: 0 20px 60px rgba(255, 154, 86, 0.15);
  background: #fff;
  border: 2px solid #ffe8d6;
  position: relative;
  z-index: 1;
}

:deep(.el-card__header) {
  background: linear-gradient(135deg, rgba(255, 154, 86, 0.1) 0%, rgba(255, 107, 53, 0.05) 100%);
  border-bottom: 2px dashed #ffe8d6;
  border-radius: 24px 24px 0 0;
  padding: 28px;
}

:deep(.el-card__body) {
  padding: 30px;
}

.card-header {
  text-align: center;
}

.card-header h2 {
  color: #2d2d2d;
  margin: 0 0 8px 0;
  font-size: 24px;
  font-weight: 700;
}

.subtitle {
  color: #8b7355;
  font-size: 14px;
  margin: 0;
}

.step-content {
  margin-top: 30px;
  min-height: 300px;
}

.camera-box {
  position: relative;
  width: 100%;
  max-width: 340px;
  height: 260px;
  margin: 0 auto;
  background: #1a1a2e;
  border-radius: 16px;
  overflow: hidden;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.3);
}

.camera-box video {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transform: scaleX(-1);
}

.camera-tip {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  color: #fff;
  font-size: 14px;
  text-align: center;
}

.face-guide {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  display: flex;
  flex-direction: column;
  align-items: center;
  pointer-events: none;
}

.guide-circle {
  width: 180px;
  height: 180px;
  border: 3px dashed #67c23a;
  border-radius: 50%;
  animation: pulse 2s infinite;
  box-shadow: 0 0 20px rgba(103, 194, 58, 0.3);
}

@keyframes pulse {
  0%, 100% { opacity: 0.5; transform: translate(-50%, -50%) scale(1); }
  50% { opacity: 1; transform: translate(-50%, -50%) scale(1.05); }
}

.face-guide span {
  color: #fff;
  font-size: 13px;
  margin-top: 12px;
  text-shadow: 0 1px 3px rgba(0,0,0,0.5);
  background: rgba(0, 0, 0, 0.5);
  padding: 5px 15px;
  border-radius: 20px;
}

.capture-btns {
  display: flex;
  justify-content: center;
  gap: 15px;
  margin-top: 25px;
  flex-wrap: wrap;
}

:deep(.el-button--success) {
  background: linear-gradient(135deg, #67c23a 0%, #85ce61 100%);
  border: none;
  padding: 12px 30px;
  border-radius: 25px;
  box-shadow: 0 4px 15px rgba(103, 194, 58, 0.4);
}

:deep(.el-button--success:hover) {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(103, 194, 58, 0.5);
}

:deep(.el-button--primary) {
  background: linear-gradient(135deg, #409eff 0%, #66b1ff 100%);
  border: none;
  padding: 12px 30px;
  border-radius: 25px;
  box-shadow: 0 4px 15px rgba(64, 158, 255, 0.4);
}

:deep(.el-button--primary:hover) {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(64, 158, 255, 0.5);
}

.preview-box {
  text-align: center;
  margin-top: 25px;
}

.preview-box img {
  width: 180px;
  height: 140px;
  border-radius: 12px;
  object-fit: cover;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.2);
}

.login-link {
  text-align: center;
  margin-top: 25px;
  color: #909399;
}

.login-link a {
  color: #409eff;
  font-weight: 500;
  text-decoration: none;
}

.login-link a:hover {
  text-decoration: underline;
}

:deep(.el-form-item__label) {
  font-weight: 500;
  color: #606266;
}

:deep(.el-input__wrapper) {
  border-radius: 10px;
  background: #fff !important;
  border: 1px solid #dcdfe6 !important;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05) !important;
}

:deep(.el-input__wrapper:hover) {
  border-color: #409eff !important;
}

:deep(.el-input__wrapper.is-focus) {
  border-color: #409eff !important;
  box-shadow: 0 0 0 2px rgba(64, 158, 255, 0.2) !important;
}

:deep(.el-input__inner) {
  color: #333 !important;
  -webkit-text-fill-color: #333 !important;
}

:deep(.el-input__inner)::placeholder {
  color: #999 !important;
}

:deep(.el-radio-group) {
  display: flex;
  gap: 10px;
}

:deep(.el-radio-button__inner) {
  border-radius: 20px !important;
}

:deep(.el-radio-button__original-radio:checked + .el-radio-button__inner) {
  background: linear-gradient(135deg, #409eff 0%, #66b1ff 100%);
  border-color: #409eff;
}
</style>
