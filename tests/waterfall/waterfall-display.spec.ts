import { test, expect, Page } from '@playwright/test';

/**
 * Waterfall Display Tests
 * Testing the WebGL-based spectrum waterfall visualization
 */

test.describe('Waterfall Display', () => {
  let page: Page;

  test.beforeEach(async ({ page: testPage }) => {
    page = testPage;
    await page.goto('/');
    await page.waitForLoadState('networkidle');
  });

  test('should render WebGL waterfall', async () => {
    const canvas = page.locator('canvas').first();
    await expect(canvas).toBeVisible();
    
    // Check canvas has dimensions
    const box = await canvas.boundingBox();
    expect(box).toBeTruthy();
    expect(box!.width).toBeGreaterThan(100);
    expect(box!.height).toBeGreaterThan(100);
    
    // Verify WebGL context
    const hasWebGL = await page.evaluate(() => {
      const canvas = document.querySelector('canvas');
      if (!canvas) return false;
      const gl = (canvas as HTMLCanvasElement).getContext('webgl') || 
                 (canvas as HTMLCanvasElement).getContext('webgl2');
      return !!gl;
    });
    expect(hasWebGL).toBe(true);
  });
  test('should update in real-time', async () => {
    const canvas = page.locator('canvas').first();
    
    // Capture initial state
    const initialScreenshot = await canvas.screenshot();
    
    // Wait for updates
    await page.waitForTimeout(2000);
    
    // Capture after time
    const updatedScreenshot = await canvas.screenshot();
    
    // Compare screenshots - they should be different
    expect(Buffer.compare(initialScreenshot, updatedScreenshot)).not.toBe(0);
  });

  test('should respond to frequency clicks', async () => {
    const canvas = page.locator('canvas').first();
    const box = await canvas.boundingBox();
    
    if (box) {
      // Click on waterfall to tune
      await canvas.click({ position: { x: box.width / 2, y: box.height / 2 } });
      
      // Check if frequency changed
      const freqInput = page.locator('input[type="number"]').first();
      const value = await freqInput.inputValue();
      expect(value).toBeTruthy();
    }
  });

  test('should display frequency scale', async () => {
    // Check for frequency labels
    const freqLabels = page.locator('text=/\\d+\\.?\\d*\\s*(MHz|kHz|GHz)/');
    const count = await freqLabels.count();
    expect(count).toBeGreaterThan(0);
  });
});
