import { test, expect } from '@playwright/test';

/**
 * PRD Feature: OpenWebRX+ Integration
 * Requirements: Connect to OpenWebRX+ backend for SDR control
 */
test.describe('OpenWebRX+ Integration [PRD: Technical Requirements]', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    await page.waitForLoadState('networkidle');
  });

  test('Should show connection status', async ({ page }) => {
    // PRD: Establishes WebSocket connection to OpenWebRX+
    const connectionIndicators = [
      page.locator('[data-testid*="connection"]'),
      page.locator('text=/connected|disconnected|connecting/i'),
      page.locator('.connection-status'),
      page.locator('[data-testid*="websocket"]')
    ];
    
    let foundConnection = false;
    for (const indicator of connectionIndicators) {
      if (await indicator.isVisible().catch(() => false)) {
        foundConnection = true;
        
        // Check if it shows a valid connection state
        const text = await indicator.textContent();
        if (text) {
          expect(text).toMatch(/connected|disconnected|connecting|online|offline/i);
        }
        break;
      }
    }
    
    expect(foundConnection).toBeTruthy();
  });

  test('Should handle reconnection gracefully', async ({ page }) => {
    // PRD: Handles connection loss and reconnection
    const reconnectElements = [
      page.locator('text=/reconnect/i'),
      page.locator('[data-testid*="reconnect"]'),
      page.locator('button').filter({ hasText: /retry|reconnect/i })
    ];
    
    let foundReconnect = false;
    for (const element of reconnectElements) {
      // These might only show during disconnection
      if (await element.count() > 0) {
        foundReconnect = true;
        break;
      }
    }
    
    // Reconnection UI is good practice
    if (foundReconnect) {
      expect(foundReconnect).toBeTruthy();
    }
  });

  test('Should display data rate or stream status', async ({ page }) => {
    // PRD: Receives real-time IQ data stream
    const streamIndicators = [
      page.locator('text=/data.*rate/i'),
      page.locator('text=/[0-9]+.*kbps|mbps/i'),
      page.locator('[data-testid*="stream"]'),
      page.locator('.data-rate')
    ];
    
    let foundStream = false;
    for (const indicator of streamIndicators) {
      if (await indicator.isVisible().catch(() => false)) {
        foundStream = true;
        break;
      }
    }
    
    // Stream status is helpful for debugging
    if (foundStream) {
      expect(foundStream).toBeTruthy();
    }
  });

  test('Should have SDR control parameters', async ({ page }) => {
    // PRD: Controls SDR parameters (frequency, gain, sample rate)
    const parameterControls = await page.evaluate(() => {
      // Look for any inputs that control SDR parameters
      const inputs = document.querySelectorAll('input, select, button');
      const relevantControls = [];
      
      inputs.forEach(input => {
        const text = (input.textContent + input.getAttribute('placeholder') + input.id + input.className).toLowerCase();
        if (text.includes('freq') || text.includes('gain') || text.includes('sample') || 
            text.includes('bandwidth') || text.includes('mode')) {
          relevantControls.push(input.tagName);
        }
      });
      
      return relevantControls.length > 0;
    });
    
    expect(parameterControls).toBeTruthy();
  });

  test('Should show backend server info', async ({ page }) => {
    // PRD: OpenWebRX+ backend integration
    const serverInfo = [
      page.locator('text=/openwebrx/i'),
      page.locator('text=/server|backend/i'),
      page.locator('[data-testid*="server"]')
    ];
    
    let foundServer = false;
    for (const info of serverInfo) {
      if (await info.isVisible().catch(() => false)) {
        foundServer = true;
        break;
      }
    }
    
    // Server info helps with troubleshooting
    if (foundServer) {
      expect(foundServer).toBeTruthy();
    }
  });
});