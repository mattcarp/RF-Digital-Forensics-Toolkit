const { chromium } = require('playwright');

async function testOpenWebRX() {
  console.log('🚀 Starting OpenWebRX+ UI Test with Playwright...\n');
  
  // Launch browser in headed mode to see what's happening
  const browser = await chromium.launch({ 
    headless: false,
    devtools: true 
  });
  
  const context = await browser.newContext();
  const page = await context.newPage();
  
  // Enable console log capture
  page.on('console', msg => {
    console.log(`📋 Console [${msg.type()}]:`, msg.text());
  });
  
  // Enable request logging
  page.on('request', request => {
    console.log(`📡 Request: ${request.method()} ${request.url()}`);
  });
  
  // Enable response logging
  page.on('response', response => {
    if (response.status() >= 400) {
      console.log(`❌ Response Error: ${response.status()} ${response.url()}`);
    }
  });
  
  // Navigate to OpenWebRX+
  console.log('🌐 Navigating to http://localhost:8073...\n');
  await page.goto('http://localhost:8073', { waitUntil: 'networkidle' });
  
  // Take initial screenshot
  await page.screenshot({ path: 'openwebrx-initial.png' });
  console.log('📸 Saved screenshot: openwebrx-initial.png\n');
  
  // Wait for page to fully load
  await page.waitForTimeout(3000);
  
  // Get page title
  const title = await page.title();
  console.log(`📄 Page Title: ${title}\n`);
  
  // Check for error messages
  const errorElement = await page.$('text=/No SDR Devices available/i');
  if (errorElement) {
    console.log('⚠️  Found error: "No SDR Devices available"\n');
    
    // Try to find receiver selector
    const receiverSelector = await page.$('[data-receiver-id]');
    if (receiverSelector) {
      console.log('📻 Found receiver selector, clicking...');
      await receiverSelector.click();
    }
    
    // Look for demo option
    const demoOption = await page.$('text=/demo/i');
    if (demoOption) {
      console.log('🎮 Found demo option, selecting...');
      await demoOption.click();
      await page.waitForTimeout(2000);
    }
  }
  
  // Check for waterfall canvas
  const waterfallCanvas = await page.$('canvas#openwebrx-waterfall-canvas');
  if (waterfallCanvas) {
    console.log('✅ Waterfall canvas found!\n');
    
    // Get canvas dimensions
    const box = await waterfallCanvas.boundingBox();
    console.log(`📏 Waterfall dimensions: ${box.width}x${box.height}\n`);
  } else {
    console.log('❌ Waterfall canvas not found\n');
  }
  
  // Check for spectrum canvas
  const spectrumCanvas = await page.$('canvas#openwebrx-spectrum-canvas');
  if (spectrumCanvas) {
    console.log('✅ Spectrum canvas found!\n');
  }
  
  // Look for frequency display
  const freqDisplay = await page.$('.frequency-display, #frequency-display, [data-frequency]');
  if (freqDisplay) {
    const freqText = await freqDisplay.textContent();
    console.log(`📶 Frequency display: ${freqText}\n`);
  }
  
  // Check for mode buttons
  const modeButtons = await page.$$('button[data-mode], .openwebrx-demodulator-button');
  console.log(`🎛️  Found ${modeButtons.length} mode buttons\n`);
  
  // Get all visible text elements
  const visibleText = await page.evaluate(() => {
    const elements = document.querySelectorAll('*');
    const texts = [];
    elements.forEach(el => {
      if (el.innerText && el.innerText.trim() && el.children.length === 0) {
        texts.push(el.innerText.trim());
      }
    });
    return texts.slice(0, 20); // First 20 text elements
  });
  
  console.log('📝 Visible text elements:');
  visibleText.forEach(text => {
    if (text.length < 100) {
      console.log(`   - ${text}`);
    }
  });
  
  // Try to interact with controls
  console.log('\n🔧 Attempting to interact with controls...\n');
  
  // Look for settings button
  const settingsButton = await page.$('[title*="Settings"], [aria-label*="Settings"], button:has-text("Settings")');
  if (settingsButton) {
    console.log('⚙️  Found settings button');
  }
  
  // Check for receiver status
  const statusElement = await page.$('.openwebrx-rx-status, [data-status], .status');
  if (statusElement) {
    const status = await statusElement.textContent();
    console.log(`📊 Receiver status: ${status}\n`);
  }
  
  // Get all console errors from the browser
  const jsErrors = await page.evaluate(() => {
    return window.consoleErrors || [];
  });
  
  if (jsErrors.length > 0) {
    console.log('❌ JavaScript errors found:');
    jsErrors.forEach(err => console.log(`   ${err}`));
  }
  
  // Final screenshot
  await page.screenshot({ path: 'openwebrx-final.png', fullPage: true });
  console.log('\n📸 Saved full page screenshot: openwebrx-final.png');
  
  // Keep browser open for manual inspection
  console.log('\n✅ Test complete! Browser will stay open for 30 seconds...');
  await page.waitForTimeout(30000);
  
  await browser.close();
}

// Run the test
testOpenWebRX().catch(console.error);