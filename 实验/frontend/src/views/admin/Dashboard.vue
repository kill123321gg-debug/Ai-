<template>
  <div class="dashboard">
    <el-row :gutter="20">
      <el-col :span="6">
        <el-card shadow="hover">
          <div class="stat-card">
            <div class="stat-icon" style="background: #409eff;">
              <el-icon><User /></el-icon>
            </div>
            <div class="stat-content">
              <div class="stat-value">{{ stats.total_students }}</div>
              <div class="stat-label">考试总人数</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover">
          <div class="stat-card">
            <div class="stat-icon" style="background: #67c23a;">
              <el-icon><Document /></el-icon>
            </div>
            <div class="stat-content">
              <div class="stat-value">{{ stats.total_exams }}</div>
              <div class="stat-label">考试总次数</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover">
          <div class="stat-card">
            <div class="stat-icon" style="background: #e6a23c;">
              <el-icon><TrendCharts /></el-icon>
            </div>
            <div class="stat-content">
              <div class="stat-value">{{ stats.type_stats?.pull_up?.avg_count || 0 }}</div>
              <div class="stat-label">引体向上平均</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover">
          <div class="stat-card">
            <div class="stat-icon" style="background: #f56c6c;">
              <el-icon><Aim /></el-icon>
            </div>
            <div class="stat-content">
              <div class="stat-value">{{ stats.type_stats?.push_up?.avg_count || 0 }}</div>
              <div class="stat-label">俯卧撑平均</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="12">
        <el-card>
          <template #header>
            <span>近期考试趋势</span>
          </template>
          <div ref="trendChart" style="height: 300px;"></div>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card>
          <template #header>
            <span>项目完成情况</span>
          </template>
          <div ref="pieChart" style="height: 300px;"></div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="24">
        <el-card>
          <template #header>
            <span>各项目统计</span>
          </template>
          <el-table :data="examTypeData" border>
            <el-table-column prop="type" label="考试项目" />
            <el-table-column prop="total" label="考试次数" />
            <el-table-column prop="avg_count" label="平均计数" />
            <el-table-column prop="max_count" label="最高计数" />
            <el-table-column prop="min_count" label="最低计数" />
          </el-table>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, computed, nextTick } from 'vue'
import { User, Document, TrendCharts, Aim } from '@element-plus/icons-vue'
import * as echarts from 'echarts'
import { examAPI } from '../../api'

const stats = reactive({
  total_students: 0,
  total_exams: 0,
  type_stats: {},
  daily_stats: []
})

const trendChart = ref(null)
const pieChart = ref(null)

const examTypeData = computed(() => {
  const typeMap = {
    pull_up: '引体向上',
    push_up: '俯卧撑',
    sit_up: '仰卧起坐'
  }
  return Object.entries(stats.type_stats).map(([type, data]) => ({
    type: typeMap[type] || type,
    ...data
  }))
})

const loadStats = async () => {
  try {
    const res = await examAPI.statistics()
    if (res.code === 200) {
      Object.assign(stats, res.data)
      renderCharts()
    }
  } catch (e) {
    console.error('加载统计数据失败', e)
  }
}

const renderCharts = () => {
  try {
    if (trendChart.value && trendChart.value.clientWidth > 0) {
      const trendInstance = echarts.getInstanceByDom(trendChart.value) || echarts.init(trendChart.value)
      trendInstance.setOption({
        tooltip: { trigger: 'axis' },
        xAxis: { 
          type: 'category', 
          data: stats.daily_stats?.map(d => d.date) || [] 
        },
        yAxis: { type: 'value' },
        series: [{
          type: 'line',
          data: stats.daily_stats?.map(d => d.count) || [],
          smooth: true,
          areaStyle: {
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: 'rgba(64, 158, 255, 0.3)' },
              { offset: 1, color: 'rgba(64, 158, 255, 0.05)' }
            ])
          }
        }]
      })
    }
  
    if (pieChart.value && pieChart.value.clientWidth > 0) {
      const pieInstance = echarts.getInstanceByDom(pieChart.value) || echarts.init(pieChart.value)
      const typeData = Object.entries(stats.type_stats).map(([type, data]) => ({
        name: type === 'pull_up' ? '引体向上' : type === 'push_up' ? '俯卧撑' : '仰卧起坐',
        value: data.total || 0
      }))
      pieInstance.setOption({
        tooltip: { trigger: 'item' },
        series: [{
          type: 'pie',
          radius: ['40%', '70%'],
          data: typeData,
          emphasis: {
            itemStyle: {
              shadowBlur: 10,
              shadowOffsetX: 0,
              shadowColor: 'rgba(0, 0, 0, 0.5)'
            }
          }
        }]
      })
    }
  } catch (e) {
    console.error('图表渲染失败', e)
  }
}

onMounted(() => {
  nextTick(() => {
    loadStats()
  })
  window.addEventListener('resize', () => {
    if (trendChart.value) {
      echarts.getInstanceByDom(trendChart.value)?.resize()
    }
    if (pieChart.value) {
      echarts.getInstanceByDom(pieChart.value)?.resize()
    }
  })
})
</script>

<style scoped>
.stat-card {
  display: flex;
  align-items: center;
  gap: 20px;
  padding: 20px;
  transition: transform 0.3s, box-shadow 0.3s;
}

.stat-card:hover {
  transform: translateY(-5px);
}

.stat-icon {
  width: 70px;
  height: 70px;
  border-radius: 16px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 28px;
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
}

.stat-content {
  flex: 1;
}

.stat-value {
  font-size: 32px;
  font-weight: bold;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.stat-label {
  font-size: 15px;
  color: #909399;
  margin-top: 5px;
  font-weight: 500;
}

:deep(.el-row) {
  margin-bottom: 20px;
}

:deep(.el-card__header) {
  padding: 15px 20px;
  border-bottom: 1px solid #eee;
  font-weight: 600;
}

:deep(.chart-container) {
  padding: 15px;
}
</style>
