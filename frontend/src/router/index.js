import { createRouter, createWebHashHistory } from 'vue-router'
import Login from '@/views/Login.vue'
import Register from '@/views/Register.vue'
import Home from '@/views/Home.vue'
import DietRecord from '@/views/DietRecord.vue'
import Profile from '@/views/Profile.vue'
// 你的健康档案页面
import HealthProfile from '@/views/HealthProfile.vue'

const routes = [
  { path: '/', redirect: '/home' },
  { path: '/login', component: Login, name: 'login' },
  { path: '/register', component: Register, name: 'register' },
  { path: '/home', component: Home, name: 'home' },
  { path: '/diet', component: DietRecord, name: 'diet' },
  { path: '/profile', component: Profile, name: 'profile' },
  {
    path: '/stat',
    name: 'DietStat',
    component: () => import('@/views/DietStat.vue'),
    meta: { requiresAuth: true, title: '热量统计' }
  },
  // ✅你的健康档案路由
  { path: '/profile/health', component: HealthProfile, name: 'healthProfile' }
]

const router = createRouter({
  history: createWebHashHistory(),
  routes
})

// 路由守卫：登录拦截
router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('token')
  // 白名单：不用登录就能访问
  const whiteList = ['/login', '/register']
  if (token) {
    // 已登录，所有页面放行
    next()
  } else {
    // 未登录：白名单页面放行，其他页面强制跳登录
    whiteList.includes(to.path) ? next() : next('/login')
  }
})

export default router
