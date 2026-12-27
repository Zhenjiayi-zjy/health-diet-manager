<template>
  <div class="stat-page">
    <!-- 顶部工具栏 -->
    <el-card shadow="never" class="toolbar">
      <div class="toolbar-inner">
        <el-date-picker
          v-model="selectDate"
          type="date"
          placeholder="选择统计日期"
          format="YYYY-MM-DD"
          value-format="YYYY-MM-DD"
          :disabled-date="disableFuture"
          @change="loadStat"
        />
        <el-button :loading="loading" @click="loadStat">刷新</el-button>
      </div>
    </el-card>
    <!-- 数据卡片 -->
    <div class="card-row">
      <el-card shadow="never" class="stat-card">
        <div class="label">当日总摄入热量</div>
        <div class="value">{{ stat.totalCalorie }} kcal</div>
      </el-card>
      <el-card shadow="never" class="stat-card">
        <div class="label">目标热量</div>
        <div class="value">{{ stat.targetCalorie }} kcal</div>
      </el-card>
      <el-card shadow="never" class="stat-card">
        <div class="label">差值</div>
        <div class="value" :class="diff.type">{{ diffText(diff) }}</div>
      </el-card>
    </div>
    <!-- 餐次分布 -->
    <el-card shadow="never" class="meal-card">
      <template #header><span>餐次分布</span></template>
      <div class="meal-row">
        <div v-for="m in MEALS" :key="m" class="meal-item">
          <span class="meal-name">{{ m }}</span>
          <span class="meal-value">{{ stat.mealSummary[m] || 0 }} kcal</span>
        </div>
      </div>
    </el-card>
    <el-row :gutter="16">
      <el-col :xs="24" :md="12">
        <el-card shadow="never" v-loading="loading">
          <template #header><span>热量分布</span></template>
          <el-empty
            v-if="!loading && stat.list.length === 0"
            description="当日暂无饮食记录"
          />
          <div v-else ref="chartRef" class="chart"></div>
        </el-card>
      </el-col>
      <el-col :xs="24" :md="12">
        <el-card shadow="never">
          <template #header><span>饮食明细</span></template>
          <el-table :data="stat.list" stripe empty-text="暂无记录" size="small">
            <el-table-column prop="foodName" label="食物" min-width="90" />
            <el-table-column label="餐次" width="70">
              <template #default="{ row }">{{ row.mealType || '—' }}</template>
            </el-table-column>
            <el-table-column prop="amount" label="分量(g)" width="85" />
            <el-table-column prop="calorie" label="热量(kcal)" width="100" />
            <el-table-column label="占比" width="75">
              <template #default="{ row }">
                {{ calcPercent(row.calorie, stat.totalCalorie) }}%
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>
    <TabBar />
  </div>
</template>
<script setup>
import { ref, reactive, computed, onMounted, onBeforeUnmount, nextTick } from 'vue'
import * as echarts from 'echarts'
import { ElMessage } from 'element-plus'
import request from '@/utils/request'
import { todayStr } from '@/utils/date'
import { calcDiff, diffText, calcPercent } from '@/utils/calorie'
import TabBar from '@/components/TabBar.vue'
const MEALS = ['早餐', '午餐', '晚餐', '加餐']

const chartRef = ref(null)
let chart = null
const loading = ref(false)
const selectDate = ref(todayStr())
const stat = reactive({
  totalCalorie: 0,
  targetCalorie: 2000,
  mealSummary: {},
  list: []
})
const diff = computed(() => calcDiff(stat.totalCalorie, stat.targetCalorie))
// 不能选未来日期
const disableFuture = (d) => d.getTime() > Date.now()

// 加载统计数据（拦截器已解包，返回的就是后端 data 对象）
const loadStat = async () => {
  if (!selectDate.value) return
  loading.value = true
  try {
    const data = await request.get('/diet/stat', {
      params: { date: selectDate.value }
    })
    stat.totalCalorie = Number(data?.totalCalorie) || 0
    stat.targetCalorie = Number(data?.targetCalorie) || 2000
    stat.mealSummary = data?.mealSummary || {}
    stat.list = Array.isArray(data?.list) ? data.list : []
  } catch (err) {
    // 401 由 request.js 拦截器统一处理，不重复弹窗
    if (err?.response?.status !== 401) {
      ElMessage.error('获取统计数据失败：' + (err?.message || '网络异常'))
    }
    console.error('获取统计数据失败：', err)
    stat.totalCalorie = 0
    stat.mealSummary = {}
    stat.list = []
  } finally {
    loading.value = false
  }
  // 等待DOM渲染完成，再初始化图表
  await nextTick()
  renderChart()
}

// 渲染饼图
const renderChart = () => {
  // 销毁旧实例，避免多实例冲突
  if (chart) {
    chart.dispose()
    chart = null
  }
  if (!chartRef.value || stat.list.length === 0) return
  chart = echarts.init(chartRef.value)
  chart.setOption({
    tooltip: {
      trigger: 'item',
      formatter: '{b}<br/>{c} kcal（{d}%）'
    },
    legend: { bottom: 0, type: 'scroll' },
    series: [
      {
        name: '热量分布',
        type: 'pie',
        radius: ['40%', '68%'],
        center: ['50%', '45%'],
        avoidLabelOverlap: true,
        label: { formatter: '{b}\n{d}%' },
        data: stat.list.map((item) => ({
          name: item.foodName,
          value: Number(item.calorie) || 0
        }))
      }
    ]
  })
  chart.resize()
}

// 窗口尺寸变化时重排图表
const handleResize = () => chart && chart.resize()
onMounted(() => {
  loadStat()
  window.addEventListener('resize', handleResize)
})
onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  if (chart) {
    chart.dispose()
    chart = null
  }
})
</script>
<style scoped>
.stat-page {
  padding: 16px;
  padding-bottom: 72px;
  max-width: 960px;
  margin: 0 auto;
}
.toolbar {
  margin-bottom: 12px;
  border-radius: 10px;
}
.toolbar-inner {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}
.card-row {
  display: flex;
  gap: 12px;
  margin-bottom: 12px;
  flex-wrap: wrap;
}
.stat-card {
  flex: 1 1 180px;
  text-align: center;
  border-radius: 10px;
}
.label {
  font-size: 13px;
  color: #909399;
}
.value {
  margin-top: 8px;
  font-size: 20px;
  font-weight: 600;
  color: #303133;
}
.value.over {
  color: #f56c6c;
}
.value.under {
  color: #e6a23c;
}
.value.equal {
  color: #67c23a;
}
.meal-card {
  margin-bottom: 12px;
  border-radius: 10px;
}
.meal-row {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
.meal-item {
  flex: 1 1 100px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 8px 0;
  background: #fafafa;
  border-radius: 8px;
}
.meal-name {
  font-size: 12px;
  color: #909399;
}
.meal-value {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}
.chart {
  width: 100%;
  height: 320px;
}
</style>
