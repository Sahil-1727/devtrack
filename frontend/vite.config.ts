import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  base: '/static/react/',
  build: {
    outDir: '../app/static/react',
    emptyOutDir: true,
    manifest: true,
    rollupOptions: { input: 'src/main.tsx' },
  },
  server: { port: 5173, strictPort: true, cors: { origin: 'http://127.0.0.1:5000' } },
})
