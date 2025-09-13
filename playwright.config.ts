import { defineConfig, devices } from '@playwright/test';

/**
 * Playwright Configuration for RF Digital Forensics Toolkit
 * Fixed configuration with proper paths and no conflicts
 */
export default defineConfig({
  testDir: './tests',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 1 : undefined,
  
  // Fixed reporter configuration - no path conflicts
  reporter: [
    ['html', { outputFolder: 'playwright-report' }],
    ['list']
  ],
  
  // Fixed output directory
  outputDir: 'test-results',
  
  use: {
    // RF applications need stable timing
    actionTimeout: 30000,
    navigationTimeout: 30000,
    
    // Capture everything for RF debugging
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
    trace: 'on-first-retry',
    
    // Base URL for local testing
    baseURL: 'http://localhost:8073',
  },

  // Test different scenarios
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
    {
      name: 'webkit', 
      use: { ...devices['Desktop Safari'] },
    },
    {
      name: 'performance',
      use: { 
        ...devices['Desktop Chrome'],
        launchOptions: {
          args: ['--enable-gpu-benchmarking', '--enable-webgl']
        }
      },
    },
  ],

  // Disabled web servers for now - we'll run manually
  // webServer: [
  //   {
  //     command: 'cd kenneth-websdr && npm run dev',
  //     port: 3000,
  //     reuseExistingServer: !process.env.CI,
  //   },
  //   {
  //     command: 'python3 -m http.server 8073',
  //     port: 8073,
  //     reuseExistingServer: !process.env.CI,
  //   }
  // ],
});
