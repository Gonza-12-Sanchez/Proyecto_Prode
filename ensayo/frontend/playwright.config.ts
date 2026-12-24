import { defineConfig } from '@playwright/test';

export default defineConfig({
  use: {
    baseURL: 'http://127.0.0.1:5173',
  },
  webServer: {
    command: 'npm run dev -- --strictPort',
    url: 'http://127.0.0.1:5173/@vite/client',
    reuseExistingServer: true,
    env: {
      VITE_C02_VAPID_PUBLIC_KEY: 'BDV9VlW0wVRJFnsZe2-GUmtCxY4GgXS2xrx5aa8X-xqTy91cXGkAjnJ6OaqdHVuxp0K0YOHxCX77cOFlaTBugMA',
    },
  },
});
