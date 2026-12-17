<template>
  <div class="profile-page">
    <h1>个人档案</h1>
    <TabBar />
    <router-link to="/profile/health" class="health-entry">
      <span>健康档案 · 每周热量统计</span>
      <span class="arrow">›</span>
    </router-link>
  </div>
</template>

<script setup>
import TabBar from '../components/TabBar.vue'
</script>

<style scoped>
.profile-page {
  padding: 20px;
  padding-bottom: 60px;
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
