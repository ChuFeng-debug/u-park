import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

// Tests du front : composants rendus dans un DOM simulé (jsdom).
export default defineConfig({
  plugins: [react()],
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
  },
})
