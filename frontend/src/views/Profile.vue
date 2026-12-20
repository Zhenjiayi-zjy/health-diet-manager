<template>
  <div class="profile-page">
    <!-- 用户卡片 -->
    <el-card shadow="never" class="user-card" v-loading="loading">
      <div class="user-row">
        <div class="avatar">{{ avatarText }}</div>
        <div class="info">
          <div class="name">{{ user.username || '未登录' }}</div>
          <div class="email">{{ user.email || '未填写邮箱' }}</div>
        </div>
      </div>
      <div class="goal-row">
        <span class="label">每日热量目标</span>
        <span class="value">{{ user.dailyGoal }} 千卡</span>
      </div>
      <div class="goal-row">
        <span class="label">今日已摄入</span>
        <span class="value">{{ todayCalorie }} 千卡</span>
      </div>
    </el-card>

    <!-- 功能入口 -->
    <div class="menu">
      <router-link to="/profile/health" class="menu-item">
        <span>健康档案</span>
        <span class="sub">每日目标 · 近 7 天趋势</span>
        <span class="arrow">›</span>
      </router-link>
      <router-link to="/stat" class="menu-item">
        <span>热量统计</span>
        <span class="sub">按天查看摄入明细</span>
        <span class="arrow">›</span>
      </router-link>
      <router-link to="/diet" class="menu-item">
        <span>饮食记录</span>
        <span class="sub">添加 / 删除当天记录</span>
        <span class="arrow">›</span>
      </router-link>
    </div>

    <el-button class="logout" type="danger" plain @click="handleLogout">退出登录</el-button>

    <TabBar />
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessageBox } from 'element-plus'
import request, { TOKEN_KEY, USER_KEY } from '@/utils/request'
import TabBar from '@/components/TabBar.vue'

const router = useRouter()

const loading = ref(false)
const todayCalorie = ref(0)
const user = reactive({ username: '', email: '', dailyGoal: 2000 })

const avatarText = computed(() => (user.username ? user.username.slice(0, 1).toUpperCase() : '?'))
const goalText = computed(() => `${user.dailyGoal} 千卡`)

async function loadUser() {
  loading.value = true
  try {
    const data = await request.get('/user/info')
    user.username = data?.username || ''
    user.email = data?.email || ''
    user.dailyGoal = Number(data?.daily_goal ?? data?.dailyGoal) || 2000
    // 同步刷新本地缓存，首页问候语才不会是旧账号
    localStorage.setItem(USER_KEY, JSON.stringify(data || {}))
  } catch (err) {
    console.error('加载用户信息失败：', err)
  } finally {
    loading.value = false
  }
}

async function loadToday() {
  try {
    const data = await request.get('/diet/daily-summary')
    todayCalorie.value = Number(data?.total_calories) || 0
  } catch (err) {
    console.error('加载今日摄入失败：', err)
  }
}

async function handleLogout() {
  try {
    await ElMessageBox.confirm('确定要退出登录吗？', '提示', { type: 'warning' })
  } catch {
    return
  }
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(USER_KEY)
  router.push('/login')
}

onMounted(() => {
  // 先用缓存渲染，避免白屏
  try {
    const cached = JSON.parse(localStorage.getItem(USER_KEY) || '{}')
    if (cached?.username) user.username = cached.username
  } catch {
    // 忽略缓存损坏
  }
  loadUser()
  loadToday()
})
</script>

<style scoped>
.profile-page {
  padding: 16px;
  padding-bottom: 72px;
  max-width: 720px;
  margin: 0 auto;
}
.user-card {
  border-radius: 12px;
  margin-bottom: 12px;
}
.user-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding-bottom: 12px;
  border-bottom: 1px solid #f5f5f5;
}
.avatar {
  width: 52px;
  height: 52px;
  border-radius: 50%;
  background: #409eff;
  color: #fff;
  font-size: 20px;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
}
.info .name {
  font-size: 17px;
  font-weight: 600;
  color: #303133;
}
.info .email {
  margin-top: 4px;
  font-size: 12px;
  color: #909399;
}
.goal-row {
  display: flex;
  justify-content: space-between;
  padding: 8px 0;
  font-size: 14px;
}
.goal-row .label {
  color: #666;
}
.goal-row .value {
  font-weight: 600;
  color: #303133;
}
.menu {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 16px;
}
.menu-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 14px;
  border-radius: 10px;
  background: #fff;
  color: #303133;
  text-decoration: none;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.05);
}
.menu-item .sub {
  flex: 1;
  font-size: 12px;
  color: #909399;
}
.menu-item .arrow {
  color: #c0c4cc;
  font-size: 18px;
}
.logout {
  width: 100%;
}
</style>
