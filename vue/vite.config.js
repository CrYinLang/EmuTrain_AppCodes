import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 35661,
    // 默认只监听本机，需要局域网访问时用 VITE_DEV_HOST / VITE_ALLOWED_HOSTS 显式放开
    host: process.env.VITE_DEV_HOST || '127.0.0.1',
    allowedHosts: (process.env.VITE_ALLOWED_HOSTS || '')
      .split(',')
      .map((h) => h.trim())
      .filter(Boolean),
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true,
      },
      '/assets': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true,
      },
    },
  },
})
