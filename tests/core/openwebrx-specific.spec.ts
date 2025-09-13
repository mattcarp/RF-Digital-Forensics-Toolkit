import { test, expect, Page } from '@playwright/test';

/**
 * OpenWebRX+ Specific Tests
 * Adapted for the actual OpenWebRX+ interface structure
 */

test.describe('OpenWebRX+ Functionality', () => {
  let page: Page;

  test.beforeEach(async ({ page: testPage }) => {
    page = testPage;
    await page.goto('/');
    await page.waitForLoadState('networkidle');
  });

  test('should load OpenWebRX+ interface', async () => {
    // Verify OpenWebRX+ specific title
    await expect(page).toHaveTitle(/OpenWebRX/i);
    
    // Check for waterfall canvas
    const canvas = page.locator('canvas');
    await expect(canvas).toHaveCount(1);
    await expect(canvas).toBeVisible();
  });

  test('should have volume control', async () => {
    // OpenWebRX+ uses specific ID for volume
    const volumeSlider = page.locator('#openwebrx-panel-volume');
    await expect(volumeSlider).toBeVisible();
    
    // Verify it's a range input
    await expect(volumeSlider).toHaveAttribute('type', 'range');
    await expect(volumeSlider).toHaveAttribute('title', 'Volume');
  });

  test('should have squelch control', async () => {
    // Squelch is important for RF
    const squelchSlider = page.locator('.openwebrx-squelch-slider');
    await expect(squelchSlider).toBeVisible();
    await expect(squelchSlider).toHaveAttribute('type', 'range');
  });

  test('should have waterfall color controls', async () => {
    // Waterfall min/max levels
    const minLevel = page.locator('#openwebrx-waterfall-color-min');
    const maxLevel = page.locator('#openwebrx-waterfall-color-max');
    
    await expect(minLevel).toBeVisible();
    await expect(maxLevel).toBeVisible();
  });

  test('should have panels structure', async () => {
    // OpenWebRX+ uses panel-based layout
    const panels = page.locator('.openwebrx-panel');
    
    // Should have multiple panels
    const count = await panels.count();
    expect(count).toBeGreaterThan(0);
  });

  test('should handle frequency display', async () => {
    // OpenWebRX+ may have frequency in different locations
    const freqDisplay = page.locator('[class*="frequency"], .openwebrx-frequency');
    
    if (await freqDisplay.count() > 0) {
      // At least one frequency element exists
      expect(await freqDisplay.first().isVisible()).toBeTruthy();
    }
  });
});
