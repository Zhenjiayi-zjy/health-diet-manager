<template>
  <nav class="tab-bar">
    <router-link v-for="tab in tabs" :key="tab.to" :to="tab.to" class="tab-item">
      <AppIcon :name="tab.icon" :size="21" />
      <span>{{ tab.label }}</span>
    </router-link>
  </nav>
</template>

<script setup>
import AppIcon from './AppIcon.vue'

const tabs = [
  { to: '/home', label: '首页', icon: 'home' },
  { to: '/diet', label: '记录', icon: 'diet' },
  { to: '/stat', label: '统计', icon: 'chart' },
  { to: '/profile', label: '我的', icon: 'user' },
]
</script>

<style scoped>
.tab-bar {
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  height: 58px;
  display: flex;
  background: rgba(255, 255, 255, 0.94);
  backdrop-filter: blur(12px);
  border-top: 1px solid #edf0f5;
  box-shadow: 0 -4px 18px rgba(31, 45, 61, 0.06);
  z-index: 100;
}
.tab-item {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 3px;
  color: #9aa3b2;
  text-decoration: none;
  font-size: 11px;
  transition: color 0.2s, transform 0.2s;
}
.tab-item.router-link-active {
  color: #3b82f6;
  font-weight: 600;
}
.tab-item.router-link-active :deep(svg) {
  transform: translateY(-1px) scale(1.06);
}
</style>
