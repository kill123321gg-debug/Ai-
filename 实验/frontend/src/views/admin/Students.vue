<template>
  <div class="students">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>学生管理</span>
          <div>
            <el-button type="primary" @click="handleAdd">添加学生</el-button>
            <el-button @click="handleBatchImport">批量导入</el-button>
          </div>
        </div>
      </template>
      
      <el-form :inline="true" :model="searchForm" class="search-form">
        <el-form-item label="关键词">
          <el-input v-model="searchForm.keyword" placeholder="姓名/学号" clearable style="width: 150px;" />
        </el-form-item>
        <el-form-item label="班级">
          <el-select v-model="searchForm.class_name" placeholder="请选择" clearable style="width: 150px;">
            <el-option v-for="cls in classes" :key="cls" :label="cls" :value="cls" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="loadStudents">搜索</el-button>
          <el-button @click="resetSearch">重置</el-button>
        </el-form-item>
      </el-form>

      <el-table :data="students" border v-loading="loading">
        <el-table-column prop="student_no" label="学号" width="120" />
        <el-table-column prop="name" label="姓名" width="100" />
        <el-table-column prop="class_name" label="班级" width="120" />
        <el-table-column prop="gender" label="性别" width="60" />
        <el-table-column label="人脸照片" width="100">
          <template #default="{ row }">
            <el-image 
              v-if="row.face_image_path" 
              :src="row.face_image_path" 
              style="width: 50px; height: 50px; object-fit: cover;"
              fit="cover"
            />
            <span v-else style="color: #909399;">未注册</span>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180" />
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="handleEdit(row)">编辑</el-button>
            <el-button size="small" type="success" @click="handleRegisterFace(row)">录入人脸</el-button>
            <el-button size="small" type="danger" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        style="margin-top: 20px; text-align: right;"
        v-model:current-page="pagination.page"
        :page-size="pagination.pageSize"
        :total="pagination.total"
        @current-change="loadStudents"
        layout="total, prev, pager, next"
      />
    </el-card>

    <!-- 添加/编辑对话框 -->
    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="500px">
      <el-form :model="form" :rules="rules" ref="formRef" label-width="80px">
        <el-form-item label="学号" prop="student_no">
          <el-input v-model="form.student_no" :disabled="dialogType === 'edit'" />
        </el-form-item>
        <el-form-item label="姓名" prop="name">
          <el-input v-model="form.name" />
        </el-form-item>
        <el-form-item label="班级">
          <el-input v-model="form.class_name" />
        </el-form-item>
        <el-form-item label="性别">
          <el-select v-model="form.gender">
            <el-option label="男" value="男" />
            <el-option label="女" value="女" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>

    <!-- 人脸录入对话框 -->
    <el-dialog v-model="faceDialogVisible" title="人脸录入" width="600px">
      <div class="face-capture">
        <video ref="videoRef" autoplay playsinline class="face-video"></video>
        <canvas ref="canvasRef" style="display: none;"></canvas>
      </div>
      <template #footer>
        <el-button @click="faceDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="captureFace">拍照录入</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, onUnmounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { studentAPI } from '../../api'

const loading = ref(false)
const students = ref([])
const classes = ref([])
const dialogVisible = ref(false)
const faceDialogVisible = ref(false)
const dialogType = ref('add')
const currentStudent = ref(null)
const videoRef = ref(null)
const canvasRef = ref(null)
let videoStream = null

const searchForm = reactive({
  keyword: '',
  class_name: ''
})

const pagination = reactive({
  page: 1,
  pageSize: 10,
  total: 0
})

const form = reactive({
  student_no: '',
  name: '',
  class_name: '',
  gender: ''
})

const rules = {
  student_no: [{ required: true, message: '请输入学号', trigger: 'blur' }],
  name: [{ required: true, message: '请输入姓名', trigger: 'blur' }]
}

const dialogTitle = computed(() => dialogType.value === 'add' ? '添加学生' : '编辑学生')

const loadStudents = async () => {
  loading.value = true
  try {
    const res = await studentAPI.list({
      page: pagination.page,
      page_size: pagination.pageSize,
      ...searchForm
    })
    if (res.code === 200) {
      students.value = res.data.list
      pagination.total = res.data.total
    }
  } catch (e) {
    ElMessage.error('加载失败')
  }
  loading.value = false
}

const loadClasses = async () => {
  try {
    const res = await studentAPI.getClasses()
    if (res.code === 200) {
      classes.value = res.data || []
    }
  } catch (e) {}
}

const resetSearch = () => {
  searchForm.keyword = ''
  searchForm.class_name = ''
  pagination.page = 1
  loadStudents()
}

const handleAdd = () => {
  dialogType.value = 'add'
  Object.assign(form, { student_no: '', name: '', class_name: '', gender: '' })
  dialogVisible.value = true
}

const handleEdit = (row) => {
  dialogType.value = 'edit'
  Object.assign(form, row)
  dialogVisible.value = true
}

const handleSubmit = async () => {
  try {
    let res
    if (dialogType.value === 'add') {
      res = await studentAPI.create(form)
    } else {
      res = await studentAPI.update(form.id, form)
    }
    if (res.code === 200) {
      ElMessage.success('操作成功')
      dialogVisible.value = false
      loadStudents()
    } else {
      ElMessage.error(res.message)
    }
  } catch (e) {
    ElMessage.error('操作失败')
  }
}

const handleDelete = async (row) => {
  try {
    await ElMessageBox.confirm('确定要删除该学生吗?', '提示', { type: 'warning' })
    const res = await studentAPI.delete(row.id)
    if (res.code === 200) {
      ElMessage.success('删除成功')
      loadStudents()
    }
  } catch (e) {}
}

const handleRegisterFace = async (row) => {
  currentStudent.value = row
  faceDialogVisible.value = true
  setTimeout(initCamera, 500)
}

const initCamera = async () => {
  try {
    videoStream = await navigator.mediaDevices.getUserMedia({ 
      video: { width: 640, height: 480 } 
    })
    if (videoRef.value) {
      videoRef.value.srcObject = videoStream
    }
  } catch (e) {
    ElMessage.error('无法访问摄像头')
  }
}

const captureFace = async () => {
  if (!videoRef.value || !canvasRef.value) return
  
  const canvas = canvasRef.value
  canvas.width = videoRef.value.videoWidth
  canvas.height = videoRef.value.videoHeight
  canvas.getContext('2d').drawImage(videoRef.value, 0, 0)
  const image = canvas.toDataURL('image/jpeg').split(',')[1]
  
  try {
    const res = await studentAPI.registerFace({
      student_id: currentStudent.value.id,
      image
    })
    if (res.code === 200) {
      ElMessage.success('人脸录入成功')
      faceDialogVisible.value = false
      if (videoStream) {
        videoStream.getTracks().forEach(t => t.stop())
      }
      loadStudents()
    } else {
      ElMessage.error(res.message)
    }
  } catch (e) {
    ElMessage.error('人脸录入失败')
  }
}

const handleBatchImport = () => {
  ElMessage.info('批量导入功能开发中')
}

onMounted(() => {
  loadStudents()
  loadClasses()
})

onUnmounted(() => {
  if (videoStream) {
    videoStream.getTracks().forEach(t => t.stop())
  }
})
</script>

<style scoped>
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.search-form {
  margin-bottom: 20px;
}

.face-capture {
  text-align: center;
}

.face-video {
  width: 100%;
  max-width: 400px;
  border: 1px solid #ddd;
  border-radius: 8px;
}
</style>
