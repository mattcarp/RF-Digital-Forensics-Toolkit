import { test, expect } from '@playwright/test';

test.describe('Kenneth RF Forensics UI', () => {
  test.beforeEach(async ({ page }) => {
    // Navigate to the application
    await page.goto('http://localhost:4000');
    
    // Wait for the page to load
    await page.waitForSelector('h1:has-text("Kenneth")');
  });

  test('should display mission identity correctly', async ({ page }) => {
    // Check title
    await expect(page.locator('h1')).toHaveText('Kenneth');
    
    // Check mission statement
    await expect(page.locator('text=Goals: 1. Detect bad actors, 2. Help those in distress')).toBeVisible();
    
    // Check operational status
    await expect(page.locator('text=Kenneth RF Forensics - Operational')).toBeVisible();
  });

  test('should have working frequency controls', async ({ page }) => {
    // Check initial frequency
    await expect(page.locator('text=156.8 MHz ± 1.0 MHz')).toBeVisible();
    
    // Click Aviation Emergency button
    await page.click('button:has-text("Aviation Emergency")');
    
    // Wait for frequency to update
    await page.waitForTimeout(500);
    
    // Check frequency changed to 121.5 MHz
    await expect(page.locator('text=121.5 MHz ± 1.0 MHz')).toBeVisible();
  });

  test('should display alert system', async ({ page }) => {
    // Check distress alert
    await expect(page.locator('text=Weak signal detected on 156.800 MHz')).toBeVisible();
    await expect(page.locator('text=DISTRESS').first()).toBeVisible();
    
    // Check threat alert
    await expect(page.locator('text=Encrypted transmission on 450.125 MHz')).toBeVisible();
    await expect(page.locator('text=THREAT').first()).toBeVisible();
  });

  test('should have mission status indicators', async ({ page }) => {
    // Check mission status panel
    await expect(page.locator('text=Mission Status')).toBeVisible();
    
    // Check indicators
    await expect(page.locator('text=Threats Detected')).toBeVisible();
    await expect(page.locator('text=Distress Calls')).toBeVisible();
    await expect(page.locator('text=Active Monitors')).toBeVisible();
    await expect(page.locator('text=Recording')).toBeVisible();
    await expect(page.locator('text=REC')).toBeVisible();
  });

  test('should have frequency presets for Malta', async ({ page }) => {
    // Check Malta frequency presets
    await expect(page.locator('text=Malta Frequencies')).toBeVisible();
    await expect(page.locator('text=Magic Malta')).toBeVisible();
    await expect(page.locator('text=Calypso Radio')).toBeVisible();
    await expect(page.locator('text=Marine CH16')).toBeVisible();
    await expect(page.locator('text=Aviation Guard')).toBeVisible();
  });

  test('should switch between tabs', async ({ page }) => {
    // Click Spectrum tab
    await page.click('button:has-text("Spectrum")');
    await expect(page.locator('text=Real-time Spectrum Analysis')).toBeVisible();
    
    // Click Analysis tab
    await page.click('button:has-text("Analysis")');
    await expect(page.locator('text=Signal Analysis & Forensics')).toBeVisible();
    
    // Click back to Waterfall
    await page.click('button:has-text("Waterfall")');
    await expect(page.locator('text=RF Spectrum Waterfall')).toBeVisible();
  });

  test('should have action buttons', async ({ page }) => {
    // Check for Open OpenWebRX+ button
    await expect(page.locator('button:has-text("Open OpenWebRX+")')).toBeVisible();
    
    // Check for API Documentation button
    await expect(page.locator('button:has-text("API Documentation")')).toBeVisible();
    
    // Check for Export Recording button
    await expect(page.locator('button:has-text("Export Recording")')).toBeVisible();
  });

  test('frequency input should accept manual entry', async ({ page }) => {
    // Find the frequency input (in the FrequencyControl component)
    const frequencyInput = page.locator('input[type="text"]').first();
    
    // Clear and enter new frequency
    await frequencyInput.click();
    await frequencyInput.fill('103.7');
    await frequencyInput.press('Enter');
    
    // Wait for update
    await page.waitForTimeout(500);
    
    // The frequency should be updated in the waterfall display
    const waterfallText = await page.locator('.bg-gray-900 >> text=/\\d+\\.\\d+ MHz ±/').textContent();
    expect(waterfallText).toContain('103.7');
  });
});

test.describe('Kenneth Performance', () => {
  test('should load quickly', async ({ page }) => {
    const startTime = Date.now();
    await page.goto('http://localhost:4000');
    await page.waitForSelector('h1:has-text("Kenneth")');
    const loadTime = Date.now() - startTime;
    
    // Page should load in under 3 seconds
    expect(loadTime).toBeLessThan(3000);
  });

  test('should handle WebSocket connection gracefully', async ({ page }) => {
    await page.goto('http://localhost:4000');
    
    // Check that "Connecting..." status is shown
    await expect(page.locator('text=Connecting...')).toBeVisible();
    
    // App should continue working even without WebSocket
    await page.click('button:has-text("Malta FM")');
    await page.waitForTimeout(500);
    
    // UI should still be responsive
    await expect(page.locator('text=103.7 MHz')).toBeVisible();
  });
});