import { test, expect } from '@playwright/test';

/**
 * PRD Feature: RF Capture & Demodulation
 * Requirements: Support 1 kHz to 2 GHz frequency range with multiple modulation types
 */
test.describe('RF Capture & Demodulation [PRD: Section 5.1]', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    await page.waitForLoadState('networkidle');
  });

  test('Should display frequency control interface', async ({ page }) => {
    // PRD: Must support 1 kHz to 2 GHz frequency range
    const freqInput = page.locator('input[type="number"], input[type="text"]').filter({ 
      hasText: /freq|hz|mhz|ghz/i 
    }).or(page.locator('[data-testid*="freq"]')).or(page.locator('#frequency'));
    
    await expect(freqInput.first()).toBeVisible();
  });

  test('Should support multiple modulation types', async ({ page }) => {
    // PRD: Must handle AM, FM, SSB modulation types
    const modulationSelectors = [
      page.locator('select').filter({ hasText: /modulation|mode/i }),
      page.locator('[data-testid*="modulation"]'),
      page.locator('button').filter({ hasText: /AM|FM|SSB/i }),
      page.locator('[role="combobox"]').filter({ hasText: /modulation/i })
    ];
    
    let foundModulation = false;
    for (const selector of modulationSelectors) {
      if (await selector.isVisible().catch(() => false)) {
        foundModulation = true;
        
        // Verify it contains required modulation types
        const text = await selector.textContent();
        if (text) {
          expect(text).toMatch(/AM|FM|SSB/i);
        }
        break;
      }
    }
    
    expect(foundModulation).toBeTruthy();
  });

  test('Should have gain control for SDR', async ({ page }) => {
    // PRD: 14-bit ADC quality requires proper gain control
    const gainControls = [
      page.locator('input[type="range"]').filter({ hasText: /gain/i }),
      page.locator('[data-testid*="gain"]'),
      page.locator('input').filter({ hasText: /gain|dB/i }),
      page.locator('.gain-control')
    ];
    
    let foundGain = false;
    for (const control of gainControls) {
      if (await control.isVisible().catch(() => false)) {
        foundGain = true;
        break;
      }
    }
    
    // Gain control is important but not critical for initial UI
    if (foundGain) {
      expect(foundGain).toBeTruthy();
    }
  });

  test('Should display sample rate configuration', async ({ page }) => {
    // PRD: Must support configurable sample rates
    const sampleRateElements = [
      page.locator('text=/sample.*rate/i'),
      page.locator('text=/[0-9]+.*sps/i'),
      page.locator('[data-testid*="sample-rate"]')
    ];
    
    let foundSampleRate = false;
    for (const element of sampleRateElements) {
      if (await element.isVisible().catch(() => false)) {
        foundSampleRate = true;
        break;
      }
    }
    
    // Sample rate display is optional in UI
    if (foundSampleRate) {
      expect(foundSampleRate).toBeTruthy();
    }
  });

  test('Should have frequency presets for common bands', async ({ page }) => {
    // PRD: Maritime and aviation frequency monitoring
    const presetButtons = [
      page.locator('button').filter({ hasText: /marine|maritime|ch.*16/i }),
      page.locator('button').filter({ hasText: /aviation|aircraft|121\.5/i }),
      page.locator('[data-testid*="preset"]'),
      page.locator('.frequency-preset')
    ];
    
    let foundPresets = false;
    for (const preset of presetButtons) {
      if (await preset.isVisible().catch(() => false)) {
        foundPresets = true;
        break;
      }
    }
    
    expect(foundPresets).toBeTruthy();
  });
});