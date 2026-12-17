<template>
  <div class="diet-record-page">
    <!-- 顶部日期切换 -->
    <div class="date-bar">
      <el-date-picker
        v-model="currentDate"
        type="date"
        placeholder="选择日期"
        format="YYYY-MM-DD"
        value-format="YYYY-MM-DD"
        @change="handleDateChange"
      />
      <span class="date-tip">查看当日饮食记录</span>
    </div>

    <!-- 饮食录入表单 -->
    <div class="record-form-card">
      <h3>新增饮食记录</h3>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="食物选择" prop="foodId">
          <el-select
            v-model="form.foodId"
            filterable
            remote
            :remote-method="getFoodList"
            :loading="foodLoading"
            placeholder="输入食物名称搜索"
            style="width: 100%"
          >
            <el-option
              v-for="item in foodOptions"
              :key="item.value"
              :label="item.label"
              :value="item.value"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="食用分量" prop="weight">
          <el-input v-model.number="form.weight" placeholder="请输入分量（克）">
            <template #append>g</template>
          </el-input>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="submitting" @click="handleAdd">
            添加记录
          </el-button>
        </el-form-item>
      </el-form>
    </div>

    <!-- 记录列表 -->
    <div class="record-list">
      <h3>当日记录</h3>
      <el-empty v-if="recordList.length === 0" description="暂无当日饮食记录" />
      <div v-else class="list-container">
        <el-card v-for="item in recordList" :key="item.id" class="record-item">
          <div class="item-header">
            <span class="food-name">{{ item.foodName }}</span>
            <el-button type="danger" size="small" @click="handleDelete(item.id)">
              删除
            </el-button>
          </div>
          <div class="item-info">
            <span>分量：{{ item.weight }} 克</span>
            <span>热量：{{ item.calorie }} 千卡</span>
            <span v-if="item.mealType">餐次：{{ item.mealType }}</span>
            <span>录入时间：{{ item.time }}</span>
          </div>
        </el-card>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import request from '@/utils/request'

const formRef = ref(null)

// 本地日期，避免 toISOString 在早 8 点前取到前一天
const todayLocal = () => {
  const d = new Date()
  const p = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`
}

const currentDate = ref(todayLocal())

// 表单数据
const form = ref({
  foodId: '',
  weight: ''
})

// 记录列表
const recordList = ref([])

// 食物选项列表
const foodOptions = ref([])

// 加载状态
const foodLoading = ref(false)
const submitting = ref(false)

// 表单校验规则
const rules = {
  foodId: [{ required: true, message: '请选择食物', trigger: 'change' }],
  weight: [
    { required: true, message: '请输入分量', trigger: 'blur' },
    { type: 'number', message: '请输入数字', trigger: 'blur' }
  ]
}

// 时间格式化，兼容 "2026-12-17 12:30:00" 与 ISO 格式
const formatTime = (val) => {
  if (!val) return '-'
  const d = new Date(String(val).replace(' ', 'T'))
  if (Number.isNaN(d.getTime())) return String(val)
  const p = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`
}

// 获取食物列表（支持关键词搜索）
const getFoodList = async (keyword = '') => {
  foodLoading.value = true
  try {
    const res = await request.get('/food/search', {
      params: { keyword }
    })
    const list = Array.isArray(res.data) ? res.data : []
    foodOptions.value = list.map((item) => ({
      label: item.name,
      value: item.id
    }))
  } catch (err) {
    console.error('获取食物列表失败:', err)
    foodOptions.value = []
  } finally {
    foodLoading.value = false
  }
}

// 获取当日饮食记录，并把后端字段映射成模板需要的字段
const getRecordList = async () => {
  try {
    const res = await request.get('/diet/list', {
      params: { date: currentDate.value }
    })
    const list = Array.isArray(res.data) ? res.data : []

    recordList.value = list.map((r) => ({
      id: r.id,
      foodName: r.food?.name || '未知食物',
      weight: r.amount,
      // food 表营养按每 100g 存储，按分量折算；字段若是 calorie（单数）改这里
      calorie: Math.round(((r.food?.calories || 0) * (r.amount || 0)) / 100),
      time: formatTime(r.eaten_at),
      mealType: r.meal_type
    }))
  } catch (err) {
    console.error('获取记录失败:', err)
    recordList.value = []
  }
}

// 添加记录
const handleAdd = async () => {
  if (submitting.value) return
  try {
    await formRef.value.validate()
  } catch {
    return
  }

  submitting.value = true
  try {
    await request.post('/diet/add', {
      foodId: Number(form.value.foodId),
      amount: Number(form.value.weight),
      date: currentDate.value
    })
    ElMessage.success('记录添加成功')
    formRef.value.resetFields()
    getRecordList()
  } catch (err) {
    console.error('添加记录失败:', err)
  } finally {
    submitting.value = false
  }
}

// 删除记录
const handleDelete = (id) => {
  ElMessageBox.confirm('确定要删除这条记录吗？', '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  })
    .then(async () => {
      try {
        await request.delete(`/diet/${id}`)
        ElMessage.success('删除成功')
        getRecordList()
      } catch (err) {
        console.error('删除失败:', err)
      }
    })
    .catch(() => {})
}

// 切换日期重新加载数据
const handleDateChange = () => {
  getRecordList()
}

// 页面初始化加载数据
onMounted(() => {
  getFoodList()
  getRecordList()
})
</script>

<style scoped>
.diet-record-page {
  padding: 20px;
  padding-bottom: 70px;
  max-width: 600px;
  margin: 0 auto;
}

.date-bar {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 20px;
}

.date-tip {
  font-size: 14px;
  color: #666;
}

.record-form-card {
  padding: 20px;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  background: #fff;
  margin-bottom: 24px;
}

.record-form-card h3,
.record-list h3 {
  margin: 0 0 16px 0;
  font-size: 16px;
  color: #303133;
}

.record-item {
  margin-bottom: 12px;
}

.item-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.food-name {
  font-size: 15px;
  font-weight: 500;
  color: #303133;
}

.item-info {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  font-size: 13px;
  color: #606266;
}
</style>
