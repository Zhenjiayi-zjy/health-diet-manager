<template>
  <div class="health-profile">
    <div class="page-head">
      <el-button link @click="router.back()">‹ 返回</el-button>
      <h2 class="page-title">健康档案</h2>
      <span class="spacer"></span>
    </div>

    <!-- 个人信息 -->
    <el-card class="profile-card" v-loading="loadingProfile">
      <template #header>
        <div class="card-header">
          <span>个人信息</span>
          <el-tag :type="goalTagType" size="small">{{ goalTagText }}</el-tag>
        </div>
      </template>

      <div class="info-row">
        <span class="label">用户名</span>
        <span class="value">{{ profile.username || '—' }}</span>
      </div>

      <div class="info-row">
        <span class="label">邮箱</span>
        <span class="value">{{ profile.email || '未填写' }}</span>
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

      <div class="info-row">
        <span class="label">今日已摄入</span>
        <span class="value">{{ todayCalorie }} 千卡</span>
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

    <!-- 近 7 天趋势 -->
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
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import * as echarts from 'echarts'
import request from '@/utils/request'
import { lastNDays, calcAverage, calcMax, countReached, reachLabel } from '@/utils/stat'

const router = useRouter()

const DEFAULT_GOAL = 2000

const loadingProfile = ref(false)
const loadingStat = ref(false)
const saving = ref(false)
const editing = ref(false)
const statError = ref(false)
const goalError = ref('')
const chartRef = ref(null)
let chart = null

const profile = reactive({ username: '', email: '', dailyGoal: DEFAULT_GOAL })
const goalInput = ref(DEFAULT_GOAL)
const trend = ref([])
const todayCalorie = ref(0)

const goalTagText = computed(() => `${profile.dailyGoal} 千卡/天`)
const goalTagType = computed(() => 'success')
const isEmpty = computed(() => trend.value.every((i) => !Number(i.calorie)))

const summary = computed(() => {
  const list = trend.value.map((i) => Number(i.calorie) || 0)
  const reached = countReached(list, profile.dailyGoal)
  return {
    avg: calcAverage(list),
    max: calcMax(list),
    reached,
    total: list.length,
    label: reachLabel(reached, list.length)
  }
})

// 个人信息：后端 /user/info 已返回 daily_goal（models.User.to_dict 补的字段）
async function loadProfile() {
  loadingProfile.value = true
  try {
    const data = await request.get('/user/info')
    profile.username = data?.username || ''
    profile.email = data?.email || ''
    profile.dailyGoal =
      Number(data?.daily_goal ?? data?.dailyGoal) || DEFAULT_GOAL
    goalInput.value = profile.dailyGoal
  } catch (err) {
    console.error('个人信息加载失败：', err)
  } finally {
    loadingProfile.value = false
  }
}

// 今日摄入：直接复用 daily-summary
async function loadToday() {
  try {
    const data = await request.get('/diet/daily-summary')
    todayCalorie.value = Number(data?.total_calories) || 0
  } catch (err) {
    console.error('今日摄入加载失败：', err)
  }
}

// 近 7 天：后端返回 [{date, calorie, calories, target, reached}]
async function loadStat() {
  loadingStat.value = true
  statError.value = false
  try {
    const data = await request.get('/diet/weekly-summary')
    const raw = Array.isArray(data) ? data : data?.trend || []
    const map = {}
    raw.forEach((item) => {
      if (item?.date) {
        map[item.date] = Number(item.calorie ?? item.calories) || 0
      }
    })
    trend.value = lastNDays(7).map((date) => ({ date, calorie: map[date] || 0 }))
  } catch (err) {
    console.error('周统计加载失败：', err)
    statError.value = true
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
          data: [{ yAxis: profile.dailyGoal, name: '目标' }],
          lineStyle: { color: '#f56c6c', type: 'dashed' },
          label: { formatter: '目标', position: 'insideEndTop' }
        }
      }
    ]
  })
  chart.resize()
}

function startEdit() {
  goalError.value = ''
  goalInput.value = profile.dailyGoal
  editing.value = true
}

function cancelEdit() {
  goalError.value = ''
  goalInput.value = profile.dailyGoal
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
    // 字段名必须是 daily_goal：后端 /user/goal 读的是它
    await request.put('/user/goal', { daily_goal: v })
    profile.dailyGoal = v
    editing.value = false
    ElMessage.success('目标已更新')
    // 目标变了，趋势图的达标线和达标天数都要重算
    await loadStat()
  } catch (err) {
    console.error('保存目标失败：', err)
  } finally {
    saving.value = false
  }
}

function handleResize() {
  if (chart) chart.resize()
}

onMounted(() => {
  loadProfile()
  loadToday()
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
  padding-bottom: 24px;
  max-width: 720px;
  margin: 0 auto;
}
.page-head {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
}
.page-title {
  margin: 0;
  font-size: 18px;
  color: #303133;
}
.spacer {
  flex: 1;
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
  border-bottom: 1px dashed #f5f5f5;
}
.info-row:last-of-type {
  border-bottom: none;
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
