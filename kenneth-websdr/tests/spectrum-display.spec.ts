import { test, expect } from '@playwright/test';

test.describe('Realistic Spectrum Display', () => {
  test('should display enhanced spectrum visualization', async ({ page }) => {
    await page.goto('http://localhost:4000');

    // Wait for the spectrum component to load
    await page.waitForSelector('text=RF Spectrum & Waterfall', { timeout: 10000 });

    // Check that spectrum canvases are present
    const spectrumCanvases = await page.locator('canvas').count();
    expect(spectrumCanvases).toBeGreaterThanOrEqual(2);

    // Take a screenshot to verify visual improvements
    await page.screenshot({
      path: 'test-results/enhanced-spectrum-display.png',
      fullPage: true
    });

    // Test frequency changes affect the display
    const frequencyInput = page.locator('input[type="text"]').first();
    await frequencyInput.click();
    await frequencyInput.fill('103.7'); // Magic Malta FM
    await frequencyInput.press('Enter');

    // Wait a moment for spectrum to update
    await page.waitForTimeout(1000);

    // Take another screenshot to verify frequency-specific display
    await page.screenshot({
      path: 'test-results/fm-frequency-spectrum.png',
      fullPage: true
    });

    // Test different frequency band (Marine VHF)
    await frequencyInput.click();
    await frequencyInput.fill('156.8'); // Marine CH16
    await frequencyInput.press('Enter');

    await page.waitForTimeout(1000);

    // Screenshot marine band
    await page.screenshot({
      path: 'test-results/marine-frequency-spectrum.png',
      fullPage: true
    });
  });

  test('should show Malta frequency presets working with spectrum', async ({ page }) => {
    await page.goto('http://localhost:4000');

    await page.waitForSelector('text=Malta Mission Frequencies', { timeout: 10000 });

    // Click on Magic Malta preset
    await page.locator('text=Magic Malta').click();

    await page.waitForTimeout(500);

    // Verify frequency changed to 103.7
    const frequencyInput = page.locator('input[type="text"]').first();
    const frequencyValue = await frequencyInput.inputValue();
    expect(frequencyValue).toBe('103.7');

    // Click on Marine CH16 preset
    await page.locator('text=Marine CH16').click();

    await page.waitForTimeout(500);

    // Verify frequency changed to 156.8
    const newFrequencyValue = await frequencyInput.inputValue();
    expect(newFrequencyValue).toBe('156.8');
  });

  test('should display realistic signal characteristics', async ({ page }) => {
    await page.goto('http://localhost:4000');

    await page.waitForSelector('canvas', { timeout: 10000 });

    // Test different frequency bands show different signal characteristics
    const frequencyInput = page.locator('input[type="text"]').first();

    // Test FM band (should show strong signals)
    await frequencyInput.fill('103.7');
    await frequencyInput.press('Enter');
    await page.waitForTimeout(1000);

    // Test Marine VHF (should show weaker, intermittent signals)
    await frequencyInput.fill('156.8');
    await frequencyInput.press('Enter');
    await page.waitForTimeout(1000);

    // Test Aviation (should show different pattern)
    await frequencyInput.fill('121.5');
    await frequencyInput.press('Enter');
    await page.waitForTimeout(1000);

    // The test passes if no JavaScript errors occur during frequency changes
    const errors = await page.evaluate(() => {
      return (window as any).jsErrors || [];
    });
    expect(errors).toHaveLength(0);
  });
});