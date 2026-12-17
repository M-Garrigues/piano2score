import { svelte } from '@sveltejs/vite-plugin-svelte'
import { defineConfig } from 'vitest/config'

// Ports surchargeables (plusieurs serveurs de dev en parallèle) : VITE_PORT, API_PORT.
const port = Number(process.env.VITE_PORT ?? 5173)
const api = Number(process.env.API_PORT ?? 8787)

export default defineConfig({
  plugins: [svelte()],
  server: { port, strictPort: true, proxy: { '/api': `http://localhost:${api}` } },
  test: { include: ['src/**/*.test.ts'] },
})
