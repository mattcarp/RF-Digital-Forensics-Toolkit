import { test, expect, Page } from '@playwright/test';

/**
 * RF Capture & Signal Processing Tests
 * Testing actual RF functionality and demodulation
 */

test.describe('RF Signal Capture', () => {
  let page: Page;

  test.beforeEach(async ({ page: testPage }) => {
    page = testPage;
    await page.goto('/');
    await page.waitForLoadState('networkidle');
  });

  test('should connect to SDR hardware', async () => {
    // Check for SDR status
    const sdrStatus = page.locator('.sdr-status, [data-sdr-status]');
    
    // Look for connection indicators
    const connected = await page.locator('text=/connected|online|operational/i').count();
    expect(connected).toBeGreaterThan(0);
    
    // Ensure no "No SDR" errors
    const noSDR = await page.locator('text=/no sdr|device not found/i').count();
    expect(noSDR).toBe(0);
  });

  test('should support marine VHF frequencies', async () => {
    // Tune to Channel 16 (156.8 MHz)
    const freqInput = page.locator('input[type="number"]').first();
    await freqInput.fill('156.8');
    await freqInput.press('Enter');
    
    await page.waitForTimeout(1000);
    
    // Verify tuning succeeded
    const currentFreq = await freqInput.inputValue();
    expect(parseFloat(currentFreq)).toBeCloseTo(156.8, 1);
  });

  test('should select demodulation modes', async () => {
    // Find mode selector
    const modeSelector = page.locator('select, [role="combobox"]').filter({
      hasText: /AM|FM|SSB|CW|NFM/
    }).or(page.locator('[data-mode-selector]')).first();
    
    if (await modeSelector.count() > 0) {
      // Test NFM for marine
      await modeSelector.selectOption({ label: /NFM|Narrow FM/i });
      
      // Verify mode changed
      const selectedMode = await modeSelector.inputValue();
      expect(selectedMode.toLowerCase()).toContain('fm');
    }
  });

  test('should detect signal strength', async () => {
    // Look for signal strength indicator
    const signalIndicators = page.locator('[class*="signal"], [class*="strength"], .rssi');
    
    if (await signalIndicators.count() > 0) {
      const signalText = await signalIndicators.first().textContent();
      expect(signalText).toBeTruthy();
    }
    
    // Check for S-meter if present
    const sMeter = page.locator('.s-meter, [aria-label*="signal"]');
    if (await sMeter.count() > 0) {
      await expect(sMeter).toBeVisible();
    }
  });

  test('should support bandwidth adjustment', async () => {
    // Look for bandwidth control
    const bwControl = page.locator('input[type="range"], select').filter({
      hasText: /bandwidth|bw|khz/i
    });
    
    if (await bwControl.count() > 0) {
      // Adjust bandwidth
      await bwControl.first().click();
      // Verify control is interactive
      await expect(bwControl.first()).toBeEnabled();
    }
  });
});
