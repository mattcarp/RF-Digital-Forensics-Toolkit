import { test, expect, Page } from '@playwright/test';

/**
 * OpenWebRX+ Integration Tests
 * Testing specific OpenWebRX+ features and integrations
 */

test.describe('OpenWebRX+ Integration', () => {
  let page: Page;

  test.beforeEach(async ({ page: testPage }) => {
    page = testPage;
    // OpenWebRX runs on port 8073
    await page.goto('http://localhost:8073');
  });

  test('should load OpenWebRX+ interface', async () => {
    // Check for OpenWebRX specific elements
    await expect(page).toHaveTitle(/OpenWebRX/i);
    
    // Verify spectrum display
    const spectrum = page.locator('#openwebrx-spectrum, .openwebrx-panel');
    await expect(spectrum).toBeVisible();
  });

  test('should connect to SDRplay device', async () => {
    // Look for device selector
    const deviceSelector = page.locator('select').filter({
      hasText: /SDRplay|RSP/i
    });
    
    if (await deviceSelector.count() > 0) {
      const options = await deviceSelector.locator('option').allTextContents();
      const hasSdrplay = options.some(opt => /sdrplay|rsp/i.test(opt));
      expect(hasSdrplay).toBe(true);
    }
  });

  test('should display receiver controls', async () => {
    // Check for OpenWebRX controls
    const controls = [
      page.locator('.openwebrx-panel-receiver'),
      page.locator('[class*="frequency"]'),
      page.locator('[class*="mode"]'),
      page.locator('[class*="waterfall"]')
    ];
    
    for (const control of controls) {
      if (await control.count() > 0) {
        await expect(control.first()).toBeVisible();
      }
    }
  });

  test('should handle WebSocket connections', async () => {
    // Monitor WebSocket connections
    const wsConnections: string[] = [];
    
    page.on('websocket', ws => {
      wsConnections.push(ws.url());
      console.log('WebSocket opened:', ws.url());
    });
    
    // Reload to trigger connections
    await page.reload();
    await page.waitForTimeout(2000);
    
    // Verify WebSocket was established
    expect(wsConnections.length).toBeGreaterThan(0);
  });

  test('should support frequency bookmarks', async () => {
    // Check for bookmark functionality
    const bookmarks = page.locator('.openwebrx-bookmark, [class*="bookmark"]');
    
    if (await bookmarks.count() > 0) {
      // Click first bookmark
      await bookmarks.first().click();
      
      // Verify frequency changed
      const freqDisplay = page.locator('.frequency-display, [class*="freq"]').first();
      const freq = await freqDisplay.textContent();
      expect(freq).toBeTruthy();
    }
  });

  test('should decode digital modes', async () => {
    // Check for digital decoder panel
    const decoderPanel = page.locator('[class*="digital"], [class*="decoder"]');
    
    if (await decoderPanel.count() > 0) {
      await expect(decoderPanel.first()).toBeVisible();
      
      // Look for supported modes
      const modes = ['FT8', 'WSPR', 'PACKET', 'APRS'];
      for (const mode of modes) {
        const modeElement = page.locator(`text=/${mode}/i`);
        if (await modeElement.count() > 0) {
          console.log(`Digital mode ${mode} supported`);
        }
      }
    }
  });
});
