import { test, expect, Page } from '@playwright/test';

/**
 * Performance Tests
 * Ensuring the RF toolkit meets latency and resource requirements
 */

test.describe('Performance Requirements', () => {
  let page: Page;

  test.beforeEach(async ({ page: testPage }) => {
    page = testPage;
    // Enable performance monitoring
    await page.coverage.startJSCoverage();
  });

  test.afterEach(async () => {
    await page.coverage.stopJSCoverage();
  });

  test('should load within 3 seconds', async () => {
    const startTime = Date.now();
    await page.goto('/');
    await page.waitForLoadState('networkidle');
    const loadTime = Date.now() - startTime;
    
    expect(loadTime).toBeLessThan(3000);
  });

  test('should maintain 30+ FPS waterfall', async () => {
    await page.goto('/');
    
    // Monitor frame rate
    const fps = await page.evaluate(() => {
      return new Promise<number>((resolve) => {
        let frames = 0;
        const startTime = performance.now();
        
        function countFrame() {
          frames++;
          if (performance.now() - startTime < 1000) {
            requestAnimationFrame(countFrame);
          } else {
            resolve(frames);
          }
        }
        requestAnimationFrame(countFrame);
      });
    });
    
    expect(fps).toBeGreaterThan(30);
  });

  test('should handle frequency changes quickly', async () => {
    await page.goto('/');
    const freqInput = page.locator('input[type="number"]').first();
    
    const startTime = Date.now();
    await freqInput.fill('145.5');
    await freqInput.press('Enter');
    
    // Wait for waterfall to update
    await page.waitForTimeout(100);
    const responseTime = Date.now() - startTime;
    
    expect(responseTime).toBeLessThan(500);
  });

  test('should not leak memory', async () => {
    await page.goto('/');
    
    // Get initial memory
    const initialMemory = await page.evaluate(() => {
      if ('memory' in performance) {
        return (performance as any).memory.usedJSHeapSize;
      }
      return 0;
    });
    
    // Perform operations
    for (let i = 0; i < 5; i++) {
      const freqInput = page.locator('input[type="number"]').first();
      await freqInput.fill(`${145 + i}`);
      await freqInput.press('Enter');
      await page.waitForTimeout(500);
    }
    
    // Check memory growth
    const finalMemory = await page.evaluate(() => {
      if ('memory' in performance) {
        return (performance as any).memory.usedJSHeapSize;
      }
      return 0;
    });
    
    const memoryGrowth = finalMemory - initialMemory;
    expect(memoryGrowth).toBeLessThan(50 * 1024 * 1024); // Less than 50MB growth
  });
});
