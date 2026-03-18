<template>
  <div class="exam-page">
    <div class="exam-container">
      <el-card class="exam-card">
        <template #header>
          <div class="card-header">
            <h2>智能体育考试</h2>
            <span class="student-info" v-if="student">{{ student.name }} - {{ student.class_name }}</span>
          </div>
        </template>

        <!-- 步骤指示器 -->
        <el-steps :active="step - 1" finish-status="success" align-center style="margin-bottom: 30px;">
          <el-step title="身份验证" />
          <el-step title="选择项目" />
          <el-step title="考试进行" />
          <el-step title="等待提交" />
        </el-steps>

        <!-- 身份验证步骤 -->
        <div v-if="step === 1" class="step-content">
          <h3>步骤一：身份验证</h3>
          <el-alert
            title="请将脸部对准摄像头进行身份验证"
            type="info"
            :closable="false"
            show-icon
            style="margin-bottom: 20px;"
          />
          
          <div class="camera-container">
            <video ref="verifyVideo" autoplay playsinline class="camera-video"></video>
            <canvas ref="verifyCanvas" style="display: none;"></canvas>
            <div v-if="verifying" class="camera-overlay">
              <el-icon class="loading-icon"><Loading /></el-icon>
              <span>验证中...</span>
            </div>
          </div>

          <div class="verify-result" v-if="verifyStatus">
            <el-result
              :icon="verifyStatus === 'success' ? 'success' : 'error'"
              :title="verifyStatus === 'success' ? '验证成功' : '验证失败'"
              :sub-title="verifyStatus === 'success' ? `欢迎 ${student?.name || ''} (${student?.student_no || ''})，请选择考试项目开始考试` : verifyMessage"
            >
              <template #extra>
                <el-button v-if="verifyStatus !== 'success'" type="primary" @click="retryVerify">
                  重新验证
                </el-button>
                <el-button v-else type="primary" @click="step = 2">下一步</el-button>
              </template>
            </el-result>
          </div>
        </div>

        <!-- 考试项目选择 -->
        <div v-if="step === 2" class="step-content">
          <h3>步骤二：选择考试项目</h3>
          
          <!-- 学生信息展示 -->
          <div class="student-info-card">
            <div class="student-info-header">
              <el-icon><User /></el-icon>
              <span>考生信息</span>
            </div>
            <div class="student-info-content">
              <div class="info-row">
                <span class="info-label">姓名：</span>
                <span class="info-value">{{ student?.name || '' }}</span>
              </div>
              <div class="info-row">
                <span class="info-label">学号：</span>
                <span class="info-value">{{ student?.student_no || '' }}</span>
              </div>
              <div class="info-row">
                <span class="info-label">班级：</span>
                <span class="info-value">{{ student?.class_name || '' }}</span>
              </div>
            </div>
          </div>
          
          <!-- 考试项目选择 -->
          <div class="exam-type-section">
            <div class="section-header">
              <el-icon><List /></el-icon>
              <span>选择考试项目</span>
            </div>
            
            <div class="exam-type-list">
              <div
                class="exam-type-card"
                v-for="item in examTypeList"
                :key="item.type"
                :class="{ active: examForm.exam_type === item.type }"
                @click="examForm.exam_type = item.type"
              >
                <div class="type-icon">{{ item.icon }}</div>
                <div class="type-info">
                  <h4>{{ item.name }}</h4>
                  <p>{{ item.desc }}</p>
                </div>
                <div class="type-check" v-if="examForm.exam_type === item.type">
                  <el-icon><Check /></el-icon>
                </div>
              </div>
            </div>
            
            <!-- 选中的项目信息 -->
            <div class="selected-exam-info" v-if="examForm.exam_type">
              <el-tag type="success" size="large" effect="dark">
                已选择：{{ examTypeMap[examForm.exam_type] }}
              </el-tag>
              <div class="exam-tips-card">
                <el-icon><InfoFilled /></el-icon>
                <span>{{ getExamTips(examForm.exam_type) }}</span>
              </div>
            </div>
          </div>
          
          <div class="exam-action">
            <el-button type="primary" size="large" class="start-exam-btn" :disabled="!examForm.exam_type" @click="startExam">
              <el-icon><VideoPlay /></el-icon>
              开始考试
            </el-button>
          </div>
        </div>

        <!-- 考试进行中 -->
        <div v-if="step === 3" class="step-content">
          <div class="exam-header">
            <h3>步骤三：考试进行中</h3>
            <el-button type="danger" @click="handleExitExam">
              退出考试
            </el-button>
          </div>
          
          <el-alert
            :title="`考生：${student?.name || ''} (${student?.student_no || ''}) - ${student?.class_name || ''}`"
            type="success"
            :closable="false"
            style="margin-bottom: 20px;"
          />
          
          <div class="exam-display">
            <div class="video-container" :class="{'has-stream': examStream?.value}">
              <video ref="examVideo" autoplay playsinline muted class="exam-video" @loadedmetadata="onVideoLoaded"></video>
              <canvas ref="examCanvas" class="pose-canvas"></canvas>
              <div class="video-overlay" v-if="cameraLoading">
                <el-icon class="loading-icon is-loading"><Loading /></el-icon>
                <span>{{ cameraError || '正在启动摄像头...' }}</span>
              </div>
            </div>
            
            <div class="exam-info">
              <el-card>
                <template #header>实时计数</template>
                <div class="count-display">
                  <span class="count-value">{{ currentCount }}</span>
                  <span class="count-label">次</span>
                </div>
              </el-card>
              
              <el-card style="margin-top: 10px;">
                <template #header>考试时间</template>
                <div class="timer-display">
                  <span class="timer-value" :class="{'timer-warning': examTime >= 90}">{{ formatTime(examTime) }}</span>
                </div>
              </el-card>
              
              <el-card style="margin-top: 10px;">
                <template #header>当前状态</template>
                <el-tag :type="examStatus === 'ready' ? 'info' : examStatus === 'counting' ? 'success' : 'warning'">
                  {{ statusText }}
                </el-tag>
              </el-card>
            </div>
          </div>

          <div class="exam-controls">
            <el-button type="danger" size="large" @click="stopExam">
              结束考试
            </el-button>
          </div>
        </div>

        <!-- 等待提交 -->
        <div v-if="step === 5" class="step-content">
          <h3>步骤四：等待提交</h3>
          
          <el-alert
            :title="`考生：${student?.name || ''} (${student?.student_no || ''}) - ${student?.class_name || ''}`"
            type="success"
            :closable="false"
            style="margin-bottom: 20px;"
          />
          
          <el-result
            icon="warning"
            title="考试已结束"
            sub-title="请确认提交成绩"
          >
            <template #extra>
              <el-descriptions :column="2" border style="margin-bottom: 20px;">
                <el-descriptions-item label="考试项目">
                  {{ examTypeMap[examForm.exam_type] }}
                </el-descriptions-item>
                <el-descriptions-item label="动作计数">
                  {{ currentCount }}
                </el-descriptions-item>
                <el-descriptions-item label="考试得分">
                  {{ calculatedScore }}
                </el-descriptions-item>
                <el-descriptions-item label="考试时长">
                  {{ examTime }}秒
                </el-descriptions-item>
              </el-descriptions>
              
              <div class="submit-countdown" v-if="countdown > 0">
                <p>距离自动提交还剩 <strong>{{ countdown }}</strong> 秒</p>
              </div>
              
              <div class="submit-actions">
                <el-button type="danger" size="large" @click="handleLeave">
                  离开（不提交）
                </el-button>
                <el-button type="primary" size="large" @click="confirmSubmit">
                  确认提交成绩
                </el-button>
              </div>
            </template>
          </el-result>
        </div>

        <!-- 考试结果 -->
        <div v-if="step === 6" class="step-content">
          <h3>步骤五：考试结果</h3>
          
          <el-result
            icon="success"
            title="成绩提交成功"
            sub-title="感谢使用智能体育考试系统"
          >
            <template #extra>
              <el-descriptions :column="2" border style="margin-bottom: 20px;">
                <el-descriptions-item label="考试项目">
                  {{ examTypeMap[examForm.exam_type] }}
                </el-descriptions-item>
                <el-descriptions-item label="动作计数">
                  {{ examResult.current_count }}
                </el-descriptions-item>
                <el-descriptions-item label="考试得分">
                  {{ examResult.final_score }}
                </el-descriptions-item>
                <el-descriptions-item label="考试时长">
                  {{ examResult.exam_duration }}秒
                </el-descriptions-item>
              </el-descriptions>
              
              <el-button type="primary" @click="getEvaluation" :loading="evaluating">
                获取AI评价
              </el-button>
              <el-button @click="resetExam">再次考试</el-button>
            </template>
          </el-result>

          <el-card v-if="evaluation" class="evaluation-card">
            <template #header>智能评价</template>
            <p class="evaluation-text">{{ evaluation }}</p>
          </el-card>
        </div>
      </el-card>
    </div>

    <!-- 退出确认对话框 -->
    <el-dialog v-model="exitDialogVisible" title="退出考试" width="400px">
      <p>确定要退出考试吗？退出后本次考试将不会保存。</p>
      <template #footer>
        <el-button @click="exitDialogVisible = false">取消</el-button>
        <el-button type="danger" @click="confirmExit">确认退出</el-button>
      </template>
    </el-dialog>

    <!-- 提交确认对话框 -->
    <el-dialog v-model="submitDialogVisible" title="提交成绩" width="400px">
      <p>确定要提交成绩吗？提交后将无法修改。</p>
      <el-descriptions :column="1" border>
        <el-descriptions-item label="考试项目">{{ examTypeMap[examForm.exam_type] }}</el-descriptions-item>
        <el-descriptions-item label="动作计数">{{ currentCount }}</el-descriptions-item>
        <el-descriptions-item label="考试得分">{{ calculatedScore }}</el-descriptions-item>
      </el-descriptions>
      <template #footer>
        <el-button @click="submitDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitResult">确认提交</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onUnmounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Loading, VideoPause, Check, VideoPlay, User, List, InfoFilled } from '@element-plus/icons-vue'
import { studentAPI, aiAPI, evaluateAPI } from '../api'

const router = useRouter()
const step = ref(1)
const student = ref(null)
const verifying = ref(false)
const verifyStatus = ref('')
const verifyMessage = ref('')

const verifyVideo = ref(null)
const verifyCanvas = ref(null)
let verifyStream = null

const examForm = reactive({
  exam_type: ''
})

const examVideo = ref(null)
const examCanvas = ref(null)
const examStream = ref(null)
let animationFrameId = null

const currentCount = ref(0)
const examTime = ref(0)
const examStatus = ref('ready')
const isExamRunning = ref(false)
let examTimer = null
let countdownTimer = null

const cameraLoading = ref(false)
const cameraError = ref('')

const examResult = ref(null)
const evaluation = ref('')
const evaluating = ref(false)

const exitDialogVisible = ref(false)
const submitDialogVisible = ref(false)
const countdown = ref(300)
const WAIT_TIME = 300

const examTypeList = ref([
  {
    type: 'pull_up',
    name: '引体向上',
    icon: '🏋️',
    desc: '男生项目 - 记录有效次数',
    tips: '正握单杠，身体悬空，下巴过杠时计数'
  },
  {
    type: 'push_up',
    name: '俯卧撑',
    icon: '💪',
    desc: '通用项目 - 记录有效次数',
    tips: '身体保持平直，肘部弯曲至90度以上'
  },
  {
    type: 'sit_up',
    name: '仰卧起坐',
    icon: '🧘',
    desc: '通用项目 - 记录有效次数',
    tips: '双膝弯曲90度，双手抱头起身'
  }
])

const examTypeMap = {
  pull_up: '引体向上',
  push_up: '俯卧撑',
  sit_up: '仰卧起坐'
}

const getExamTips = (type) => {
  const item = examTypeList.value.find(item => item.type === type)
  return item ? item.tips : '按要求完成考试'
}

const statusText = computed(() => {
  const map = {
    ready: '等待开始',
    counting: '计数中',
    paused: '已暂停'
  }
  return map[examStatus.value]
})

const calculatedScore = computed(() => {
  return Math.round(currentCount.value * 10)
})

const initCamera = async (videoEl) => {
  console.log('initCamera called, videoEl:', videoEl)
  if (!videoEl) {
    console.error('Video element not found')
    return null
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({
      video: { width: 1280, height: 720, facingMode: 'user' }
    })
    console.log('getUserMedia success, stream:', stream)
    videoEl.srcObject = stream
    
    // 等待元数据加载
    await new Promise((resolve, reject) => {
      videoEl.onloadedmetadata = () => {
        console.log('Video metadata loaded, videoWidth:', videoEl.videoWidth, 'videoHeight:', videoEl.videoHeight)
        videoEl.play().then(() => {
          console.log('Video playing')
          resolve()
        }).catch(reject)
      }
      videoEl.onerror = (e) => {
        console.error('Video error:', e)
        reject(e)
      }
    })
    
    // 额外等待一小段时间确保视频帧已渲染
    await new Promise(resolve => setTimeout(resolve, 200))
    
    return stream
  } catch (e) {
    console.error('initCamera error:', e)
    ElMessage.error('无法访问摄像头: ' + e.message)
    return null
  }
}

const stopCamera = (stream) => {
  if (stream) {
    stream.getTracks().forEach(t => t.stop())
  }
}

const onVideoLoaded = () => {
  console.log('视频已加载', examVideo.value?.videoWidth, examVideo.value?.videoHeight)
}

const startVerify = async () => {
  verifying.value = true
  verifyStatus.value = ''
  
  verifyStream = await initCamera(verifyVideo.value)
  
  if (verifyStream) {
    await new Promise(resolve => setTimeout(resolve, 1000))
    
    const canvas = verifyCanvas.value
    canvas.width = verifyVideo.value.videoWidth
    canvas.height = verifyVideo.value.videoHeight
    canvas.getContext('2d').drawImage(verifyVideo.value, 0, 0)
    const image = canvas.toDataURL('image/jpeg').split(',')[1]
    
    try {
      const res = await aiAPI.verifyFace({ image })
      if (res.code === 200 && res.data?.student) {
        student.value = res.data.student
        verifyStatus.value = 'success'
      } else {
        verifyStatus.value = 'error'
        verifyMessage.value = res.message || '未找到匹配的学生信息'
      }
    } catch (e) {
      verifyStatus.value = 'error'
      verifyMessage.value = '验证服务异常'
    }
  }
  
  verifying.value = false
}

const retryVerify = () => {
  verifyStatus.value = ''
  startVerify()
}

const startExam = async () => {
  if (!examForm.exam_type) {
    ElMessage.warning('请选择考试项目')
    return
  }
  
  step.value = 3
  cameraLoading.value = true
  cameraError.value = ''
  
  // 等待DOM渲染完成
  await new Promise(resolve => setTimeout(resolve, 100))
  
  // 强制刷新Vue的ref
  await nextTick()
  
  console.log('开始初始化摄像头...')
  console.log('examVideo.value:', examVideo.value)
  
  // 如果ref还没绑定，直接查询DOM
  let videoEl = examVideo.value
  if (!videoEl) {
    console.log('使用document.querySelector获取video元素')
    videoEl = document.querySelector('.exam-video')
  }
  
  console.log('最终使用的video元素:', videoEl)
  const stream = await initCamera(videoEl)
  examStream.value = stream
  console.log('摄像头初始化结果:', stream)
  
  if (!stream) {
    cameraError.value = '无法启动摄像头'
    cameraLoading.value = false
    ElMessage.error('无法启动摄像头')
    return
  }
  
  // 等待视频加载
  await new Promise(resolve => {
    if (examVideo.value.readyState >= 3) {
      resolve()
    } else {
      examVideo.value.onloadeddata = () => {
        console.log('Video onloadeddata fired')
        resolve()
      }
    }
  })
  
  console.log('视频已加载, dimensions:', examVideo.value.videoWidth, examVideo.value.videoHeight)
  console.log('examVideo readyState:', examVideo.value.readyState)
  
  cameraLoading.value = false
  
  console.log('调用后端开始考试接口...')
  try {
    const res = await aiAPI.startExam({
      student_id: student.value.id,
      exam_type: examForm.exam_type
    })
    console.log('开始考试返回:', res)
  } catch (e) {
    console.error('开始考试请求失败:', e)
  }
  
  isExamRunning.value = true
  examStatus.value = 'counting'
  examTime.value = 0
  currentCount.value = 0
  
  examTimer = setInterval(() => {
    examTime.value++
    if (examTime.value >= 120) {
      stopExam()
    }
  }, 1000)
  
  setTimeout(() => {
    if (examVideo.value && examCanvas.value && isExamRunning.value) {
      processFrame()
    }
  }, 1000)
}

// 帧计数器
let frameCounter = 0

const processFrame = async () => {
  if (!isExamRunning.value) return
  if (!examCanvas.value || !examVideo.value) {
    console.log('Canvas or video not ready, retrying...')
    animationFrameId = setTimeout(processFrame, 100)
    return
  }
  
  const video = examVideo.value
  const canvas = examCanvas.value
  
  // 检查视频是否准备好
  if (video.readyState < 3) {
    console.log('Video not ready, readyState:', video.readyState)
    animationFrameId = setTimeout(processFrame, 100)
    return
  }
  
  if (video.videoWidth === 0 || video.videoHeight === 0) {
    console.log('Video dimensions not ready')
    animationFrameId = setTimeout(processFrame, 100)
    return
  }
  
  // 设置canvas尺寸
  if (canvas.width !== video.videoWidth || canvas.height !== video.videoHeight) {
    canvas.width = video.videoWidth
    canvas.height = video.videoHeight
    console.log('Canvas尺寸设置:', canvas.width, 'x', canvas.height)
  }
  
  const ctx = canvas.getContext('2d')
  if (!ctx) {
    console.error('Canvas context not available')
    animationFrameId = setTimeout(processFrame, 100)
    return
  }
  
  // 绘制视频帧到canvas
  ctx.drawImage(video, 0, 0, canvas.width, canvas.height)
  
  try {
    // 降低采样频率以提高性能（每3帧发送一次，参考备份代码）
    if (frameCounter % 3 === 0) {
      const imageData = canvas.toDataURL('image/jpeg', 0.7).split(',')[1]
      const res = await aiAPI.processFrame({ image: imageData })
      
      if (res.code === 200 && res.data) {
        currentCount.value = res.data.current_count || 0
        
        console.log('后端返回数据:', res.data)
        console.log('骨架连接:', res.data.skeleton)
        console.log('关键点数据:', res.data.pose_points)
        
        // 优先使用后端返回的标注图像
        if (res.data.annotated_image) {
          const img = new Image()
          img.onload = () => {
            // 先清除画布，然后绘制标注图像
            ctx.clearRect(0, 0, canvas.width, canvas.height)
            ctx.drawImage(img, 0, 0, canvas.width, canvas.height)
          }
          img.src = 'data:image/jpeg;base64,' + res.data.annotated_image
        } else if (res.data.pose_points && res.data.pose_points.length > 0) {
          // 使用前端绘制姿态 - 先重新绘制视频帧，再绘制姿态
          ctx.drawImage(video, 0, 0, canvas.width, canvas.height)
          drawPose(ctx, res.data.pose_points, res.data.skeleton)
        }
      }
    }
    frameCounter++
  } catch (e) {
    console.error('处理帧失败', e)
  }
  
  if (isExamRunning.value) {
    animationFrameId = setTimeout(processFrame, 100)  // 10fps
  }
}

// 关键点名称和颜色配置（参考备份代码）
const keypointNames = [
  '鼻子', '左眼', '右眼', '左耳', '右耳',
  '左肩', '右肩', '左肘', '右肘', '左腕', '右腕',
  '左髋', '右髋', '左膝', '右膝', '左踝', '右踝'
]

const keypointColors = [
  '#FF6B6B', '#4ECDC4', '#4ECDC4', '#45B7D1', '#45B7D1',
  '#96CEB4', '#96CEB4', '#FFEAA7', '#FFEAA7', '#DDA0DD', '#DDA0DD',
  '#98D8C8', '#98D8C8', '#F7DC6F', '#F7DC6F', '#BB8FCE', '#BB8FCE'
]

// 骨骼连接定义（参考备份代码）
const skeletonConnections = [
  [0, 1], [1, 2], [2, 3], [3, 4],  // 头部
  [0, 5], [5, 7], [7, 9],          // 左臂
  [0, 6], [6, 8], [8, 10],         // 右臂
  [5, 6],                          // 肩膀
  [5, 11], [6, 12],                // 躯干
  [11, 12],                        // 髋部
  [11, 13], [13, 15],              // 左腿
  [12, 14], [14, 16]               // 右腿
]

const drawPose = (ctx, points, skeleton) => {
  if (!points || points.length === 0) return
  
  // 处理嵌套数组格式
  if (points[0] && Array.isArray(points[0]) && !points[0].x) {
    points = points[0]
  }
  
  const width = ctx.canvas.width
  const height = ctx.canvas.height
  
  // 注意：不要清除画布，因为视频帧已经绘制在上面
  // ctx.clearRect(0, 0, width, height)
  
  // 绘制骨骼连接线（参考备份代码）
  const connections = skeleton || skeletonConnections
  if (connections && connections.length > 0) {
    ctx.lineWidth = 3
    ctx.lineCap = 'round'
    
    connections.forEach(([i, j]) => {
      if (points[i] && points[j] && 
          points[i].x !== undefined && points[i].y !== undefined &&
          points[j].x !== undefined && points[j].y !== undefined) {
        
        // 创建渐变效果
        const gradient = ctx.createLinearGradient(
          points[i].x, points[i].y, 
          points[j].x, points[j].y
        )
        gradient.addColorStop(0, keypointColors[i] || '#409eff')
        gradient.addColorStop(1, keypointColors[j] || '#409eff')
        
        ctx.strokeStyle = gradient
        ctx.beginPath()
        ctx.moveTo(points[i].x, points[i].y)
        ctx.lineTo(points[j].x, points[j].y)
        ctx.stroke()
      }
    })
  }
  
  // 绘制关键点（参考备份代码）
  points.forEach((point, index) => {
    if (point && point.x !== undefined && point.y !== undefined) {
      const color = keypointColors[index] || '#67c23a'
      
      // 绘制外圈发光效果
      ctx.beginPath()
      ctx.arc(point.x, point.y, 8, 0, Math.PI * 2)
      ctx.fillStyle = color + '40'  // 添加透明度
      ctx.fill()
      
      // 绘制内圈实心点
      ctx.beginPath()
      ctx.arc(point.x, point.y, 5, 0, Math.PI * 2)
      ctx.fillStyle = color
      ctx.fill()
      
      // 绘制中心白点
      ctx.beginPath()
      ctx.arc(point.x, point.y, 2, 0, Math.PI * 2)
      ctx.fillStyle = '#ffffff'
      ctx.fill()
    }
  })
  
  // 绘制计数和得分（参考备份代码）
  // 添加半透明背景
  ctx.fillStyle = 'rgba(0, 0, 0, 0.5)'
  ctx.fillRect(10, 10, 200, 90)
  
  ctx.font = 'bold 24px Arial'
  ctx.fillStyle = '#00ff00'
  ctx.strokeStyle = '#000000'
  ctx.lineWidth = 3
  ctx.strokeText(`Count: ${currentCount.value}`, 20, 40)
  ctx.fillText(`Count: ${currentCount.value}`, 20, 40)
  
  const score = calculatedScore.value
  ctx.strokeText(`Score: ${score}`, 20, 80)
  ctx.fillText(`Score: ${score}`, 20, 80)
}

const stopExam = async () => {
  isExamRunning.value = false
  examStatus.value = 'paused'
  
  if (examTimer) {
    clearInterval(examTimer)
    examTimer = null
  }
  
  stopCamera(examStream?.value)
  examStream.value = null
  
  try {
    const res = await aiAPI.endExam()
    if (res.code === 200) {
      examResult.value = res.data
      currentCount.value = res.data.current_count || currentCount.value
    }
  } catch (e) {
    console.error('结束考试请求失败', e)
  }
  
  countdown.value = WAIT_TIME
  countdownTimer = setInterval(() => {
    countdown.value--
    if (countdown.value <= 0) {
      clearInterval(countdownTimer)
      autoSubmit()
    }
  }, 1000)
  
  step.value = 5
}

const handleExitExam = () => {
  exitDialogVisible.value = true
}

const confirmExit = async () => {
  exitDialogVisible.value = false
  isExamRunning.value = false
  
  if (examTimer) {
    clearInterval(examTimer)
    examTimer = null
  }
  
  stopCamera(examStream?.value)
  stopCamera(verifyStream)
  examStream.value = null
  verifyStream = null
  
  localStorage.removeItem('student')
  ElMessage.warning('已退出考试')
  window.location.href = '/exam'
}

const confirmSubmit = () => {
  submitDialogVisible.value = true
}

const submitResult = async () => {
  submitDialogVisible.value = false
  
  if (countdownTimer) {
    clearInterval(countdownTimer)
    countdownTimer = null
  }
  
  step.value = 6
  examResult.value = {
    current_count: currentCount.value,
    final_score: calculatedScore.value,
    exam_duration: examTime.value,
    student_id: student.value.id,
    exam_type: examForm.exam_type
  }
  
  ElMessage.success('成绩提交成功')
}

const autoSubmit = async () => {
  ElMessage.info('时间到，自动提交成绩')
  submitResult()
}

const handleLeave = async () => {
  try {
    await ElMessageBox.confirm('离开后将不保存本次考试成绩', '提示', {
      confirmButtonText: '确定离开',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    if (countdownTimer) {
      clearInterval(countdownTimer)
      countdownTimer = null
    }
    
    isExamRunning.value = false
    if (examTimer) clearInterval(examTimer)
    stopCamera(examStream?.value)
    stopCamera(verifyStream)
    examStream.value = null
    verifyStream = null
    
    localStorage.removeItem('student')
    window.location.href = '/exam'
  } catch (e) {}
}

const getEvaluation = async () => {
  if (!examResult.value?.id) {
    ElMessage.warning('请先提交成绩')
    return
  }
  
  evaluating.value = true
  try {
    const res = await evaluateAPI.evaluate({ record_id: examResult.value.id })
    if (res.code === 200) {
      evaluation.value = res.data.evaluation
    }
  } catch (e) {
    ElMessage.error('获取评价失败，请检查Ollama服务')
  }
  evaluating.value = false
}

const resetExam = () => {
  step.value = 1
  student.value = null
  verifyStatus.value = ''
  examForm.exam_type = ''
  examResult.value = null
  evaluation.value = ''
  currentCount.value = 0
  examTime.value = 0
  isExamRunning.value = false
  examStatus.value = 'ready'
  
  if (countdownTimer) {
    clearInterval(countdownTimer)
    countdownTimer = null
  }
  
  startVerify()
}

const formatTime = (seconds) => {
  const m = Math.floor(seconds / 60)
  const s = seconds % 60
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
}

onMounted(() => {
  const savedStudent = localStorage.getItem('student')
  if (savedStudent) {
    try {
      const studentData = JSON.parse(savedStudent)
      if (studentData.id && studentData.student_no && studentData.name) {
        student.value = studentData
        verifyStatus.value = 'success'
        step.value = 2
        return
      }
    } catch (e) {
      console.error('解析保存的学生信息失败:', e)
    }
  }
  startVerify()
})

onUnmounted(() => {
  if (examTimer) clearInterval(examTimer)
  if (countdownTimer) clearInterval(countdownTimer)
  stopCamera(verifyStream)
  stopCamera(examStream?.value)
})
</script>

<style scoped>
.exam-page {
  min-height: 100vh;
  background: linear-gradient(135deg, #fff9f5 0%, #fff5e6 100%);
  padding: 20px;
  position: relative;
  overflow: hidden;
}

.exam-page::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: 
    radial-gradient(ellipse at 20% 80%, rgba(255, 154, 86, 0.08) 0%, transparent 50%),
    radial-gradient(ellipse at 80% 20%, rgba(255, 200, 100, 0.08) 0%, transparent 50%);
  pointer-events: none;
}

.exam-container {
  max-width: 1200px;
  margin: 0 auto;
  position: relative;
  z-index: 1;
}

.exam-card {
  min-height: 600px;
  border-radius: 20px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
  backdrop-filter: blur(10px);
  background: rgba(255, 255, 255, 0.95);
  border: 1px solid rgba(255, 255, 255, 0.2);
}

:deep(.el-card__header) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 20px 20px 0 0;
  padding: 15px 20px;
}

:deep(.el-card__body) {
  padding: 30px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-header h2 {
  margin: 0;
  color: #fff;
  font-size: 24px;
  font-weight: 600;
  text-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);
}

.student-info {
  color: rgba(255, 255, 255, 0.9);
  font-size: 14px;
  background: rgba(255, 255, 255, 0.2);
  padding: 5px 15px;
  border-radius: 20px;
}

:deep(.el-steps) {
  margin-bottom: 40px;
}

:deep(.el-step__title) {
  font-weight: 500;
}

:deep(.el-step__title.is-process) {
  color: #667eea;
}

:deep(.el-step__title.is-finish) {
  color: #67c23a;
}

.step-content {
  padding: 30px;
  background: #fff;
  border-radius: 24px;
  border: 2px solid #ffe8d6;
  box-shadow: 0 10px 40px rgba(255, 154, 86, 0.12);
}

.step-content h3 {
  margin-bottom: 30px;
  color: #2d2d2d;
  font-size: 22px;
  font-weight: 700;
  padding-bottom: 15px;
  border-bottom: 2px dashed #ffe8d6;
}

.exam-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 25px;
  padding: 15px 20px;
  background: linear-gradient(135deg, rgba(102, 126, 234, 0.1) 0%, rgba(118, 75, 162, 0.1) 100%);
  border-radius: 12px;
}

.exam-header h3 {
  margin: 0;
  color: #1a1a2e;
  border: none;
  padding: 0;
}

.camera-container {
  position: relative;
  width: 100%;
  max-width: 500px;
  margin: 0 auto;
  border-radius: 16px;
  overflow: hidden;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.2);
}

.camera-video {
  width: 100%;
  border-radius: 16px;
  transform: scaleX(-1);
  display: block;
}

.camera-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: linear-gradient(135deg, rgba(102, 126, 234, 0.9) 0%, rgba(118, 75, 162, 0.9) 100%);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #fff;
}

:deep(.loading-icon) {
  font-size: 48px;
  margin-bottom: 15px;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.exam-display {
  display: flex;
  gap: 30px;
  margin-top: 20px;
}

.video-container {
  flex: 1;
  position: relative;
  background: #000;
  border-radius: 16px;
  overflow: hidden;
  min-height: 450px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.3);
}

.video-container.has-stream {
  background: #000;
}

.exam-video {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  transform: scaleX(-1);
  z-index: 1;
  display: block;
}

.pose-canvas {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  z-index: 2;
}

.video-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: linear-gradient(135deg, rgba(26, 26, 46, 0.95) 0%, rgba(15, 52, 96, 0.95) 100%);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  z-index: 10;
  color: #fff;
}

.exam-info {
  width: 240px;
  display: flex;
  flex-direction: column;
  gap: 15px;
}

:deep(.el-card) {
  border-radius: 12px;
  border: none;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.1);
}

:deep(.el-card__header) {
  padding: 12px 15px;
  border-bottom: 1px solid #eee;
  font-weight: 600;
  color: #1a1a2e;
}

:deep(.el-card__body) {
  padding: 15px;
}

.count-display,
.timer-display {
  text-align: center;
  padding: 10px;
}

.count-value,
.timer-value {
  font-size: 48px;
  font-weight: bold;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.timer-warning {
  color: #f56c6c !important;
}

.count-label {
  font-size: 16px;
  color: #909399;
  margin-left: 5px;
}

:deep(.el-tag) {
  border-radius: 20px;
  padding: 0 15px;
}

.exam-controls {
  margin-top: 30px;
  text-align: center;
}

:deep(.el-button--danger) {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
  border: none;
  padding: 15px 40px;
  font-size: 16px;
  border-radius: 25px;
  box-shadow: 0 4px 15px rgba(245, 87, 108, 0.4);
}

:deep(.el-button--danger:hover) {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(245, 87, 108, 0.5);
}

.submit-countdown {
  margin: 25px 0;
  text-align: center;
  font-size: 18px;
  padding: 20px;
  background: linear-gradient(135deg, rgba(102, 126, 234, 0.1) 0%, rgba(118, 75, 162, 0.1) 100%);
  border-radius: 12px;
}

.submit-countdown strong {
  color: #f5576c;
  font-size: 28px;
  margin-left: 10px;
}

.submit-actions {
  display: flex;
  gap: 15px;
  justify-content: center;
}

:deep(.el-button--primary) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: none;
  padding: 12px 30px;
  border-radius: 25px;
  box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
}

:deep(.el-button--primary:hover) {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(102, 126, 234, 0.5);
}

.evaluation-card {
  margin-top: 25px;
  padding: 20px;
  background: linear-gradient(135deg, rgba(102, 126, 234, 0.05) 0%, rgba(118, 75, 162, 0.05) 100%);
  border-radius: 12px;
}

.evaluation-text {
  line-height: 2;
  white-space: pre-wrap;
  color: #333;
  font-size: 15px;
}

.exam-type-list {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 20px;
  margin-bottom: 25px;
}

.exam-type-card {
  position: relative;
  padding: 28px 22px;
  border: 2px solid #ffe8d6;
  border-radius: 18px;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  background: #fffaf5;
}

.exam-type-card:hover {
  border-color: #ff9a56;
  transform: translateY(-5px);
  box-shadow: 0 12px 30px rgba(255, 154, 86, 0.2);
}

.exam-type-card.active {
  border-color: #ff6b35;
  background: linear-gradient(135deg, rgba(255, 107, 53, 0.1) 0%, rgba(255, 154, 86, 0.08) 100%);
  box-shadow: 0 8px 25px rgba(255, 107, 53, 0.2);
}

.type-icon {
  font-size: 48px;
  margin-bottom: 15px;
}

.type-info h4 {
  margin: 0 0 8px 0;
  color: #1a1a2e;
  font-size: 18px;
  font-weight: 600;
}

.type-info p {
  margin: 0;
  color: #666;
  font-size: 13px;
}

.type-check {
  position: absolute;
  top: 10px;
  right: 10px;
  width: 26px;
  height: 26px;
  background: linear-gradient(135deg, #ff6b35 0%, #ff9a56 100%);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 14px;
  box-shadow: 0 4px 12px rgba(255, 107, 53, 0.3);
}

.exam-tips {
  margin-bottom: 25px;
}

.start-exam-btn {
  padding: 18px 55px;
  font-size: 18px;
  border-radius: 28px;
  background: linear-gradient(135deg, #ff6b35 0%, #ff9a56 100%);
  border: none;
  box-shadow: 0 8px 25px rgba(255, 107, 53, 0.35);
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 0 auto;
  font-weight: 700;
}

.start-exam-btn:hover:not(:disabled) {
  transform: translateY(-3px);
  box-shadow: 0 12px 35px rgba(255, 107, 53, 0.45);
}

.start-exam-btn:disabled {
  background: #c0c4cc;
  box-shadow: none;
}

.student-info-card {
  background: linear-gradient(135deg, rgba(255, 154, 86, 0.1) 0%, rgba(255, 107, 53, 0.05) 100%);
  border: 2px solid #ff9a56;
  border-radius: 18px;
  padding: 22px;
  margin-bottom: 25px;
}

.student-info-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 15px;
  color: #ff6b35;
  font-size: 16px;
  font-weight: 700;
}

.student-info-content {
  display: flex;
  gap: 40px;
}

.info-row {
  display: flex;
  align-items: center;
}

.info-label {
  color: #666;
  font-size: 14px;
}

.info-value {
  color: #1a1a2e;
  font-size: 15px;
  font-weight: 600;
}

.exam-type-section {
  background: #f5f7fa;
  border-radius: 16px;
  padding: 20px;
  margin-bottom: 25px;
}

.section-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 20px;
  color: #1a1a2e;
  font-size: 16px;
  font-weight: 600;
}

.selected-exam-info {
  display: flex;
  align-items: center;
  gap: 20px;
  margin-top: 20px;
  padding: 15px 20px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.05);
}

.exam-tips-card {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #909399;
  font-size: 14px;
  flex: 1;
}

.exam-action {
  text-align: center;
  margin-top: 20px;
}

.exam-rules {
  margin-top: 25px;
  padding: 20px;
  background: rgba(102, 126, 234, 0.05);
  border-radius: 12px;
  border-left: 4px solid #667eea;
}

.exam-rules h4 {
  margin: 0 0 15px 0;
  color: #1a1a2e;
}

.exam-rules ul {
  margin: 0;
  padding-left: 20px;
}

.exam-rules li {
  margin: 8px 0;
  color: #555;
}

:deep(.el-alert) {
  border-radius: 10px;
}

:deep(.el-result) {
  padding: 30px 0;
}

:deep(.el-descriptions) {
  margin: 20px 0;
}

:deep(.el-descriptions__label),
:deep(.el-descriptions__content) {
  padding: 12px 15px;
}

.verify-result {
  margin-top: 30px;
}

:deep(.el-dialog) {
  border-radius: 16px;
}

:deep(.el-dialog__header) {
  border-bottom: 1px solid #eee;
  padding: 20px;
}

:deep(.el-dialog__title) {
  font-weight: 600;
  color: #1a1a2e;
}

.login-link {
  text-align: center;
  margin-top: 20px;
  color: #909399;
}

.login-link a {
  color: #667eea;
  font-weight: 500;
}

@media (max-width: 900px) {
  .exam-display {
    flex-direction: column;
  }
  
  .exam-info {
    width: 100%;
    flex-direction: row;
    flex-wrap: wrap;
  }
  
  .exam-info > * {
    flex: 1;
    min-width: 150px;
  }
  
  .video-container {
    min-height: 350px;
  }
  
  .exam-card {
    min-height: auto;
  }
}
</style>
