<template>
  <div class="profile-page">
    <!-- 用户卡片 -->
    <el-card shadow="never" class="user-card" v-loading="loading">
      <div class="hero-decor decor-one"></div>
      <div class="hero-decor decor-two"></div>
      <div class="user-row">
        <div class="avatar">
          <AppIcon name="user" :size="28" />
        </div>
        <div class="info">
          <div class="name-line">
            <span class="name">{{ user.username || '未登录' }}</span>
            <el-tag size="small" effect="dark" round>健康生活中</el-tag>
          </div>
          <div class="email">{{ user.email || '未填写邮箱' }}</div>
        </div>
      </div>
      <div class="goal-grid">
        <div class="goal-box">
          <AppIcon name="target" :size="18" />
          <div>
            <div class="value">{{ user.dailyGoal }}</div>
            <div class="label">每日目标 kcal</div>
          </div>
        </div>
        <div class="goal-box">
          <AppIcon name="fire" :size="18" />
          <div>
            <div class="value">{{ todayCalorie }}</div>
            <div class="label">今日已摄入 kcal</div>
          </div>
        </div>
      </div>
    </el-card>

    <!-- 功能入口 -->
    <div class="section-title">健康管理</div>
    <div class="menu">
      <router-link to="/profile/health" class="menu-item">
        <span class="menu-icon green"><AppIcon name="leaf" :size="19" /></span>
        <span class="menu-text">
          <span class="title">健康档案</span>
          <span class="sub">每日目标 · 近 7 天趋势</span>
        </span>
        <AppIcon name="arrow" :size="16" class="arrow" />
      </router-link>
      <router-link to="/stat" class="menu-item">
        <span class="menu-icon blue"><AppIcon name="chart" :size="19" /></span>
        <span class="menu-text">
          <span class="title">热量统计</span>
          <span class="sub">按天查看摄入明细</span>
        </span>
        <AppIcon name="arrow" :size="16" class="arrow" />
      </router-link>
      <router-link to="/diet" class="menu-item">
        <span class="menu-icon orange"><AppIcon name="diet" :size="19" /></span>
        <span class="menu-text">
          <span class="title">饮食记录</span>
          <span class="sub">添加 / 删除当天记录</span>
        </span>
        <AppIcon name="arrow" :size="16" class="arrow" />
      </router-link>
    </div>

    <div class="section-title">账号与安全</div>
    <div class="menu">
      <button class="menu-item" type="button" @click="openUsernameDialog">
        <span class="menu-icon purple"><AppIcon name="edit" :size="19" /></span>
        <span class="menu-text">
          <span class="title">修改用户名</span>
          <span class="sub">需要验证当前密码</span>
        </span>
        <AppIcon name="arrow" :size="16" class="arrow" />
      </button>
      <button class="menu-item" type="button" @click="openPasswordDialog">
        <span class="menu-icon red"><AppIcon name="lock" :size="19" /></span>
        <span class="menu-text">
          <span class="title">修改密码</span>
          <span class="sub">定期更换更安全</span>
        </span>
        <AppIcon name="arrow" :size="16" class="arrow" />
      </button>
    </div>

    <el-button class="logout" type="danger" plain @click="handleLogout">退出登录</el-button>

    <!-- 修改用户名 -->
    <el-dialog v-model="usernameDialog.visible" title="修改用户名" width="92%" destroy-on-close>
      <el-form label-width="92px">
        <el-form-item label="新用户名">
          <el-input v-model="usernameDialog.username" maxlength="20" placeholder="3-20 个字符" />
        </el-form-item>
        <el-form-item label="当前密码">
          <el-input v-model="usernameDialog.password" type="password" show-password placeholder="输入当前密码确认" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="usernameDialog.visible = false">取消</el-button>
        <el-button type="primary" :loading="usernameDialog.submitting" @click="submitUsername">保存</el-button>
      </template>
    </el-dialog>

    <!-- 修改密码 -->
    <el-dialog v-model="passwordDialog.visible" title="修改密码" width="92%" destroy-on-close>
      <el-form label-width="92px">
        <el-form-item label="旧密码">
          <el-input v-model="passwordDialog.oldPassword" type="password" show-password />
        </el-form-item>
        <el-form-item label="新密码">
          <el-input v-model="passwordDialog.newPassword" type="password" show-password placeholder="至少 6 位" />
        </el-form-item>
        <el-form-item label="确认密码">
          <el-input v-model="passwordDialog.confirmPassword" type="password" show-password />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="passwordDialog.visible = false">取消</el-button>
        <el-button type="primary" :loading="passwordDialog.submitting" @click="submitPassword">确认修改</el-button>
      </template>
    </el-dialog>

    <TabBar />
    <router-link to="/profile/health" class="health-entry">
      <span>健康档案 · 每周热量统计</span>
      <span class="arrow">›</span>
    </router-link>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import request, { TOKEN_KEY, USER_KEY } from '@/utils/request'
import TabBar from '@/components/TabBar.vue'
import AppIcon from '@/components/AppIcon.vue'

const router = useRouter()
const route = useRoute()

const loading = ref(false)
const todayCalorie = ref(0)
const user = reactive({ username: '', email: '', dailyGoal: 2000 })

const usernameDialog = reactive({
  visible: false,
  submitting: false,
  username: '',
  password: ''
})

const passwordDialog = reactive({
  visible: false,
  submitting: false,
  oldPassword: '',
  newPassword: '',
  confirmPassword: ''
})

async function loadUser() {
  loading.value = true
  try {
    const data = await request.get('/user/info')
    user.username = data?.username || ''
    user.email = data?.email || ''
    user.dailyGoal = Number(data?.daily_goal ?? data?.dailyGoal) || 2000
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

function openUsernameDialog() {
  usernameDialog.username = user.username
  usernameDialog.password = ''
  usernameDialog.visible = true
}

async function submitUsername() {
  const username = usernameDialog.username.trim()
  if (username.length < 3 || username.length > 20) {
    ElMessage.warning('用户名长度需为 3-20 个字符')
    return
  }
  if (!usernameDialog.password) {
    ElMessage.warning('请输入当前密码')
    return
  }

  usernameDialog.submitting = true
  try {
    const updated = await request.put('/user/username', {
      username,
      password: usernameDialog.password
    })
    if (updated) {
      user.username = updated.username
      localStorage.setItem(USER_KEY, JSON.stringify(updated))
    }
    usernameDialog.visible = false
    ElMessage.success('用户名修改成功')
  } catch (err) {
    console.error('修改用户名失败：', err)
  } finally {
    usernameDialog.submitting = false
  }
}

function openPasswordDialog() {
  Object.assign(passwordDialog, {
    visible: true,
    oldPassword: '',
    newPassword: '',
    confirmPassword: ''
  })
}

async function submitPassword() {
  const { oldPassword, newPassword, confirmPassword } = passwordDialog
  if (!oldPassword || !newPassword) {
    ElMessage.warning('请填写旧密码和新密码')
    return
  }
  if (newPassword.length < 6) {
    ElMessage.warning('新密码至少 6 位')
    return
  }
  if (newPassword !== confirmPassword) {
    ElMessage.warning('两次输入的新密码不一致')
    return
  }

  passwordDialog.submitting = true
  try {
    await request.put('/user/password', { oldPassword, newPassword })
    passwordDialog.visible = false
    ElMessage.success('密码修改成功，下次登录请使用新密码')
  } catch (err) {
    console.error('修改密码失败：', err)
  } finally {
    passwordDialog.submitting = false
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

onMounted(async () => {
  try {
    const cached = JSON.parse(localStorage.getItem(USER_KEY) || '{}')
    if (cached?.username) user.username = cached.username
  } catch {
    // 忽略缓存损坏
  }
  await loadUser()
  loadToday()

  // 首页“修改用户名/密码”快捷入口会带 dialog 参数，进入页面后直接打开对应弹窗。
  const dialog = route.query.dialog
  if (dialog === 'username') {
    openUsernameDialog()
  } else if (dialog === 'password') {
    openPasswordDialog()
  }
  if (dialog) {
    router.replace({ path: '/profile' })
  }
})
</script>

<style scoped>
.profile-page {
  padding: 16px;
  padding-bottom: 82px;
  max-width: 720px;
  margin: 0 auto;
}
.user-card {
  position: relative;
  overflow: hidden;
  border-radius: 20px;
  margin-bottom: 18px;
  background: linear-gradient(135deg, #3b82f6 0%, #22c55e 100%);
  border: none;
}
.user-card :deep(.el-card__body) {
  position: relative;
  z-index: 1;
}
.hero-decor {
  position: absolute;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.14);
}
.decor-one {
  width: 150px;
  height: 150px;
  right: -55px;
  top: -70px;
}
.decor-two {
  width: 90px;
  height: 90px;
  right: 70px;
  bottom: -55px;
}
.user-row {
  display: flex;
  align-items: center;
  gap: 13px;
  padding-bottom: 16px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.22);
}
.avatar {
  width: 56px;
  height: 56px;
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.22);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.25);
}
.info {
  min-width: 0;
}
.name-line {
  display: flex;
  align-items: center;
  gap: 8px;
}
.info .name {
  font-size: 19px;
  font-weight: 700;
  color: #fff;
  max-width: 260px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.info .email {
  margin-top: 5px;
  font-size: 12px;
  color: rgba(255, 255, 255, 0.82);
}
.goal-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
  padding-top: 14px;
}
.goal-box {
  display: flex;
  align-items: center;
  gap: 9px;
  color: #fff;
}
.goal-box .value {
  font-size: 18px;
  font-weight: 700;
  line-height: 1.1;
}
.goal-box .label {
  margin-top: 2px;
  font-size: 11px;
  color: rgba(255, 255, 255, 0.78);
}
.section-title {
  margin: 18px 4px 9px;
  font-size: 14px;
  font-weight: 700;
  color: #4b5563;
}
.menu {
  display: flex;
  flex-direction: column;
  gap: 9px;
  margin-bottom: 14px;
}
.menu-item {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 13px 14px;
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.92);
  color: #1f2937;
  text-decoration: none;
  border: 1px solid rgba(226, 232, 240, 0.9);
  box-shadow: 0 8px 22px rgba(31, 41, 55, 0.05);
  cursor: pointer;
  text-align: left;
  transition: transform 0.18s, box-shadow 0.18s;
}
.menu-item:hover {
  transform: translateY(-1px);
  box-shadow: 0 12px 26px rgba(31, 41, 55, 0.09);
}
.menu-icon {
  width: 38px;
  height: 38px;
  border-radius: 13px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex: none;
}
.menu-icon.green { background: #dcfce7; color: #16a34a; }
.menu-icon.blue { background: #dbeafe; color: #2563eb; }
.menu-icon.orange { background: #ffedd5; color: #ea580c; }
.menu-icon.purple { background: #ede9fe; color: #7c3aed; }
.menu-icon.red { background: #fee2e2; color: #dc2626; }
.menu-text {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 3px;
}
.menu-text .title {
  font-size: 14px;
  font-weight: 650;
}
.menu-text .sub {
  font-size: 12px;
  color: #94a3b8;
}
.arrow {
  color: #c0c4cc;
}
.logout {
  width: 100%;
  margin-top: 4px;
  border-radius: 14px;
}

.health-entry {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin: 12px 0;
  padding: 14px 16px;
  border-radius: 10px;
  background: #fff;
  color: #303133;
  text-decoration: none;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
}
.health-entry .arrow {
  color: #c0c4cc;
  font-size: 18px;
}

</style>
