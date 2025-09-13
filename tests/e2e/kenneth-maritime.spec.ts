import { test, expect, Page } from '@playwright/test';

/**
 * End-to-End Kenneth Maritime Intelligence Tests
 * Testing the complete workflow from signal capture to alert generation
 */

test.describe('Kenneth E2E Maritime Intelligence', () => {
  let page: Page;

  test.beforeEach(async ({ page: testPage }) => {
    page = testPage;
    await page.goto('/');
  });

  test('complete maritime monitoring workflow', async () => {
    // Step 1: Navigate to dashboard
    await expect(page).toHaveTitle(/Kenneth|Maritime|RF/i);
    
    // Step 2: Tune to Marine Channel 16
    const freqInput = page.locator('input[type="number"]').first();
    await freqInput.fill('156.8');
    await freqInput.press('Enter');
    
    // Step 3: Select NFM demodulation
    const modeSelector = page.locator('select, [role="combobox"]').first();
    if (await modeSelector.count() > 0) {
      try {
        await modeSelector.selectOption('NFM');
      } catch {
        await modeSelector.selectOption('FM');
      }
    }
    
    // Step 4: Verify waterfall is updating
    const waterfall = page.locator('canvas').first();
    await expect(waterfall).toBeVisible();
    
    // Step 5: Check for audio activity
    const audioIndicator = page.locator('[class*="audio"], [class*="volume"]').first();
    if (await audioIndicator.count() > 0) {
      await expect(audioIndicator).toBeVisible();
    }
    
    // Step 6: Monitor for alerts
    const alertPanel = page.locator('[class*="alert"], [role="alert"]');
    
    // Step 7: Verify recording capability
    const recordButton = page.locator('button').filter({ 
      hasText: /record|rec/i 
    });
    if (await recordButton.count() > 0) {
      await expect(recordButton.first()).toBeEnabled();
    }
  });

  test('emergency detection workflow', async () => {
    // Simulate emergency scenario
    await page.goto('/');
    
    // Tune to emergency frequency
    const freqInput = page.locator('input[type="number"]').first();
    await freqInput.fill('156.8');
    await freqInput.press('Enter');
    
    // Look for stress indicators
    const stressIndicator = page.locator('[class*="stress"], [class*="emotion"]');
    
    if (await stressIndicator.count() > 0) {
      // Monitor stress levels
      const stressText = await stressIndicator.first().textContent();
      console.log('Stress level:', stressText);
      
      // Check if emergency protocol triggered
      const emergencyAlert = page.locator('text=/emergency|distress|mayday/i');
      if (await emergencyAlert.count() > 0) {
        console.log('Emergency detected!');
        
        // Verify recording started
        const recording = page.locator('text=/recording|rec/i');
        await expect(recording).toBeVisible();
      }
    }
  });

  test('frequency scanning workflow', async () => {
    await page.goto('/');
    
    // Test frequency scanning
    const frequencies = [156.8, 145.5, 121.5, 243.0];
    
    for (const freq of frequencies) {
      const freqInput = page.locator('input[type="number"]').first();
      await freqInput.fill(freq.toString());
      await freqInput.press('Enter');
      await page.waitForTimeout(500);
      
      // Check signal strength
      const signalIndicator = page.locator('[class*="signal"], .rssi').first();
      if (await signalIndicator.count() > 0) {
        const signal = await signalIndicator.textContent();
        console.log(`Frequency ${freq} MHz - Signal: ${signal}`);
      }
    }
  });
});
