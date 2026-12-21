import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    host: '127.0.0.1',
    port: 5205,
    watch: {
      ignored: ['**/.*tmpdir/**', '**/*.tmp'],
    },
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8206',
        changeOrigin: true,
      },
      '/portraits': {
        target: 'http://127.0.0.1:8206',
        changeOrigin: true,
      },
      '/avatars': {
        target: 'http://127.0.0.1:8206',
        changeOrigin: true,
      },
      '/gallery-assets': {
        target: 'http://127.0.0.1:8206',
        changeOrigin: true,
      },
      '/role-day-assets': {
        target: 'http://127.0.0.1:8206',
        changeOrigin: true,
      },
    },
  },
  build: {
    outDir: 'dist',
    sourcemap: false,
  },
})
