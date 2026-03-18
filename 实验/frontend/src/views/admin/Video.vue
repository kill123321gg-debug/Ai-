<template>
  <div class="video-analysis">
    <el-card>
      <template #header>
        <span>本地视频分析</span>
      </template>
      
      <el-row :gutter="20" class="upload-form">
        <el-col :span="6">
          <div class="form-item-wrapper">
            <span class="form-label">学生</span>
            <el-select v-model="uploadForm.student_id" placeholder="请选择学生" filterable style="width: 100%;">
              <el-option 
                v-for="s in students" 
                :key="s.id" 
                :label="`${s.name} (${s.student_no})`" 
                :value="s.id" 
              />
            </el-select>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="form-item-wrapper">
            <span class="form-label">考试项目</span>
            <el-select v-model="uploadForm.exam_type" placeholder="请选择" style="width: 100%;">
              <el-option label="引体向上" value="pull_up" />
              <el-option label="俯卧撑" value="push_up" />
              <el-option label="仰卧起坐" value="sit_up" />
            </el-select>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="form-item-wrapper">
            <span class="form-label">选择视频</span>
            <el-upload
              ref="uploadRef"
              :action="uploadUrl"
              :data="uploadForm"
              :auto-upload="false"
              :on-success="handleUploadSuccess"
              :on-error="handleUploadError"
              :on-change="handleChange"
              accept="video/mp4"
              :limit="1"
            >
              <el-button type="primary" style="width: 100%;">选择视频</el-button>
            </el-upload>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="form-item-wrapper form-item-btn">
            <el-button type="success" @click="submitUpload" :loading="uploading" style="width: 100%;">
              开始分析
            </el-button>
          </div>
        </el-col>
      </el-row>

      <el-progress 
        v-if="progress > 0" 
        :percentage="progress" 
        :status="progressStatus"
        style="margin: 20px 0;"
      />
      
      <div v-if="currentResult" class="result-info">
        <el-descriptions title="分析结果" :column="3" border>
          <el-descriptions-item label="动作计数">
            {{ currentResult.current_count || currentResult.final_count }}
          </el-descriptions-item>
          <el-descriptions-item label="得分">
            {{ currentResult.score }}
          </el-descriptions-item>
          <el-descriptions-item label="状态">
            <el-tag :type="currentResult.status === 'completed' ? 'success' : 'warning'">
              {{ currentResult.status === 'completed' ? '完成' : '处理中' }}
            </el-tag>
          </el-descriptions-item>
        </el-descriptions>
      </div>
    </el-card>

    <el-card style="margin-top: 20px;">
      <template #header>
        <span>分析记录</span>
      </template>
      
      <el-table :data="videoRecords" border v-loading="loading">
        <el-table-column prop="student_name" label="学生" width="100" />
        <el-table-column prop="exam_type" label="项目" width="100">
          <template #default="{ row }">
            {{ examTypeMap[row.exam_type] }}
          </template>
        </el-table-column>
        <el-table-column prop="raw_count" label="计数" width="80" />
        <el-table-column prop="final_score" label="得分" width="80" />
        <el-table-column prop="video_path" label="视频">
          <template #default="{ row }">
            <el-link v-if="row.video_path" :href="row.video_path" target="_blank">
              查看视频
            </el-link>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'completed' ? 'success' : 'info'">
              {{ row.status === 'completed' ? '已完成' : '待处理' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180" />
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { studentAPI, videoAPI } from '../../api'

const uploadUrl = '/api/video/upload'
const loading = ref(false)
const uploading = ref(false)
const uploadRef = ref(null)
const students = ref([])
const videoRecords = ref([])
const progress = ref(0)
const currentTaskId = ref(null)

const uploadForm = reactive({
  student_id: '',
  exam_type: 'push_up'
})

const currentResult = ref(null)

const examTypeMap = {
  pull_up: '引体向上',
  push_up: '俯卧撑',
  sit_up: '仰卧起坐'
}

const progressStatus = computed(() => {
  if (progress.value === 100) return 'success'
  return undefined
})

const loadStudents = async () => {
  try {
    const res = await studentAPI.list({ page_size: 100 })
    if (res.code === 200) {
      students.value = res.data.list
    }
  } catch (e) {}
}

const loadVideoRecords = async () => {
  loading.value = true
  try {
    const res = await videoAPI.list()
    if (res.code === 200) {
      videoRecords.value = res.data
    }
  } catch (e) {
    ElMessage.error('加载失败')
  }
  loading.value = false
}

const handleChange = (file) => {
  if (file.status === 'ready') {
    ElMessage.info('视频已选择，点击"开始分析"按钮上传')
  }
}

const submitUpload = async () => {
  if (!uploadForm.student_id) {
    ElMessage.warning('请选择学生')
    return
  }
  if (!uploadForm.exam_type) {
    ElMessage.warning('请选择考试项目')
    return
  }
  
  uploading.value = true
  progress.value = 0
  currentResult.value = null
  
  uploadRef.value.submit()
}

const handleUploadSuccess = async (response) => {
  if (response.code === 200) {
    ElMessage.success('视频上传成功，开始分析')
    currentTaskId.value = response.data.task_id
    pollTaskStatus()
  } else {
    ElMessage.error(response.message || '上传失败')
    uploading.value = false
  }
}

const handleUploadError = () => {
  ElMessage.error('上传失败')
  uploading.value = false
}

const pollTaskStatus = async () => {
  if (!currentTaskId.value) return
  
  try {
    const res = await videoAPI.status(currentTaskId.value)
    if (res.code === 200) {
      progress.value = res.data.progress
      currentResult.value = res.data
      
      if (res.data.status === 'completed') {
        ElMessage.success('分析完成')
        uploading.value = false
        loadVideoRecords()
      } else if (res.data.status === 'failed') {
        ElMessage.error('分析失败: ' + (res.data.error || '未知错误'))
        uploading.value = false
      } else {
        setTimeout(pollTaskStatus, 1000)
      }
    }
  } catch (e) {
    ElMessage.error('获取状态失败')
    uploading.value = false
  }
}

onMounted(() => {
  loadStudents()
  loadVideoRecords()
})
</script>

<style scoped>
.upload-form {
  margin-bottom: 20px;
}

.form-item-wrapper {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.form-label {
  font-size: 14px;
  color: #606266;
  font-weight: 500;
}

.form-item-btn {
  justify-content: flex-end;
}

.result-info {
  margin-top: 20px;
}
</style>
