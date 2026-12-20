<template>
  <div class="home-page">
    <!-- 顶部问候 -->
    <div class="greet">
      <div class="greet-text">
        <h2>{{ greeting }}，{{ username }}</h2>
        <p class="sub">{{ todayText }} · 今天也要好好吃饭</p>
      </div>
      <el-tag class="greet-tag" :type="gapTag.type" effect="light">{{ gapTag.text }}</el-tag>
    </div>

    <!-- 今日热量卡片 -->
    <el-card shadow="never" class="today-card" v-loading="loading">
      <div class="ring-row">
        <div class="big">
          <span class="num">{{ summary.totalCalories }}</span>
          <span class="unit">/ {{ summary.targetCalories }} kcal</span>
        </div>
        <div class="gap">
          <span class="label">{{ summary.gap >= 0 ? '还可摄入' : '已超出' }}</span>
          <span class="value" :class="summary.gap >= 0 ? 'ok' : 'over'">
            {{ Math.abs(Math.round(summary.gap)) }} kcal
          </span>
        </div>
      </div>
      <el-progress
        :percentage="percent"
        :status="percent >= 100 ? 'exception' : ''"
        :stroke-width="12"
      />
      <div class="macros">
        <div class="macro">
          <span class="m-name">蛋白质</span>
          <span class="m-value">{{ summary.protein }} g</span>
        </div>
        <div class="macro">
          <span class="m-name">脂肪</span>
          <span class="m-value">{{ summary.fat }} g</span>
        </div>
        <div class="macro">
          <span class="m-name">碳水</span>
          <span class="m-value">{{ summary.carbs }} g</span>
        </div>
        <div class="macro">
          <span class="m-name">记录条数</span>
          <span class="m-value">{{ summary.count }} 条</span>
        </div>
      </div>
      <div class="quick-actions">
        <el-button type="primary" @click="router.push('/diet')">记一餐</el-button>
        <el-button @click="router.push('/stat')">看统计</el-button>
      </div>
    </el-card>

    <!-- 今日推荐 -->
    <el-card shadow="never" class="rec-card" v-loading="loadingRec">
      <template #header>
        <div class="card-head">
          <span>今日推荐</span>
          <span class="tip">{{ recommend.tip || '根据今日热量缺口智能推荐' }}</span>
        </div>
      </template>

      <el-empty v-if="!loadingRec && recommend.list.length === 0" description="暂无推荐" />
      <div v-else class="rec-list">
        <div v-for="item in recommend.list" :key="item.id" class="rec-item">
          <div class="rec-left">
            <span class="rec-name">{{ item.foodName }}</span>
            <span class="rec-meta">{{ item.calorie }} kcal / 100g</span>
          </div>
          <div class="rec-right">
            <span class="rec-amount">建议 {{ item.suggestAmount }} g</span>
            <el-button size="small" @click="router.push('/diet')">去记录</el-button>
          </div>
        </div>
      </div>
    </el-card>

    <TabBar />
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import request from '@/utils/request'
import { todayStr } from '@/utils/date'
import TabBar from '@/components/TabBar.vue'
import { USER_KEY } from '@/utils/request'

const router = useRouter()

const loading = ref(false)
const loadingRec = ref(false)
const username = ref('同学')
const todayText = ref(todayStr())

const summary = reactive({
  totalCalories: 0,
  targetCalories: 2000,
  gap: 2000,
  protein: 0,
  fat: 0,
  carbs: 0,
  count: 0
})

const recommend = reactive({ tip: '', list: [] })

const greeting = computed(() => {
  const h = new Date().getHours()
  if (h < 6) return '夜深了'
  if (h < 11) return '早上好'
  if (h < 14) return '中午好'
  if (h < 18) return '下午好'
  return '晚上好'
})

const percent = computed(() => {
  if (!summary.targetCalories) return 0
  return Math.min(100, Math.round((summary.totalCalories / summary.targetCalories) * 100))
})

const gapTag = computed(() => {
  if (summary.totalCalories === 0) return { text: '今天还没记录', type: 'info' }
  if (summary.gap < 0) return { text: '已超出目标', type: 'danger' }
  if (summary.gap <= 200) return { text: '接近目标', type: 'warning' }
  return { text: '热量还有余量', type: 'success' }
})

async function loadSummary() {
  loading.value = true
  try {
    const data = await request.get('/diet/daily-summary', {
      params: { date: todayText.value }
    })
    summary.totalCalories = Number(data?.total_calories) || 0
    summary.targetCalories = Number(data?.target_calorie) || 2000
    summary.gap = Number(data?.calorie_gap) || 0
    summary.protein = Number(data?.total_protein) || 0
    summary.fat = Number(data?.total_fat) || 0
    summary.carbs = Number(data?.total_carbs) || 0
    summary.count = Number(data?.record_count) || 0
  } catch (err) {
    console.error('首页概览加载失败：', err)
  } finally {
    loading.value = false
  }
}

async function loadRecommend() {
  loadingRec.value = true
  try {
    const data = await request.get('/food/recommend')
    recommend.tip = data?.tip || ''
    recommend.list = Array.isArray(data?.recommendList) ? data.recommendList : []
  } catch (err) {
    console.error('推荐加载失败：', err)
    recommend.list = []
  } finally {
    loadingRec.value = false
  }
}

onMounted(() => {
  try {
    const cached = JSON.parse(localStorage.getItem(USER_KEY) || '{}')
    if (cached?.username) username.value = cached.username
  } catch {
    // 本地缓存损坏时忽略
  }
  loadSummary()
  loadRecommend()
})
</script>

<style scoped>
.home-page {
  padding: 16px;
  padding-bottom: 72px;
  max-width: 720px;
  margin: 0 auto;
}
.greet {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
}
.greet-text {
  min-width: 0;
}
.greet h2 {
  margin: 0;
  font-size: 19px;
  color: #303133;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.greet-tag {
  flex: none;
}
.greet .sub {
  margin: 4px 0 0;
  font-size: 12px;
  color: #909399;
}
.today-card,
.rec-card {
  border-radius: 10px;
  margin-bottom: 12px;
}
.ring-row {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  margin-bottom: 10px;
}
.big .num {
  font-size: 26px;
  font-weight: 700;
  color: #303133;
}
.big .unit {
  margin-left: 4px;
  font-size: 13px;
  color: #909399;
}
.gap {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 2px;
}
.gap .label {
  font-size: 12px;
  color: #909399;
}
.gap .value {
  font-size: 15px;
  font-weight: 600;
}
.gap .value.ok {
  color: #67c23a;
}
.gap .value.over {
  color: #f56c6c;
}
.macros {
  display: flex;
  gap: 8px;
  margin-top: 14px;
  flex-wrap: wrap;
}
.macro {
  flex: 1 1 80px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  padding: 8px 0;
  background: #fafafa;
  border-radius: 8px;
}
.m-name {
  font-size: 12px;
  color: #909399;
}
.m-value {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}
.quick-actions {
  display: flex;
  gap: 10px;
  margin-top: 14px;
}
.card-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px;
}
.card-head .tip {
  font-size: 12px;
  color: #909399;
  text-align: right;
}
.rec-list {
  display: flex;
  flex-direction: column;
}
.rec-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 9px 0;
  border-bottom: 1px dashed #f0f0f0;
  gap: 8px;
}
.rec-item:last-child {
  border-bottom: none;
}
.rec-left {
  display: flex;
  align-items: baseline;
  gap: 8px;
}
.rec-name {
  font-weight: 500;
  color: #303133;
}
.rec-meta {
  font-size: 12px;
  color: #909399;
}
.rec-right {
  display: flex;
  align-items: center;
  gap: 8px;
}
.rec-amount {
  font-size: 12px;
  color: #606266;
}
</style>
