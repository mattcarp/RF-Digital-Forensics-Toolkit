const { chromium } = require('playwright');

(async () => {
  const browser = await chromium.launch({ 
    headless: false,
    args: ['--no-sandbox', '--disable-setuid-sandbox']
  });
  
  const context = await browser.newContext({
    viewport: { width: 1920, height: 1080 }
  });
  
  const page = await context.newPage();
  
  try {
    console.log('Navigating to Kenneth WebSDR...');
    await page.goto('http://localhost:3000', { 
      waitUntil: 'networkidle',
      timeout: 30000 
    });
    
    console.log('Waiting for waterfall display to load...');
    // Wait for the waterfall canvas or container to appear
    await page.waitForSelector('[data-testid*="waterfall"], canvas, .waterfall, .rf-spectrum', { timeout: 10000 });
    
    // Give extra time for the waterfall data to populate
    await page.waitForTimeout(3000);
    
    console.log('Taking screenshot of waterfall display...');
    const timestamp = new Date().toISOString().replace(/[:.]/g, '-');
    const screenshotPath = `/Users/matt/Downloads/kenneth-waterfall-${timestamp}.png`;
    
    // Try to focus on the waterfall area specifically
    const waterfallElement = await page.locator('[data-testid*="waterfall"], canvas, .waterfall, .rf-spectrum').first();
    
    if (await waterfallElement.count() > 0) {
      await waterfallElement.screenshot({ 
        path: screenshotPath,
        type: 'png'
      });
      console.log(`Waterfall screenshot saved to: ${screenshotPath}`);
    } else {
      // Fallback to full page screenshot
      await page.screenshot({ 
        path: screenshotPath,
        type: 'png',
        fullPage: true
      });
      console.log(`Full page screenshot saved to: ${screenshotPath}`);
    }
    
    // Open the screenshot immediately
    const { spawn } = require('child_process');
    spawn('open', [screenshotPath], { stdio: 'inherit' });
    
  } catch (error) {
    console.error('Error capturing waterfall screenshot:', error);
    
    // Take a fallback screenshot anyway
    const timestamp = new Date().toISOString().replace(/[:.]/g, '-');
    const fallbackPath = `/Users/matt/Downloads/kenneth-fallback-${timestamp}.png`;
    await page.screenshot({ 
      path: fallbackPath,
      type: 'png',
      fullPage: true
    });
    console.log(`Fallback screenshot saved to: ${fallbackPath}`);
    
    // Open the fallback screenshot
    const { spawn } = require('child_process');
    spawn('open', [fallbackPath], { stdio: 'inherit' });
  }
  
  await browser.close();
})();