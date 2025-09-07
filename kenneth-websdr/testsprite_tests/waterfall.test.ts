import { test, expect } from '@playwright/test';

test.describe('Kenneth WebSDR - Waterfall Display', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:4000');
  });

  test('should display Kenneth title and mission statement', async ({ page }) => {
    // Check for the critical H1 title
    const title = await page.locator('h1');
    await expect(title).toHaveText('Kenneth');
    
    // Check for the mission statement subtitle
    const subtitle = await page.locator('text=Goals: 1. Detect bad actors, 2. Help those in distress');
    await expect(subtitle).toBeVisible();
  });

  test('should have waterfall display container', async ({ page }) => {
    // Check for waterfall display element
    const waterfall = await page.locator('[data-testid="waterfall-display"]');
    await expect(waterfall).toBeVisible();
  });

  test('should have frequency controls', async ({ page }) => {
    // Check for frequency input
    const freqInput = await page.locator('[data-testid="frequency-input"]');
    await expect(freqInput).toBeVisible();
    
    // Check for modulation selector
    const modSelector = await page.locator('[data-testid="modulation-select"]');
    await expect(modSelector).toBeVisible();
  });

  test('should connect to OpenWebRX backend', async ({ page }) => {
    // Check for connection status indicator
    const connectionStatus = await page.locator('[data-testid="connection-status"]');
    await expect(connectionStatus).toBeVisible();
    
    // Wait for connection (should show connected within 5 seconds)
    await expect(connectionStatus).toHaveText(/connected/i, { timeout: 5000 });
  });

  test('should display emotion meters', async ({ page }) => {
    // Check for stress meter
    const stressMeter = await page.locator('[data-testid="stress-meter"]');
    await expect(stressMeter).toBeVisible();
    
    // Check for panic meter
    const panicMeter = await page.locator('[data-testid="panic-meter"]');
    await expect(panicMeter).toBeVisible();
    
    // Check for exhaustion meter
    const exhaustionMeter = await page.locator('[data-testid="exhaustion-meter"]');
    await expect(exhaustionMeter).toBeVisible();
  });
});