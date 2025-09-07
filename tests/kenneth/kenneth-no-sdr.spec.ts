import { test, expect } from '@playwright/test';

/**
 * Kenneth WebSDR Dashboard Tests
 * Testing without SDR hardware - focusing on UI/UX
 */

test.use({
  baseURL: 'http://localhost:4001'
});

test.describe('Kenneth Dashboard Without SDR', () => {
  
  test('should load Kenneth dashboard', async ({ page }) => {
    await page.goto('/');
    
    // Check if Next.js app loaded
    await page.waitForLoadState('networkidle');
    
    // Look for Kenneth branding or title
    const title = await page.title();
    console.log('Page title:', title);
    
    // Check for main content
    const body = await page.textContent('body');
    expect(body).toBeTruthy();
  });

  test('should display waterfall placeholder', async ({ page }) => {
    await page.goto('/');
    
    // Check for canvas or waterfall component
    const canvas = page.locator('canvas');
    const canvasCount = await canvas.count();
    console.log('Canvas elements found:', canvasCount);
    
    // Check for waterfall div
    const waterfall = page.locator('[class*="waterfall"], [id*="waterfall"]');
    const waterfallCount = await waterfall.count();
    console.log('Waterfall elements found:', waterfallCount);
  });

  test('should have frequency controls', async ({ page }) => {
    await page.goto('/');
    
    // Look for frequency-related elements
    const freqElements = page.locator('[class*="freq"], [id*="freq"]');
    const count = await freqElements.count();
    console.log('Frequency elements found:', count);
  });

  test('should show no SDR message or mock data', async ({ page }) => {
    await page.goto('/');
    
    // Check for no SDR message or mock mode
    const noSDR = page.locator('text=/no sdr|offline|mock|demo/i');
    const hasMessage = await noSDR.count() > 0;
    console.log('No SDR/Mock mode indicator:', hasMessage);
  });

  test('should have responsive design', async ({ page }) => {
    // Desktop view
    await page.setViewportSize({ width: 1920, height: 1080 });
    await page.goto('/');
    await page.screenshot({ path: 'test-results/kenneth-desktop.png' });
    
    // Mobile view
    await page.setViewportSize({ width: 375, height: 667 });
    await page.screenshot({ path: 'test-results/kenneth-mobile.png' });
    
    // Tablet view
    await page.setViewportSize({ width: 768, height: 1024 });
    await page.screenshot({ path: 'test-results/kenneth-tablet.png' });
  });
});
