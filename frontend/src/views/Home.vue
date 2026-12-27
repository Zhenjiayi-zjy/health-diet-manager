<template>
  <div class="home-page">
    <!-- 顶部问候 -->
    <div class="greet">
      <div class="greet-text">
        <h2>{{ greeting }}，{{ username }}</h2>
        <p class="sub">{{ todayText }} · 今天也要好好吃饭</p>
      </div>
      <div class="date-badge">
        <AppIcon name="leaf" :size="16" />
        <span>健康饮食</span>
      </div>
    </div>

    <!-- 今日热量卡片 -->
    <el-card shadow="never" class="today-card" v-loading="loading">
      <div class="hero-glow"></div>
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
          <AppIcon name="diet" :size="17" class="macro-icon protein" />
          <span class="m-value">{{ summary.protein }}g</span>
          <span class="m-name">蛋白质</span>
        </div>
        <div class="macro">
          <span class="macro-dot fat"></span>
          <span class="m-value">{{ summary.fat }}g</span>
          <span class="m-name">脂肪</span>
        </div>
        <div class="macro">
          <span class="macro-dot carbs"></span>
          <span class="m-value">{{ summary.carbs }}g</span>
          <span class="m-name">碳水</span>
        </div>
        <div class="macro">
          <AppIcon name="check" :size="17" class="macro-icon count" />
          <span class="m-value">{{ summary.count }}</span>
          <span class="m-name">记录条数</span>
        </div>
      </div>
      <div class="quick-actions">
        <el-button type="primary" @click="router.push('/diet')">
          <AppIcon name="plus" :size="16" /> 记一餐
        </el-button>
        <el-button @click="router.push('/stat')">
          <AppIcon name="chart" :size="16" /> 看统计
        </el-button>
      </div>
      <div class="account-shortcuts">
        <button type="button" @click="goAccount('username')">
          <AppIcon name="edit" :size="14" />
          修改用户名
        </button>
        <i></i>
        <button type="button" @click="goAccount('password')">
          <AppIcon name="lock" :size="14" />
          修改密码
        </button>
      </div>
    </el-card>

    <!-- 营养达标与明日建议 -->
    <el-card shadow="never" class="nutrition-card" v-loading="loadingNutrition">
      <template #header>
        <div class="card-head">
          <div class="title-wrap">
            <span class="title-icon green"><AppIcon name="leaf" :size="18" /></span>
            <div>
              <div class="card-title">营养达标提醒</div>
              <div class="card-sub">蛋白质、膳食纤维与常见微量元素估算</div>
            </div>
          </div>
          <el-tag :type="nutrition.lowCount > 0 ? 'warning' : 'success'" effect="light">
            {{ nutrition.lowCount > 0 ? `${nutrition.lowCount} 项待补充` : '整体较均衡' }}
          </el-tag>
        </div>
      </template>

      <div class="nutri-list">
        <div v-for="item in nutrition.items" :key="item.key" class="nutri-item">
          <div class="nutri-top">
            <span class="nutri-name">{{ item.label }}</span>
            <span class="nutri-value">
              {{ item.value }} / {{ item.goal }}{{ item.unit }}
            </span>
          </div>
          <el-progress
            :percentage="barPercent(item.percent)"
            :stroke-width="8"
            :show-text="false"
            :color="statusColor(item.status)"
          />
          <div class="nutri-bottom">
            <span :style="{ color: statusColor(item.status) }">{{ statusText(item) }}</span>
            <span class="percent-text">{{ item.percent }}%</span>
          </div>
        </div>
      </div>

      <div class="advice-box">
        <div class="advice-title">
          <AppIcon name="spark" :size="17" />
          <span>明天怎么吃</span>
        </div>
        <ul>
          <li v-for="(text, index) in nutrition.tomorrowAdvice" :key="index">{{ text }}</li>
        </ul>
        <div class="disclaimer">{{ nutrition.disclaimer }}</div>
      </div>
    </el-card>

    <!-- 今日推荐 -->
    <el-card shadow="never" class="rec-card" v-loading="loadingRec">
      <template #header>
        <div class="card-head">
          <div class="title-wrap">
            <span class="title-icon orange"><AppIcon name="fire" :size="18" /></span>
            <div>
              <div class="card-title">今日热量推荐</div>
              <div class="card-sub">{{ recommend.tip || '根据今日热量缺口智能推荐' }}</div>
            </div>
          </div>
        </div>
      </template>

      <el-empty v-if="!loadingRec && recommend.list.length === 0" description="暂无推荐" />
      <div v-else class="rec-list">
        <div v-for="item in recommend.list" :key="item.id" class="rec-item">
          <div class="rec-left">
            <span class="rec-emoji">{{ foodEmoji(item.foodName) }}</span>
            <div>
              <div class="rec-name">{{ item.foodName }}</div>
              <div class="rec-meta">{{ item.calorie }} kcal / 100g</div>
            </div>
          </div>
          <div class="rec-right">
            <span class="rec-amount">建议 {{ item.suggestAmount }}g</span>
            <el-button size="small" type="primary" plain @click="router.push('/diet')">去记录</el-button>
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
import AppIcon from '@/components/AppIcon.vue'
import { USER_KEY } from '@/utils/request'

const router = useRouter()

function goAccount(dialog) {
  router.push({ path: '/profile', query: { dialog } })
}

const loading = ref(false)
const loadingRec = ref(false)
const loadingNutrition = ref(false)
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
const nutrition = reactive({
  items: [],
  lowCount: 0,
  tomorrowAdvice: [],
  disclaimer: ''
})

const FOOD_EMOJI_RULES = [
  ['米饭', '🍚'], ['粥', '🥣'], ['馒头', '🍞'], ['面包', '🍞'], ['燕麦', '🥣'],
  ['鸡蛋', '🥚'], ['鸡胸', '🍗'], ['牛肉', '🥩'], ['猪', '🥩'], ['三文鱼', '🐟'],
  ['豆腐', '🧈'], ['牛奶', '🥛'], ['酸奶', '🥛'], ['西兰花', '🥦'], ['番茄', '🍅'],
  ['黄瓜', '🥒'], ['生菜', '🥬'], ['苹果', '🍎'], ['香蕉', '🍌'], ['红薯', '🍠'],
  ['坚果', '🥜'], ['可乐', '🥤']
]

function foodEmoji(name) {
  const hit = FOOD_EMOJI_RULES.find(([key]) => String(name || '').includes(key))
  return hit ? hit[1] : '🍽️'
}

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

function barPercent(value) {
  return Math.max(4, Math.min(100, Number(value) || 0))
}

function statusColor(status) {
  if (status === 'low') return '#f59e0b'
  if (status === 'high') return '#3b82f6'
  return '#22c55e'
}

function statusText(item) {
  if (item.status === 'low') return `建议补充${item.label}`
  if (item.status === 'high') return '摄入较充足'
  return '基本达标'
}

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

async function loadNutrition() {
  loadingNutrition.value = true
  try {
    const data = await request.get('/diet/nutrition', {
      params: { date: todayText.value }
    })
    nutrition.items = Array.isArray(data?.items) ? data.items : []
    nutrition.lowCount = Number(data?.lowCount) || 0
    nutrition.tomorrowAdvice = Array.isArray(data?.tomorrowAdvice) ? data.tomorrowAdvice : []
    nutrition.disclaimer = data?.disclaimer || ''
  } catch (err) {
    console.error('营养分析加载失败：', err)
    nutrition.items = []
    nutrition.tomorrowAdvice = ['暂时无法生成营养建议，请确认后端服务已更新并重启。']
  } finally {
    loadingNutrition.value = false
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
  loadNutrition()
  loadRecommend()
})
</script>

<style scoped>
.home-page {
  padding: 16px;
  padding-bottom: 84px;
  max-width: 720px;
  margin: 0 auto;
}
.greet {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
}
.greet-text {
  min-width: 0;
}
.greet h2 {
  margin: 0;
  font-size: 21px;
  color: #111827;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.greet .sub {
  margin: 5px 0 0;
  font-size: 12px;
  color: #8a94a6;
}
.date-badge {
  flex: none;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 7px 11px;
  border-radius: 999px;
  background: rgba(34, 197, 94, 0.12);
  color: #16a34a;
  font-size: 12px;
  font-weight: 600;
}
.today-card,
.rec-card,
.nutrition-card {
  position: relative;
  overflow: hidden;
  border-radius: 20px;
  margin-bottom: 14px;
}
.today-card {
  background: linear-gradient(135deg, #ffffff 0%, #f0f7ff 100%);
}
.hero-glow {
  position: absolute;
  width: 190px;
  height: 190px;
  right: -90px;
  top: -110px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(59, 130, 246, 0.18), transparent 68%);
  pointer-events: none;
}
.ring-row {
  position: relative;
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  margin-bottom: 12px;
}
.big .num {
  font-size: 30px;
  font-weight: 800;
  color: #111827;
  letter-spacing: -0.5px;
}
.big .unit {
  margin-left: 5px;
  font-size: 13px;
  color: #8a94a6;
}
.gap {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 2px;
}
.gap .label {
  font-size: 12px;
  color: #8a94a6;
}
.gap .value {
  font-size: 16px;
  font-weight: 700;
}
.gap .value.ok { color: #16a34a; }
.gap .value.over { color: #ef4444; }
.macros {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 8px;
  margin-top: 15px;
}
.macro {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 3px;
  padding: 10px 4px;
  background: rgba(255, 255, 255, 0.78);
  border: 1px solid rgba(226, 232, 240, 0.8);
  border-radius: 14px;
}
.macro-icon {
  margin-bottom: 1px;
}
.protein { color: #3b82f6; }
.count { color: #22c55e; }
.macro-dot {
  width: 17px;
  height: 17px;
  border-radius: 6px;
  margin-bottom: 1px;
}
.macro-dot.fat { background: #f59e0b; opacity: 0.75; }
.macro-dot.carbs { background: #8b5cf6; opacity: 0.75; }
.m-value {
  font-size: 14px;
  font-weight: 700;
  color: #1f2937;
}
.m-name {
  font-size: 11px;
  color: #8a94a6;
}
.quick-actions {
  display: flex;
  gap: 10px;
  margin-top: 15px;
}
.quick-actions .el-button {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}
.card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}
.title-wrap {
  display: flex;
  align-items: center;
  gap: 10px;
}
.title-icon {
  width: 36px;
  height: 36px;
  border-radius: 13px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex: none;
}
.title-icon.green { background: #dcfce7; color: #16a34a; }
.title-icon.orange { background: #ffedd5; color: #ea580c; }
.card-title {
  font-size: 15px;
  font-weight: 700;
  color: #1f2937;
}
.card-sub {
  margin-top: 2px;
  font-size: 11px;
  color: #94a3b8;
}
.nutri-list {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px 18px;
}
.nutri-item {
  min-width: 0;
}
.nutri-top {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 6px;
}
.nutri-name {
  font-size: 13px;
  font-weight: 600;
  color: #374151;
}
.nutri-value {
  font-size: 11px;
  color: #6b7280;
  white-space: nowrap;
}
.nutri-bottom {
  display: flex;
  justify-content: space-between;
  margin-top: 5px;
  font-size: 11px;
}
.percent-text {
  color: #94a3b8;
}
.advice-box {
  margin-top: 16px;
  padding: 13px 14px;
  border-radius: 16px;
  background: linear-gradient(135deg, #f0fdf4, #eff6ff);
  border: 1px solid #dcfce7;
}
.advice-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 700;
  color: #166534;
  margin-bottom: 8px;
}
.advice-box ul {
  margin: 0;
  padding-left: 18px;
  color: #374151;
  font-size: 13px;
  line-height: 1.75;
}
.disclaimer {
  margin-top: 9px;
  font-size: 11px;
  color: #94a3b8;
}
.rec-list {
  display: flex;
  flex-direction: column;
}
.rec-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 0;
  border-bottom: 1px dashed #edf0f5;
  gap: 8px;
}
.rec-item:last-child {
  border-bottom: none;
}
.rec-left {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}
.rec-emoji {
  width: 38px;
  height: 38px;
  border-radius: 13px;
  background: #f8fafc;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  flex: none;
}
.rec-name {
  font-weight: 650;
  color: #1f2937;
}
.rec-meta {
  margin-top: 2px;
  font-size: 12px;
  color: #94a3b8;
}
.rec-right {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: none;
}
.rec-amount {
  font-size: 12px;
  color: #64748b;
}
@media (max-width: 420px) {
  .nutri-list { grid-template-columns: 1fr; }
  .macros { gap: 5px; }
  .m-value { font-size: 13px; }
}

.account-shortcuts {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px dashed #dbe5f2;
}
.account-shortcuts button {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  border: 0;
  background: transparent;
  padding: 4px 2px;
  color: #5b6b84;
  font-size: 13px;
  cursor: pointer;
}
.account-shortcuts button:hover {
  color: #2f7cf6;
}
.account-shortcuts i {
  width: 1px;
  height: 12px;
  background: #d8e0ec;
}

</style>
