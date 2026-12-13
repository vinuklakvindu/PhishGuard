/// <reference types="vitest/config" />
import react from '@vitejs/plugin-react';
import { defineConfig, loadEnv } from 'vite';
import { fileURLToPath } from 'node:url';

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '');
  return {
    plugins: [react()],
    // The Content Security Policy forbids data: URLs, so assets are never inlined.
    build: { assetsInlineLimit: 0 },
    resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
    server: {
      port: 5173,
      // Same origin in development, so the refresh cookie behaves as it does in production.
      proxy: { '/api': env.API_PROXY_TARGET || 'http://localhost:5000' },
    },
    test: { environment: 'jsdom', setupFiles: './src/test/setup.ts', css: false },
  };
});
