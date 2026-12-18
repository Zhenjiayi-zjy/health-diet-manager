<template>
  <div class="health-profile">
    <h2 class="page-title">健康档案</h2>

    <el-card class="profile-card" v-loading="loadingProfile">
      <template #header>
        <div class="card-header">
          <span>个人信息</span>
          <el-tag :type="goalTagType" size="small">{{ goalTagText }}</el-tag>
        </div>
      </template>

      <div class="info-row">
        <span class="label">用户名</span>
        <span class="value">{{ profile.username || '未登录' }}</span>
      </div>

      <div class="info-row">
        <span class="label">每日热量目标</span>
        <div class="value">
          <el-input-number
            v-model="goalInput"
            :min="800"
            :max="4000"
            :step="50"
            :disabled="!editing"
            size="small"
          />
          <span class="unit">千卡</span>
        </div>
      </div>

      <div class="actions">
        <el-button v-if="!editing" type="primary" size="small" @click="startEdit">修改目标</el-button>
        <template v-else>
          <el-button type="primary" size="small" :loading="saving" @click="saveGoal">保存</el-button>
          <el-button size="small" @click="cancelEdit">取消</el-button>
        </template>
      </div>

      <el-alert v-if="goalError" :title="goalError" type="error" :closable="false" show-icon class="goal-alert" />
    </el-card>

    <el-card class="stat-card">
      <template #header>
        <div class="card-header">
          <span>近 7 天热量趋势</span>
          <el-tag :type="summary.label.type" size="small">{{ summary.label.text }}</el-tag>
        </div>
      </template>

      <div v-if="loadingStat" class="state-box">
        <el-skeleton :rows="4" animated />
      </div>
      <div v-else-if="statError" class="state-box">
        <el-empty description="数据加载失败">
          <el-button type="primary" size="small" @click="loadStat">重新加载</el-button>
        </el-empty>
      </div>
      <div v-else-if="isEmpty" class="state-box">
        <el-empty description="近 7 天还没有饮食记录" />
      </div>
      <template v-else>
        <div ref="chartRef" class="chart"></div>
        <div class="summary">
          <div class="summary-item">
            <span class="num">{{ summary.avg }}</span>
            <span class="name">日均热量</span>
          </div>
          <div class="summary-item">
            <span class="num">{{ summary.max }}</span>
            <span class="name">最高热量</span>
          </div>
          <div class="summary-item">
            <span class="num">{{ summary.reached }}/{{ summary.total }}</span>
            <span class="name">达标天数</span>
          </div>
        </div>
      </template>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onBeforeUnmount, nextTick } from 'vue'
import * as echarts from 'echarts'
import { ElMessage } from 'element-plus'
import request from '@/utils/request'
import { lastNDays, calcAverage, calcMax, countReached, reachLabel } from '@/utils/stat'

// 后端接口未就绪时置 true，联调时改 false
const USE_MOCK = true

const loadingProfile = ref(false)
const loadingStat = ref(false)
const saving = ref(false)
const editing = ref(false)
const statError = ref(false)
const goalError = ref('')
const chartRef = ref(null)
let chart = null

const profile = reactive({ username: '', dailygoal: 1800 })
const goalInput = ref(1800)
const trend = ref([])

const MOCK_PROFILE = { username: '豆包同学', dailygoal: 1800 }
const MOCK_CALORIES = [1600, 1950, 0, 2100, 1750, 1500, 1820]

const goalTagText = computed(() => (profile.dailygoal ? `${profile.dailygoal} 千卡/天` : '未设置'))
const goalTagType = computed(() => (profile.dailygoal ? 'success' : 'info'))
const isEmpty = computed(() => trend.value.every((i) => !Number(i.calorie)))

const summary = computed(() => {
  const list = trend.value.map((i) => Number(i.calorie) || 0)
  const reached = countReached(list, profile.dailygoal)
  return {
    avg: calcAverage(list),
    max: calcMax(list),
    reached,
    total: list.length,
    label: reachLabel(reached, list.length)
  }
})

async function loadProfile() {
  loadingProfile.value = true
  try {
    if (USE_MOCK) {
      profile.username = MOCK_PROFILE.username
      profile.dailygoal = MOCK_PROFILE.dailygoal
      goalInput.value = profile.dailygoal
      return
    }
    const res = await request.get('/user/info')
    const data = res?.data || {}
    profile.username = data.username || ''
    profile.dailygoal = Number(data.dailygoal) || 1800
    goalInput.value = profile.dailygoal
  } catch (err) {
    if (err?.response?.status !== 401) ElMessage.error('个人信息加载失败')
  } finally {
    loadingProfile.value = false
  }
}

async function loadStat() {
  loadingStat.value = true
  statError.value = false
  try {
    let raw = []
    if (USE_MOCK) {
      raw = lastNDays(7).map((date, i) => ({ date, calorie: MOCK_CALORIES[i] }))
    } else {
      const res = await request.get('/diet/weekly-summary')
      const data = res?.data
      raw = Array.isArray(data) ? data : data?.trend || []
    }
    const map = {}
    raw.forEach((item) => {
      if (item?.date) map[item.date] = Number(item.calorie) || 0
    })
    trend.value = lastNDays(7).map((date) => ({ date, calorie: map[date] || 0 }))
  } catch (err) {
    statError.value = true
    if (err?.response?.status !== 401) ElMessage.error('周统计加载失败')
  } finally {
    loadingStat.value = false
  }

  // loading 关闭后模板才渲染出图表容器，必须等到这一刻再画图
  await nextTick()
  if (!statError.value && !isEmpty.value) {
    renderChart()
  }
}


function renderChart() {
  if (!chartRef.value) return
  if (chart) {
    chart.dispose()
    chart = null
  }
  chart = echarts.init(chartRef.value)
  chart.setOption({
    tooltip: { trigger: 'axis' },
    grid: { left: 46, right: 16, top: 30, bottom: 30 },
    xAxis: {
      type: 'category',
      data: trend.value.map((i) => i.date.slice(5)),
      axisLine: { lineStyle: { color: '#ddd' } }
    },
    yAxis: {
      type: 'value',
      name: '千卡',
      splitLine: { lineStyle: { type: 'dashed' } }
    },
    series: [
      {
        name: '热量',
        type: 'line',
        smooth: true,
        symbolSize: 6,
        data: trend.value.map((i) => i.calorie),
        itemStyle: { color: '#409eff' },
        areaStyle: { color: 'rgba(64,158,255,0.12)' },
        markLine: {
          silent: true,
          symbol: 'none',
          data: [{ yAxis: profile.dailygoal, name: '目标' }],
          lineStyle: { color: '#f56c6c', type: 'dashed' },
          label: { formatter: '目标', position: 'insideEndTop' }
        }
      }
    ]
  })
}

function startEdit() {
  goalError.value = ''
  goalInput.value = profile.dailygoal
  editing.value = true
}

function cancelEdit() {
  goalError.value = ''
  goalInput.value = profile.dailygoal
  editing.value = false
}

async function saveGoal() {
  const v = Number(goalInput.value)
  if (!Number.isFinite(v) || v < 800 || v > 4000) {
    goalError.value = '每日热量目标需在 800～4000 千卡之间'
    return
  }
  goalError.value = ''
  saving.value = true
  try {
    if (!USE_MOCK) {
      await request.put('/user/goal', { dailygoal: v })
    }
    profile.dailygoal = v
    editing.value = false
    ElMessage.success('目标已更新')
    await loadStat()
  } catch (err) {
    if (err?.response?.status !== 401) ElMessage.error('保存失败，请稍后重试')
  } finally {
    saving.value = false
  }
}

function handleResize() {
  if (chart) chart.resize()
}

onMounted(() => {
  loadProfile()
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
.health-profile {
  padding: 12px;
}
.page-title {
  margin: 0 0 12px;
  font-size: 18px;
}
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.profile-card,
.stat-card {
  margin-bottom: 12px;
  border-radius: 10px;
}
.info-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 0;
  font-size: 14px;
}
.info-row .label {
  color: #666;
}
.info-row .value {
  display: flex;
  align-items: center;
  gap: 6px;
  color: #303133;
}
.unit {
  color: #909399;
  font-size: 13px;
}
.actions {
  display: flex;
  gap: 8px;
  margin-top: 12px;
  justify-content: flex-end;
}
.goal-alert {
  margin-top: 10px;
}
.chart {
  width: 100%;
  height: 240px;
}
.state-box {
  padding: 18px 0;
}
.summary {
  display: flex;
  margin-top: 12px;
  border-top: 1px solid #f0f0f0;
  padding-top: 12px;
}
.summary-item {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
}
.summary-item .num {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
}
.summary-item .name {
  font-size: 12px;
  color: #909399;
}
</style>
