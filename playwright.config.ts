import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './tests/e2e',
  use: {
    baseURL: 'http://127.0.0.1:8501',
    headless: true,
  },
  webServer: {
    command: 'python -m streamlit run tests/demo_app.py --server.headless=true --server.port=8501',
    url: 'http://127.0.0.1:8501',
    reuseExistingServer: true,
    timeout: 120000,
  },
});
