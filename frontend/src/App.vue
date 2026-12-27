<template>
  <!-- 路由页面显示在这里 -->
  <router-view />
</template>

<script setup>
</script>

<style>
:root {
  --hdm-primary: #3b82f6;
  --hdm-green: #22c55e;
  --hdm-orange: #f59e0b;
  --hdm-red: #ef4444;
  --hdm-text: #1f2937;
  --hdm-muted: #8a94a6;
  --hdm-card-radius: 18px;
}

* {
  box-sizing: border-box;
}

html,
body {
  margin: 0;
  min-height: 100%;
  color: var(--hdm-text);
  background:
    radial-gradient(circle at 12% -8%, rgba(59, 130, 246, 0.14), transparent 34%),
    radial-gradient(circle at 92% 0%, rgba(34, 197, 94, 0.12), transparent 30%),
    #f5f7fb;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC",
    "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
}

#app {
  min-height: 100vh;
}

.el-card {
  border: 1px solid rgba(226, 232, 240, 0.9);
  border-radius: var(--hdm-card-radius) !important;
  box-shadow: 0 10px 30px rgba(31, 41, 55, 0.06) !important;
}

.el-button--primary {
  --el-button-bg-color: var(--hdm-primary);
  --el-button-border-color: var(--hdm-primary);
  --el-button-hover-bg-color: #2563eb;
  --el-button-hover-border-color: #2563eb;
  border-radius: 12px;
}

.el-button {
  border-radius: 11px;
}

.el-tag {
  border-radius: 999px;
}

.el-progress-bar__outer {
  border-radius: 999px;
}

@media (max-width: 480px) {
  .el-card {
    border-radius: 16px !important;
  }
}
</style>
