import { test, expect } from '@playwright/test';

test.describe('Kenneth UI Visual Tests', () => {
  
  test.beforeEach(async ({ page }) => {
    // Navigate to Kenneth main page
    await page.goto('/');
    // Wait for the UI to be fully loaded
    await page.waitForLoadState('networkidle');
    // Wait for Kenneth components to render
    await page.waitForSelector('text=Kenneth SDR', { timeout: 10000 });
  });

  test('Kenneth Main Dashboard Visual', async ({ page }) => {
    // Take a full page screenshot
    await expect(page).toHaveScreenshot('kenneth-main-dashboard.png', {
      fullPage: true,
      animations: 'disabled'
    });
  });

  test('Kenneth Mission Panel Visual', async ({ page }) => {
    // Screenshot the mission panel specifically
    const missionPanel = page.locator('text=Kenneth Mission Control').first();
    await expect(missionPanel).toBeVisible();
    
    const missionCard = page.locator('[class*="bg-gradient-to-r from-slate-900"]').first();
    await expect(missionCard).toHaveScreenshot('kenneth-mission-panel.png');
  });

  test('Kenneth Frequency Control Visual', async ({ page }) => {
    // Screenshot the frequency control section
    const freqControl = page.locator('text=Channel Manager').first();
    await expect(freqControl).toBeVisible();
    
    const channelCard = freqControl.locator('..').locator('..');
    await expect(channelCard).toHaveScreenshot('kenneth-frequency-control.png');
  });

  test('Kenneth Emergency Frequencies Visual', async ({ page }) => {
    // Check for emergency frequency buttons 
    const emergencySection = page.locator('text=EMERGENCY & SAR').first();
    
    if (await emergencySection.isVisible()) {
      const emergencyContainer = emergencySection.locator('..').locator('..');
      await expect(emergencyContainer).toHaveScreenshot('kenneth-emergency-frequencies.png');
    }
  });

  test('Kenneth Header with Backend Status Visual', async ({ page }) => {
    // Screenshot the header showing backend connection status
    const header = page.locator('header').first();
    await expect(header).toHaveScreenshot('kenneth-header-status.png');
  });

  test('Kenneth Mission Alerts Visual', async ({ page }) => {
    // Screenshot mission alerts if present
    const alertsSection = page.locator('text=Mission Alerts').first();
    
    if (await alertsSection.isVisible()) {
      const alertsCard = alertsSection.locator('..').locator('..');
      await expect(alertsCard).toHaveScreenshot('kenneth-mission-alerts.png');
    }
  });

  test('Kenneth Spectrum Display Visual', async ({ page }) => {
    // Screenshot the RF spectrum and waterfall area
    const spectrumSection = page.locator('text=RF Spectrum & Waterfall').first();
    await expect(spectrumSection).toBeVisible();
    
    const spectrumCard = spectrumSection.locator('..').locator('..');
    await expect(spectrumCard).toHaveScreenshot('kenneth-spectrum-display.png');
  });

  test('Kenneth Mobile Responsive Visual', async ({ page }) => {
    // Test mobile viewport
    await page.setViewportSize({ width: 375, height: 667 });
    await page.waitForTimeout(1000); // Allow reflow
    
    await expect(page).toHaveScreenshot('kenneth-mobile-view.png', {
      fullPage: true,
      animations: 'disabled'
    });
  });

  test('Kenneth Tablet Responsive Visual', async ({ page }) => {
    // Test tablet viewport
    await page.setViewportSize({ width: 768, height: 1024 });
    await page.waitForTimeout(1000); // Allow reflow
    
    await expect(page).toHaveScreenshot('kenneth-tablet-view.png', {
      fullPage: true,
      animations: 'disabled'
    });
  });

  test('Kenneth Dark Theme Visual', async ({ page }) => {
    // Kenneth should already be in dark theme, but let's ensure consistency
    await expect(page.locator('body')).toHaveCSS('background-color', 'rgb(3, 7, 18)');
    
    await expect(page).toHaveScreenshot('kenneth-dark-theme.png', {
      fullPage: true,
      animations: 'disabled'
    });
  });

});

test.describe('Kenneth Component State Tests', () => {
  
  test('Kenneth Mission Control States Visual', async ({ page }) => {
    await page.goto('/');
    await page.waitForSelector('text=Kenneth Mission Control');
    
    // Test Active state
    await expect(page.locator('text=Active').first()).toBeVisible();
    await expect(page).toHaveScreenshot('kenneth-mission-active.png', {
      clip: { x: 0, y: 0, width: 400, height: 300 }
    });
    
    // Click to toggle to Standby
    await page.locator('text=Active').first().click();
    await page.waitForTimeout(500);
    
    // Test Standby state
    await expect(page).toHaveScreenshot('kenneth-mission-standby.png', {
      clip: { x: 0, y: 0, width: 400, height: 300 }
    });
  });

  test('Kenneth Frequency Preset Hover States', async ({ page }) => {
    await page.goto('/');
    await page.waitForSelector('text=Kenneth Mission Frequencies');
    
    // Find emergency frequency button
    const marineButton = page.locator('text=Marine CH16').first();
    if (await marineButton.isVisible()) {
      await marineButton.hover();
      await page.waitForTimeout(200);
      
      const container = marineButton.locator('..').locator('..');
      await expect(container).toHaveScreenshot('kenneth-emergency-hover.png');
    }
  });

});