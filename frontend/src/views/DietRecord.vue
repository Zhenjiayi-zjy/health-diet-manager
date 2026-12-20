<template>
  <div class="diet-page">
    <div class="page-head">
      <h2>饮食记录</h2>
      <el-date-picker
        v-model="currentDate"
        type="date"
        placeholder="选择日期"
        format="YYYY-MM-DD"
        value-format="YYYY-MM-DD"
        :disabled-date="disableFuture"
        @change="refresh"
      />
    </div>

    <!-- 当日概览 -->
    <el-card shadow="never" class="summary-card">
      <div class="summary-row">
        <div class="s-item">
          <span class="num">{{ summary.totalCalorie }}</span>
          <span class="name">已摄入 kcal</span>
        </div>
        <div class="s-item">
          <span class="num">{{ summary.targetCalorie }}</span>
          <span class="name">目标 kcal</span>
        </div>
        <div class="s-item">
          <span class="num" :class="summary.gap >= 0 ? 'ok' : 'over'">
            {{ Math.abs(Math.round(summary.gap)) }}
          </span>
          <span class="name">{{ summary.gap >= 0 ? '还可摄入' : '已超出' }}</span>
        </div>
      </div>
      <el-progress
        :percentage="percent"
        :status="percent >= 100 ? 'exception' : ''"
        :stroke-width="10"
      />
    </el-card>

    <!-- 新增记录 -->
    <el-card shadow="never" class="form-card">
      <template #header><span>添加记录</span></template>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="72px">
        <el-form-item label="餐次" prop="mealType">
          <el-radio-group v-model="form.mealType">
            <el-radio-button v-for="m in MEALS" :key="m" :value="m">{{ m }}</el-radio-button>
          </el-radio-group>
        </el-form-item>

        <el-form-item label="食物" prop="foodId">
          <el-select
            v-model="form.foodId"
            filterable
            clearable
            placeholder="搜索食物（如：米饭）"
            :loading="loadingFoods"
            style="width: 100%"
          >
            <el-option
              v-for="f in foodOptions"
              :key="f.id"
              :label="`${f.name}（${f.calories} kcal/100g）`"
              :value="f.id"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="分量" prop="amount">
          <div class="amount-row">
            <el-input-number v-model="form.amount" :min="1" :max="5000" :step="10" />
            <span class="unit">克</span>
            <el-button
              v-for="g in [100, 150, 200, 300]"
              :key="g"
              size="small"
              @click="form.amount = g"
            >{{ g }}g</el-button>
          </div>
        </el-form-item>

        <el-form-item>
          <el-button type="primary" :loading="submitting" @click="handleAdd">添加</el-button>
          <span v-if="previewCalorie > 0" class="preview">预计 {{ previewCalorie }} kcal</span>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 当日记录列表 -->
    <div class="list-head">
      <h3>当日记录</h3>
      <span class="count">{{ records.length }} 条</span>
    </div>

    <el-empty v-if="!loadingList && records.length === 0" description="这天还没有饮食记录" />
    <el-card v-else shadow="never" class="list-card" v-loading="loadingList">
      <div v-for="item in records" :key="item.id" class="record-item">
        <div class="left">
          <el-tag size="small" type="info">{{ item.mealType }}</el-tag>
          <span class="food">{{ item.foodName }}</span>
          <span class="meta">{{ item.amount }}g · {{ item.calorie }} kcal</span>
          <span class="time">{{ (item.eatenAt || '').slice(11, 16) }}</span>
        </div>
        <el-button type="danger" link @click="handleDelete(item)">删除</el-button>
      </div>
    </el-card>

    <TabBar />
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import request from '@/utils/request'
import { todayStr } from '@/utils/date'
import TabBar from '@/components/TabBar.vue'

const MEALS = ['早餐', '午餐', '晚餐', '加餐']

const formRef = ref(null)
const submitting = ref(false)
const loadingFoods = ref(false)
const loadingList = ref(false)
const currentDate = ref(todayStr())

const form = ref({
  foodId: null,
  amount: 100,
  mealType: '午餐'
})

const rules = {
  foodId: [{ required: true, message: '请选择食物', trigger: 'change' }],
  amount: [{ required: true, message: '请输入分量', trigger: 'change' }]
}

const foodOptions = ref([])
const records = ref([])
const summary = reactive({ totalCalorie: 0, targetCalorie: 2000, gap: 2000 })

const disableFuture = (d) => d.getTime() > Date.now()

const selectedFood = computed(() =>
  foodOptions.value.find((f) => f.id === form.value.foodId)
)

const previewCalorie = computed(() => {
  const food = selectedFood.value
  const amount = Number(form.value.amount)
  if (!food || !amount) return 0
  return Math.round((food.calories * amount) / 100)
})

const percent = computed(() => {
  if (!summary.targetCalorie) return 0
  return Math.min(100, Math.round((summary.totalCalorie / summary.targetCalorie) * 100))
})

// 食物库：直接拿接口返回的数组（拦截器已解包，不要再 .data.data）
async function loadFoods() {
  loadingFoods.value = true
  try {
    const list = await request.get('/food/search')
    foodOptions.value = Array.isArray(list) ? list : []
    if (foodOptions.value.length === 0) {
      ElMessage.warning('食物库为空，请先在后端执行 seed_foods.py 初始化食物数据')
    }
  } catch (err) {
    // 拦截器已弹出后端错误信息，这里只记日志，避免重复提示
    console.error('获取食物列表失败：', err)
  } finally {
    loadingFoods.value = false
  }
}

// 当日记录：后端已支持 ?date= 过滤，且返回项带 foodName/calorie/amount/mealType/eatenAt
async function loadRecords() {
  loadingList.value = true
  try {
    const list = await request.get('/diet/list', { params: { date: currentDate.value } })
    records.value = Array.isArray(list) ? list : []
  } catch (err) {
    console.error('获取饮食记录失败：', err)
    records.value = []
  } finally {
    loadingList.value = false
  }
}

async function loadSummary() {
  try {
    const data = await request.get('/diet/daily-summary', {
      params: { date: currentDate.value }
    })
    summary.totalCalorie = Number(data?.total_calories) || 0
    summary.targetCalorie = Number(data?.target_calorie) || 2000
    summary.gap = Number(data?.calorie_gap) || 0
  } catch (err) {
    console.error('获取当日汇总失败：', err)
    summary.totalCalorie = 0
    summary.gap = summary.targetCalorie
  }
}

function refresh() {
  loadRecords()
  loadSummary()
}

async function handleAdd() {
  try {
    await formRef.value.validate()
  } catch {
    return
  }

  submitting.value = true
  try {
    await request.post('/diet/add', {
      foodId: Number(form.value.foodId),
      amount: Number(form.value.amount),
      meal_type: form.value.mealType,
      date: currentDate.value
    })
    ElMessage.success('添加成功')
    form.value.foodId = null
    form.value.amount = 100
    // 表单已复位，顺手清掉上一次的红色校验提示，否则会一直挂着“请选择食物”
    formRef.value?.clearValidate()
    refresh()
  } catch (err) {
    // 拦截器已提示具体原因（食物不存在 / 分量不合法 / 未登录等）
    console.error('添加饮食记录失败：', err)
  } finally {
    submitting.value = false
  }
}

async function handleDelete(item) {
  try {
    await ElMessageBox.confirm(
      `确定删除「${item.foodName} ${item.amount}g」这条记录吗？`,
      '删除确认',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' }
    )
  } catch {
    return // 用户取消
  }

  try {
    await request.delete(`/diet/${item.id}`)
    ElMessage.success('删除成功')
    refresh()
  } catch (err) {
    console.error('删除饮食记录失败：', err)
  }
}

onMounted(() => {
  loadFoods()
  refresh()
})
</script>

<style scoped>
.diet-page {
  padding: 16px;
  padding-bottom: 72px;
  max-width: 720px;
  margin: 0 auto;
}
.page-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
  flex-wrap: wrap;
}
.page-head h2 {
  margin: 0;
  font-size: 18px;
  color: #303133;
}
.summary-card,
.form-card {
  margin-bottom: 12px;
  border-radius: 10px;
}
.summary-row {
  display: flex;
  margin-bottom: 12px;
}
.s-item {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
}
.s-item .num {
  font-size: 20px;
  font-weight: 600;
  color: #303133;
}
.s-item .num.ok {
  color: #67c23a;
}
.s-item .num.over {
  color: #f56c6c;
}
.s-item .name {
  font-size: 12px;
  color: #909399;
}
.amount-row {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.unit {
  color: #909399;
  font-size: 13px;
}
.preview {
  margin-left: 12px;
  font-size: 13px;
  color: #e6a23c;
}
.list-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  margin: 16px 0 8px;
}
.list-head h3 {
  margin: 0;
  font-size: 15px;
  color: #303133;
}
.list-head .count {
  font-size: 12px;
  color: #909399;
}
.list-card {
  border-radius: 10px;
}
.record-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 0;
  border-bottom: 1px dashed #f0f0f0;
}
.record-item:last-child {
  border-bottom: none;
}
.record-item .left {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.record-item .food {
  font-weight: 500;
  color: #303133;
}
.record-item .meta {
  font-size: 13px;
  color: #606266;
}
.record-item .time {
  font-size: 12px;
  color: #c0c4cc;
}
</style>
