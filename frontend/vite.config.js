import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { resolve } from 'path'

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': resolve(__dirname, 'src')
    }
  },
  test: {
    include: ['src/**/*.spec.js'],
    environment: 'node'
  },
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://10.162.215.159:5000', // 后端地址，按你后端实际改
        changeOrigin: true
      }
    }
  }
})


