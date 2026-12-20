<template>
  <div class="login-page">
    <h2>用户登录</h2>
    <el-form
      ref="loginFormRef"
      :model="loginForm"
      :rules="loginRules"
      label-width="80px"
      @keyup.enter="handleLogin"
    >
      <el-form-item label="账号" prop="username">
        <el-input v-model="loginForm.username" placeholder="请输入账号" />
      </el-form-item>
      <el-form-item label="密码" prop="password">
        <el-input v-model="loginForm.password" type="password" placeholder="请输入密码" show-password />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" :loading="loading" @click="handleLogin">登录</el-button>
        <span class="tip">没有账号？<router-link to="/register">去注册</router-link></span>
      </el-form-item>
    </el-form>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { useRouter } from 'vue-router'
import request, { TOKEN_KEY, USER_KEY } from '@/utils/request'

const router = useRouter()
const loginFormRef = ref(null)
const loading = ref(false)

const loginForm = ref({
  username: '',
  password: ''
})

const loginRules = {
  username: [{ required: true, message: '请输入账号', trigger: 'blur' }],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码长度不能少于6位', trigger: 'blur' }
  ]
}

const handleLogin = async () => {
  try {
    await loginFormRef.value.validate()
  } catch {
    return // 表单校验不通过，Element Plus 自己会提示
  }

  loading.value = true
  try {
    // 拦截器已解包，data 就是 { token, user }
    const data = await request.post('/login', loginForm.value)
    localStorage.setItem(TOKEN_KEY, data?.token || '')
    localStorage.setItem(USER_KEY, JSON.stringify(data?.user || {}))
    ElMessage.success('登录成功')
    router.push('/home')
  } catch (err) {
    // 后端错误信息（如“用户名或密码错误”）已由拦截器弹出，这里不再重复提示
    console.error('登录失败：', err)
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  width: 400px;
  max-width: 92vw;
  margin: 120px auto 0;
  padding: 24px;
  background: #fff;
  border-radius: 10px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.06);
}
.login-page h2 {
  margin: 0 0 20px;
  text-align: center;
  font-size: 18px;
  color: #303133;
}
.tip {
  margin-left: 12px;
  font-size: 13px;
  color: #606266;
}
</style>
