<template>
  <!-- 轻量内联图标：不依赖图标字体或外网 CDN，离线演示也不会缺图标 -->
  <svg
    class="app-icon"
    :width="size"
    :height="size"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="1.8"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
  >
    <path v-for="(d, index) in paths" :key="index" :d="d" />
  </svg>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  name: { type: String, required: true },
  size: { type: [Number, String], default: 20 }
})

const ICONS = {
  home: [
    'M3.5 10.8 12 3.5l8.5 7.3',
    'M5.5 9.5V20h13V9.5',
    'M9.5 20v-5.5h5V20'
  ],
  diet: [
    'M4 11h16a8 8 0 0 1-16 0Z',
    'M8 7.5c0-1.4 1-1.8 1-3',
    'M12 7.5c0-1.4 1-1.8 1-3',
    'M3 20h18'
  ],
  chart: [
    'M4 20h16',
    'M7 17v-6',
    'M12 17V5',
    'M17 17v-9'
  ],
  user: [
    'M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8Z',
    'M4.5 20.5c1.4-3.8 13.6-3.8 15 0'
  ],
  leaf: [
    'M5 19c0-8.3 5.7-14 15-14 0 9.3-5.7 15-14 15-.4 0-.7 0-1-.1Z',
    'M5 19c3.2-5.2 7.4-8.6 12-10.5'
  ],
  lock: [
    'M6 10.5h12a1.5 1.5 0 0 1 1.5 1.5v7A1.5 1.5 0 0 1 18 20.5H6A1.5 1.5 0 0 1 4.5 19v-7A1.5 1.5 0 0 1 6 10.5Z',
    'M8 10.5V7a4 4 0 0 1 8 0v3.5',
    'M12 14.5v2.5'
  ],
  edit: [
    'M4 20h4.2L19.3 8.9a2 2 0 0 0-2.8-2.8L5.4 17.2 4 20Z',
    'M14.8 6.8l2.8 2.8'
  ],
  arrow: ['M9 5l7 7-7 7'],
  plus: ['M12 5v14', 'M5 12h14'],
  fire: [
    'M12 3c1 3-1.5 4.5-2.8 6.2C8 11.2 7 12.8 7 14.5A5 5 0 0 0 17 14.5c0-2-1-3.5-2-4.7-.3 1-1 1.7-2 2 .5-2.8-.2-5.8-1-8.8Z'
  ],
  target: [
    'M12 20a8 8 0 1 0 0-16 8 8 0 0 0 0 16Z',
    'M12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8Z',
    'M12 12h.01'
  ],
  spark: [
    'M12 4l1.8 5.2L19 11l-5.2 1.8L12 18l-1.8-5.2L5 11l5.2-1.8L12 4Z',
    'M19 16l.7 2 2 .7-2 .7-.7 2-.7-2-2-.7 2-.7.7-2Z'
  ],
  check: ['M5 12.5l4.2 4.2L19 7'],
  warning: [
    'M12 4 2.8 20h18.4L12 4Z',
    'M12 10v4.5',
    'M12 17.5h.01'
  ],
  bowl: [
    'M4 12h16a8 8 0 0 1-16 0Z',
    'M7 12c0-2 1.5-3 3-3',
    'M12 12c0-2 1.5-3 3-3'
  ]
}

const paths = computed(() => ICONS[props.name] || ICONS.spark)
</script>

<style scoped>
.app-icon {
  flex: none;
  vertical-align: middle;
}
</style>
