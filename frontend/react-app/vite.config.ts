import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  base: '/ui/',
  server: {
    host: '127.0.0.1',
    port: 5173,
    strictPort: true,
    proxy: {
      '/api': 'http://127.0.0.1:8005',
      '/health': 'http://127.0.0.1:8005',
      '/metrics': 'http://127.0.0.1:8005',
      '/ready': 'http://127.0.0.1:8005',
    },
  },
})