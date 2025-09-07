import { test, expect, Page } from '@playwright/test';

/**
 * Core WebSDR Functionality Tests
 * Testing the fundamental RF capture and display capabilities
 */

test.describe('WebSDR Core Functionality', () => {
  let page: Page;

  test.beforeEach(async ({ page: testPage }) => {
    page = testPage;
    await page.goto('/');
  });

  test('should load WebSDR interface', async () => {
    // Verify core UI elements exist
    await expect(page).toHaveTitle(/SDR|WebSDR|Kenneth/i);
    
    // Check for essential controls
    const frequencyInput = page.locator('input[type="number"], input.frequency');
    await expect(frequencyInput).toBeVisible();
    
    // Verify waterfall canvas
    const waterfall = page.locator('canvas').first();
    await expect(waterfall).toBeVisible();
  });

  test('should display operational status', async () => {
    // Look for status indicators
    const status = page.locator('[role="status"], .status, .operational');
    await expect(status).toBeVisible();
    
    // Verify no error states
    const errors = page.locator('.error, .alert-danger, [role="alert"]');
    const errorCount = await errors.count();
    expect(errorCount).toBe(0);
  });

  test('should have frequency control', async () => {
    const freqInput = page.locator('input').filter({ 
      hasText: /freq|mhz|khz/i 
    }).or(page.locator('input[type="number"]')).first();
    
    // Test frequency input
    await freqInput.fill('156.8');
    await page.keyboard.press('Enter');
    
    // Verify frequency changed
    const value = await freqInput.inputValue();
    expect(value).toContain('156');
  });

  test('should have audio controls', async () => {
    // Check for volume control
    const volumeControl = page.locator('input[type="range"], .volume-control');
    await expect(volumeControl).toBeVisible();
    
    // Check for mute button
    const muteButton = page.locator('button').filter({ 
      hasText: /mute|audio|volume/i 
    }).or(page.locator('[aria-label*="mute"]')).first();
    await expect(muteButton).toBeVisible();
  });
});
