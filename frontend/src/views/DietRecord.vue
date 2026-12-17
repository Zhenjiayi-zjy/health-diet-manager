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

    <!-- 新增表单 -->
    <div class="record-form-card">
      <h3>新增饮食记录</h3>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="食物选择" prop="foodId">
          <el-select v-model="form.foodId" placeholder="请选择食物" filterable>
            <el-option
              v-for="item in foodOptions"
              :key="item.value"
              :label="item.label"
              :value="item.value"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="食用分量" prop="weight">
          <el-input v-model.number="form.weight" placeholder="请输入分量（克）"></el-input>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleAdd">添加记录</el-button>
        </el-form-item>
      </el-form>
    </div>

    <!-- 记录列表 -->
    <div class="record-list">
      <h3>当日记录</h3>
      <el-empty v-if="recordList.length === 0" description="暂无当日饮食记录"></el-empty>
      <div v-else>
        <el-card v-for="item in recordList" :key="item.id" class="record-item">
          <div class="item-header">
            <span class="food-name">{{ item.foodName }}</span>
            <el-button type="danger" size="small" @click="handleDelete(item.id)">删除</el-button>
          </div>
          <div class="item-info">
            <span>分量：{{ item.weight }} 克</span>
            <span>热量：{{ item.calorie }} 千卡</span>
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
const currentDate = ref(new Date().toISOString().slice(0, 10))

const form = ref({
  foodId: '',
  weight: ''
})

const recordList = ref([])

// 兜底静态数据
const defaultFood = [
  { label: '米饭', value: 1 },
  { label: '鸡蛋', value: 2 },
  { label: '牛奶', value: 3 },
  { label: '苹果', value: 4 },
  { label: '面条', value: 5 }
]
const foodOptions = ref([])

const rules = {
  foodId: [{ required: true, message: '请选择食物', trigger: 'change' }],
  weight: [
    { required: true, message: '请输入分量', trigger: 'blur' },
    { type: 'number', message: '分量必须是数字', trigger: 'blur' }
  ]
}

const getFoodList = async (keyword = '') => {
  try {
    const res = await request.get('/food/search', { params: { keyword } })
    // 重点：后端列表在 res.data.data
    const list = res.data.data
    if (Array.isArray(list) && list.length > 0) {
      foodOptions.value = list.map(item => ({
        label: item.name,
        value: item.id
      }))
    } else {
      // 后端返回空，启用兜底
      foodOptions.value = defaultFood
    }
  } catch (err) {
    console.error('获取食物失败：', err)
    // 请求报错也兜底
    foodOptions.value = defaultFood
  }
}

const getRecordList = async () => {
  try {
    const res = await request.get('/diet/list', { params: { date: currentDate.value } })
    recordList.value = res.data.data || []
  } catch (err) {
    console.error('获取记录失败：', err)
  }
}

const handleAdd = async () => {
  await formRef.value.validate()
  await request.post('/diet/add', {
    foodId: Number(form.value.foodId),
    amount: Number(form.value.weight),
    date: currentDate.value
  })
  ElMessage.success('添加成功')
  formRef.value.resetFields()
  getRecordList()
}

const handleDelete = async (id) => {
  ElMessageBox.confirm('确定删除？').then(async () => {
    await request.delete(`/diet/${id}`)
    ElMessage.success('删除成功')
    getRecordList()
  }).catch(() => {})
}

const handleDateChange = () => {
  getRecordList()
}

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
  margin: 0 0 16px;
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
