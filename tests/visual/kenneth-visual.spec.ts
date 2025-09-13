import { test, expect } from '@playwright/test';

/**
 * Visual Regression Tests for Kenneth
 * Captures screenshots and compares against baselines
 */

test.describe('Kenneth Visual Regression', () => {
  
  test('desktop view', async ({ page }) => {
    await page.setViewportSize({ width: 1920, height: 1080 });
    await page.goto('http://localhost:4001');
    await page.waitForLoadState('networkidle');
    
    // Wait for waterfall animation to stabilize
    await page.waitForTimeout(2000);
    
    await expect(page).toHaveScreenshot('kenneth-desktop.png', {
      fullPage: true,
      animations: 'disabled',
      mask: [page.locator('canvas')] // Mask dynamic canvas
    });
  });

  test('mobile view', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 });
    await page.goto('http://localhost:4001');
    await page.waitForLoadState('networkidle');
    
    await expect(page).toHaveScreenshot('kenneth-mobile.png', {
      fullPage: true,
      animations: 'disabled',
      mask: [page.locator('canvas')]
    });
  });

  test('tablet view', async ({ page }) => {
    await page.setViewportSize({ width: 768, height: 1024 });
    await page.goto('http://localhost:4001');
    await page.waitForLoadState('networkidle');
    
    await expect(page).toHaveScreenshot('kenneth-tablet.png', {
      fullPage: true,
      animations: 'disabled',
      mask: [page.locator('canvas')]
    });
  });

  test('dark mode', async ({ page }) => {
    await page.goto('http://localhost:4001');
    
    // Toggle dark mode if available
    const darkModeToggle = page.locator('[aria-label="Toggle dark mode"], [class*="dark-mode"], [class*="theme"]');
    if (await darkModeToggle.count() > 0) {
      await darkModeToggle.first().click();
      await page.waitForTimeout(500);
    }
    
    await expect(page).toHaveScreenshot('kenneth-dark-mode.png', {
      fullPage: true,
      animations: 'disabled',
      mask: [page.locator('canvas')]
    });
  });

  test('control panel states', async ({ page }) => {
    await page.goto('http://localhost:4001');
    
    // Capture different UI states
    const states = [
      { name: 'idle', action: null },
      { name: 'hover-frequency', action: async () => {
        const freq = page.locator('[class*="freq"]').first();
        if (await freq.count() > 0) await freq.hover();
      }},
      { name: 'focus-input', action: async () => {
        const input = page.locator('input').first();
        if (await input.count() > 0) await input.focus();
      }}
    ];
    
    for (const state of states) {
      if (state.action) await state.action();
      await page.waitForTimeout(500);
      
      await expect(page.locator('body')).toHaveScreenshot(
        `kenneth-state-${state.name}.png`,
        { animations: 'disabled' }
      );
    }
  });
});
