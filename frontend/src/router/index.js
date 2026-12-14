import { createRouter, createWebHashHistory } from 'vue-router'

// 导入5个页面（新增Register导入）
import Login from '../views/Login.vue'
import Register from '../views/Register.vue'
import Home from '../views/Home.vue'
import DietRecord from '../views/DietRecord.vue'
import Profile from '../views/Profile.vue'

const routes = [
  { path: '/login', component: Login, name: 'login' },
  { path: '/register', component: Register, name: 'register' },
  { path: '/', component: Home, name: 'home' },
  { path: '/diet', component: DietRecord, name: 'diet' },
  { path: '/profile', component: Profile, name: 'profile' },
  {
    path: '/stat',
    name: 'DietStat',
    component: () => import('@/views/DietStat.vue'),
    meta: { requiresAuth: true, title: '热量统计' }
  }
]


const router = createRouter({
  history: createWebHashHistory(),
  routes
})

export default router

