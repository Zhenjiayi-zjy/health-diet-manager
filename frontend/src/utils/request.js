import axios from 'axios'
import { ElMessage } from 'element-plus'

/**
 * 统一约定（前后端已经对齐，不要再私自改）：
 * 后端返回：{ code, message, data }，HTTP 状态码恒为 200；
 * 本拦截器负责把信封拆掉，业务代码拿到的就是 data 本身。
 *
 *   const list = await request.get('/diet/list', { params: { date } })   // list 就是数组
 *   const stat = await request.get('/diet/stat', { params: { date } })   // stat 就是对象
 *
 * 千万不要再写 res.data.data / res.data.data.list 这类多取一层的写法。
 */

export const TOKEN_KEY = 'token'
export const USER_KEY = 'userInfo'

const service = axios.create({
  // 开发态（vite 5173）与生产态（后端 5000 同端口托管）都走 /api：
  // 开发时由 vite 代理转发到 Flask，生产时同源直接命中，不需要改任何代码。
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  timeout: 10000
})

// 请求拦截器：自动携带 Token
service.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem(TOKEN_KEY)
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

// 未登录 / token 过期：清空本地状态并回登录页
// 注意：这里不能用 import router，否则 router → views → request → router 形成循环依赖，
// 页面热更新或首次加载会报 "Cannot access 'XXX' before initialization"。
// 路由用的是 hash 模式，直接改 location.hash 效果完全一样。
function redirectToLogin(message) {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(USER_KEY)
  if (window.location.hash.indexOf('#/login') === -1) {
    ElMessage.warning(message || '登录已过期，请重新登录')
    window.location.hash = '#/login'
  }
}

// 同一条错误在极短时间内只弹一次，避免拦截器和页面 catch 各弹一次
let lastToast = { text: '', at: 0 }
function toastError(text) {
  const msg = text || '请求失败'
  const now = Date.now()
  if (msg === lastToast.text && now - lastToast.at < 800) return
  lastToast = { text: msg, at: now }
  ElMessage.error(msg)
}

// 响应拦截器
service.interceptors.response.use(
  (response) => {
    const res = response.data

    // 非信封结构（理论上不会出现）直接返回
    if (!res || typeof res !== 'object' || res.code === undefined) {
      return res
    }

    if (res.code === 200 || res.code === 0) {
      return res.data
    }

    // 关键修复：后端未登录/过期返回的是 HTTP 200 + body.code=401，
    // 原来的 error.response.status 分支永远不会触发，token 过期会一直停在页面上。
    if (Number(res.code) === 401) {
      redirectToLogin(res.message)
      return Promise.reject(new Error(res.message || '未登录'))
    }

    toastError(res.message)
    return Promise.reject(new Error(res.message || '请求失败'))
  },
  (error) => {
    const status = error.response?.status
    if (status === 401) {
      redirectToLogin('登录已过期，请重新登录')
    } else if (error.code === 'ECONNABORTED' || /timeout/i.test(error.message || '')) {
      toastError('请求超时，请确认后端服务已启动')
    } else if (!error.response) {
      toastError('连不上后端服务，请确认 http://127.0.0.1:5000 已启动')
    } else {
      toastError(error.response.data?.message || `请求失败（HTTP ${status}）`)
    }
    return Promise.reject(error)
  }
)

export default service
