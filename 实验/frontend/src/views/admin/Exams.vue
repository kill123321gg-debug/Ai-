<template>
  <div class="exams">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>考试记录</span>
          <div>
            <el-button @click="handleBatchManual">批量人工评分</el-button>
            <el-button @click="handleExport">导出记录</el-button>
          </div>
        </div>
      </template>
      
      <el-form :inline="true" :model="searchForm" class="search-form">
        <el-form-item label="考试项目">
          <el-select v-model="searchForm.exam_type" placeholder="请选择" clearable style="width: 120px;">
            <el-option label="引体向上" value="pull_up" />
            <el-option label="俯卧撑" value="push_up" />
            <el-option label="仰卧起坐" value="sit_up" />
          </el-select>
        </el-form-item>
        <el-form-item label="评分类型">
          <el-select v-model="searchForm.score_type" placeholder="请选择" clearable style="width: 120px;">
            <el-option label="AI评分" value="ai" />
            <el-option label="人工评分" value="manual" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="searchForm.status" placeholder="请选择" clearable style="width: 120px;">
            <el-option label="待评价" value="completed" />
            <el-option label="已评价" value="evaluated" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="loadRecords">搜索</el-button>
          <el-button @click="resetSearch">重置</el-button>
        </el-form-item>
      </el-form>

      <el-table :data="records" border v-loading="loading" @selection-change="handleSelectionChange">
        <el-table-column type="selection" width="50" />
        <el-table-column prop="student_name" label="学生" width="100" />
        <el-table-column prop="student_no" label="学号" width="120" />
        <el-table-column prop="exam_type" label="项目" width="100">
          <template #default="{ row }">
            {{ examTypeMap[row.exam_type] }}
          </template>
        </el-table-column>
        <el-table-column label="计数" width="150">
          <template #default="{ row }">
            <span v-if="row.score_type === 'ai'">{{ row.raw_count }}</span>
            <span v-else>
              <span style="text-decoration: line-through; color: #909399;">{{ row.raw_count }}</span>
              <el-icon style="margin: 0 5px;"><ArrowRight /></el-icon>
              <span style="color: #67c23a; font-weight: bold;">{{ row.manual_count }}</span>
            </span>
          </template>
        </el-table-column>
        <el-table-column label="得分" width="120">
          <template #default="{ row }">
            <el-tag :type="row.score_type === 'manual' ? 'warning' : 'success'">
              {{ row.final_score }}
            </el-tag>
            <span v-if="row.score_type === 'manual'" style="margin-left: 5px; font-size: 12px;">(人工)</span>
          </template>
        </el-table-column>
        <el-table-column prop="exam_duration" label="时长(秒)" width="100" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'evaluated' ? 'success' : 'info'">
              {{ row.status === 'evaluated' ? '已评价' : '待评价' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="exam_date" label="考试时间" width="180" />
        <el-table-column label="操作" width="280" fixed="right">
          <template #default="{ row }">
            <el-button 
              size="small" 
              type="primary" 
              @click="handleEvaluate(row)"
            >
              AI评价
            </el-button>
            <el-button 
              size="small" 
              type="warning" 
              @click="handleManualEdit(row)"
            >
              人工评分
            </el-button>
            <el-button size="small" @click="handleView(row)">查看</el-button>
            <el-button size="small" type="danger" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        style="margin-top: 20px; text-align: right;"
        v-model:current-page="pagination.page"
        :page-size="pagination.pageSize"
        :total="pagination.total"
        @current-change="loadRecords"
        layout="total, prev, pager, next"
      />
    </el-card>

    <!-- 评价查看对话框 -->
    <el-dialog v-model="evalDialogVisible" title="考试详情" width="700px">
      <div class="evaluation-content">
        <div class="eval-header">
          <span class="student-name">{{ currentRecord?.student_name }}</span>
          <span class="exam-type">{{ examTypeMap[currentRecord?.exam_type] }}</span>
        </div>
        <el-divider />
        <div class="eval-stats">
          <div class="stat-item">
            <div class="stat-label">AI计数</div>
            <div class="stat-value">{{ currentRecord?.raw_count || 0 }}</div>
          </div>
          <div class="stat-item" v-if="currentRecord?.manual_count">
            <div class="stat-label">人工计数</div>
            <div class="stat-value" style="color: #67c23a;">{{ currentRecord?.manual_count }}</div>
          </div>
          <div class="stat-item">
            <div class="stat-label">最终得分</div>
            <div class="stat-value">
              <el-tag :type="currentRecord?.score_type === 'manual' ? 'warning' : 'success'">
                {{ currentRecord?.final_score || 0 }}
              </el-tag>
            </div>
          </div>
          <div class="stat-item">
            <div class="stat-label">评分类型</div>
            <div class="stat-value">
              <el-tag :type="currentRecord?.score_type === 'manual' ? 'warning' : 'info'">
                {{ currentRecord?.score_type === 'manual' ? '人工评分' : 'AI评分' }}
              </el-tag>
            </div>
          </div>
          <div class="stat-item">
            <div class="stat-label">考试时长</div>
            <div class="stat-value">{{ currentRecord?.exam_duration || 0 }}秒</div>
          </div>
          <div class="stat-item" v-if="currentRecord?.evaluator">
            <div class="stat-label">评分人</div>
            <div class="stat-value">{{ currentRecord?.evaluator }}</div>
          </div>
        </div>
        
        <el-divider content-position="left">AI评价</el-divider>
        <div class="eval-text" v-if="currentRecord?.ollama_evaluation">
          <p>{{ currentRecord.ollama_evaluation }}</p>
        </div>
        <el-empty v-else description="暂无AI评价" :image-size="60" />
        
        <el-divider content-position="left">人工评价</el-divider>
        <div class="eval-text" v-if="currentRecord?.manual_evaluation">
          <p>{{ currentRecord.manual_evaluation }}</p>
        </div>
        <el-empty v-else description="暂无人工评价" :image-size="60" />
      </div>
      <template #footer>
        <el-button @click="evalDialogVisible = false">关闭</el-button>
        <el-button type="primary" @click="handleEvaluate(currentRecord)">生成AI评价</el-button>
        <el-button type="warning" @click="handleManualEdit(currentRecord)">人工评分</el-button>
      </template>
    </el-dialog>

    <!-- 人工评分对话框 -->
    <el-dialog v-model="manualDialogVisible" title="人工评分" width="500px">
      <el-form :model="manualForm" label-width="100px">
        <el-form-item label="学生">
          <span>{{ manualForm.student_name }}</span>
        </el-form-item>
        <el-form-item label="考试项目">
          <span>{{ examTypeMap[manualForm.exam_type] }}</span>
        </el-form-item>
        <el-form-item label="AI计数">
          <span>{{ manualForm.raw_count }}</span>
        </el-form-item>
        <el-form-item label="人工计数">
          <el-input-number v-model="manualForm.manual_count" :min="0" :max="100" />
        </el-form-item>
        <el-form-item label="人工得分">
          <el-input-number v-model="manualForm.manual_score" :min="0" :max="100" />
        </el-form-item>
        <el-form-item label="人工评价">
          <el-input v-model="manualForm.manual_evaluation" type="textarea" :rows="4" placeholder="请输入人工评价" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="manualDialogVisible = false">取消</el-button>
        <el-button type="warning" @click="submitManualEvaluate">保存</el-button>
      </template>
    </el-dialog>

    <!-- 批量人工评分对话框 -->
    <el-dialog v-model="batchDialogVisible" title="批量人工评分" width="600px">
      <div style="margin-bottom: 15px;">
        <el-alert title="已选择 " :description="`${selectedRecords.length} 条记录`" type="info" :closable="false" />
      </div>
      <el-form :model="batchForm" label-width="100px">
        <el-form-item label="批量计数">
          <el-input-number v-model="batchForm.manual_count" :min="0" :max="100" placeholder="统一设置计数" />
        </el-form-item>
        <el-form-item label="批量得分">
          <el-input-number v-model="batchForm.manual_score" :min="0" :max="100" placeholder="统一设置得分" />
        </el-form-item>
        <el-form-item label="批量评价">
          <el-input v-model="batchForm.manual_evaluation" type="textarea" :rows="3" placeholder="统一设置评价" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="batchDialogVisible = false">取消</el-button>
        <el-button type="warning" @click="submitBatchManual">确认批量修改</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ArrowRight } from '@element-plus/icons-vue'
import { examAPI, evaluateAPI } from '../../api'

const loading = ref(false)
const records = ref([])
const selectedRecords = ref([])
const evalDialogVisible = ref(false)
const manualDialogVisible = ref(false)
const batchDialogVisible = ref(false)
const currentRecord = ref(null)

const examTypeMap = {
  pull_up: '引体向上',
  push_up: '俯卧撑',
  sit_up: '仰卧起坐'
}

const searchForm = reactive({
  exam_type: '',
  score_type: '',
  status: ''
})

const pagination = reactive({
  page: 1,
  pageSize: 10,
  total: 0
})

const manualForm = reactive({
  record_id: null,
  student_name: '',
  exam_type: '',
  raw_count: 0,
  manual_count: null,
  manual_score: null,
  manual_evaluation: ''
})

const batchForm = reactive({
  manual_count: null,
  manual_score: null,
  manual_evaluation: ''
})

const loadRecords = async () => {
  loading.value = true
  try {
    const res = await examAPI.list({
      page: pagination.page,
      page_size: pagination.pageSize,
      ...searchForm
    })
    if (res.code === 200) {
      records.value = res.data.list
      pagination.total = res.data.total
    }
  } catch (e) {
    ElMessage.error('加载失败')
  }
  loading.value = false
}

const resetSearch = () => {
  searchForm.exam_type = ''
  searchForm.score_type = ''
  searchForm.status = ''
  pagination.page = 1
  loadRecords()
}

const handleEvaluate = async (row) => {
  try {
    const res = await evaluateAPI.evaluate({ record_id: row.id })
    if (res.code === 200) {
      ElMessage.success('AI评价生成成功')
      loadRecords()
      if (row.id === currentRecord.value?.id) {
        currentRecord.value.ollama_evaluation = res.data.evaluation
        currentRecord.value.status = 'evaluated'
      }
    } else {
      ElMessage.error(res.message || '评价生成失败')
    }
  } catch (e) {
    ElMessage.error('评价生成失败，请检查Ollama服务')
  }
}

const handleManualEdit = (row) => {
  currentRecord.value = row
  manualForm.record_id = row.id
  manualForm.student_name = row.student_name
  manualForm.exam_type = row.exam_type
  manualForm.raw_count = row.raw_count
  manualForm.manual_count = row.manual_count || null
  manualForm.manual_score = row.manual_score || null
  manualForm.manual_evaluation = row.manual_evaluation || ''
  manualDialogVisible.value = true
}

const submitManualEvaluate = async () => {
  try {
    const res = await evaluateAPI.manual({
      record_id: manualForm.record_id,
      manual_count: manualForm.manual_count,
      manual_score: manualForm.manual_score,
      manual_evaluation: manualForm.manual_evaluation
    })
    if (res.code === 200) {
      ElMessage.success('人工评分保存成功')
      manualDialogVisible.value = false
      loadRecords()
      evalDialogVisible.value = false
    } else {
      ElMessage.error(res.message || '保存失败')
    }
  } catch (e) {
    ElMessage.error('保存失败')
  }
}

const handleSelectionChange = (selection) => {
  selectedRecords.value = selection
}

const handleBatchManual = () => {
  if (selectedRecords.value.length === 0) {
    ElMessage.warning('请先选择要修改的记录')
    return
  }
  batchForm.manual_count = null
  batchForm.manual_score = null
  batchForm.manual_evaluation = ''
  batchDialogVisible.value = true
}

const submitBatchManual = async () => {
  if (!batchForm.manual_count && !batchForm.manual_score && !batchForm.manual_evaluation) {
    ElMessage.warning('请至少填写一项修改内容')
    return
  }
  
  try {
    const records = selectedRecords.value.map(r => ({
      record_id: r.id,
      manual_count: batchForm.manual_count,
      manual_score: batchForm.manual_score,
      manual_evaluation: batchForm.manual_evaluation
    }))
    
    const res = await evaluateAPI.batchManual({ records })
    if (res.code === 200) {
      ElMessage.success(res.message || '批量修改成功')
      batchDialogVisible.value = false
      loadRecords()
    } else {
      ElMessage.error(res.message || '批量修改失败')
    }
  } catch (e) {
    ElMessage.error('批量修改失败')
  }
}

const handleView = (row) => {
  currentRecord.value = row
  evalDialogVisible.value = true
}

const handleDelete = async (row) => {
  try {
    await ElMessageBox.confirm('确定要删除该记录吗?', '提示', { type: 'warning' })
    const res = await examAPI.delete(row.id)
    if (res.code === 200) {
      ElMessage.success('删除成功')
      loadRecords()
    }
  } catch (e) {}
}

const handleExport = async () => {
  try {
    const res = await examAPI.export({ exam_type: searchForm.exam_type })
    if (res.code === 200) {
      ElMessage.success('导出成功')
      console.log('导出数据:', res.data)
    }
  } catch (e) {
    ElMessage.error('导出失败')
  }
}

onMounted(() => {
  loadRecords()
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

.evaluation-content {
  padding: 10px;
}

.eval-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.student-name {
  font-size: 18px;
  font-weight: bold;
}

.exam-type {
  color: #409eff;
}

.eval-stats {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 15px;
  margin: 20px 0;
}

.stat-item {
  text-align: center;
  padding: 10px;
  background: #f5f7fa;
  border-radius: 4px;
}

.stat-label {
  font-size: 12px;
  color: #909399;
  margin-bottom: 5px;
}

.stat-value {
  font-size: 18px;
  font-weight: bold;
  color: #303133;
}

.eval-text {
  padding: 15px;
  background: #f5f7fa;
  border-radius: 4px;
  line-height: 1.8;
}

.eval-text h4 {
  margin: 0 0 10px 0;
  color: #409eff;
}

.eval-text p {
  margin: 0;
  white-space: pre-wrap;
}
</style>
