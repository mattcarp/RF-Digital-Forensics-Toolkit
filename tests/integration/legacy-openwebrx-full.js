const { chromium } = require('playwright');

async function fullyTestOpenWebRX() {
  console.log('🚀 KENNETH OPENWEBRX+ FULL UI TEST WITH CONSOLE LOGS\n');
  console.log('='*60 + '\n');
  
  const browser = await chromium.launch({ 
    headless: false,  // Show browser
    devtools: true    // Open DevTools
  });
  
  const context = await browser.newContext({
    ignoreHTTPSErrors: true,
    viewport: { width: 1920, height: 1080 }
  });
  
  const page = await context.newPage();
  
  // Capture ALL console messages
  const consoleLogs = [];
  page.on('console', msg => {
    const logEntry = {
      type: msg.type(),
      text: msg.text(),
      location: msg.location(),
      timestamp: new Date().toISOString()
    };
    consoleLogs.push(logEntry);
    
    // Color code by type
    const typeColors = {
      'error': '❌',
      'warning': '⚠️',
      'info': 'ℹ️',
      'log': '📝',
      'debug': '🐛'
    };
    
    const icon = typeColors[msg.type()] || '📋';
    console.log(`${icon} Console [${msg.type()}]: ${msg.text()}`);
    
    // Also log arguments for more detail
    msg.args().forEach(async (arg, i) => {
      try {
        const val = await arg.jsonValue();
        if (typeof val === 'object') {
          console.log(`   Arg[${i}]:`, JSON.stringify(val, null, 2));
        }
      } catch (e) {
        // Some args can't be serialized
      }
    });
  });
  
  // Capture network errors
  page.on('requestfailed', request => {
    console.log(`❌ Request Failed: ${request.url()}`);
    console.log(`   Failure: ${request.failure().errorText}`);
  });
  
  // Capture page errors
  page.on('pageerror', error => {
    console.log(`❌ Page Error: ${error.message}`);
    console.log(`   Stack: ${error.stack}`);
  });
  
  // Navigate to OpenWebRX+
  console.log('\n📡 NAVIGATING TO OPENWEBRX+\n');
  console.log('URL: http://localhost:8073\n');
  
  try {
    await page.goto('http://localhost:8073', { 
      waitUntil: 'networkidle',
      timeout: 30000 
    });
  } catch (error) {
    console.log('⚠️ Navigation timeout, but continuing...\n');
  }
  
  // Wait for initial load
  await page.waitForTimeout(3000);
  
  // Execute JavaScript in the page to get more info
  const pageInfo = await page.evaluate(() => {
    return {
      title: document.title,
      url: window.location.href,
      readyState: document.readyState,
      scripts: Array.from(document.querySelectorAll('script')).map(s => s.src || 'inline').filter(s => s !== 'inline'),
      globalVars: Object.keys(window).filter(key => !key.startsWith('webkit') && !key.startsWith('chrome')),
      localStorage: { ...localStorage },
      sessionStorage: { ...sessionStorage }
    };
  });
  
  console.log('\n📊 PAGE ANALYSIS:\n');
  console.log('Title:', pageInfo.title);
  console.log('Ready State:', pageInfo.readyState);
  console.log('Scripts Loaded:', pageInfo.scripts.length);
  console.log('Global Variables:', pageInfo.globalVars.length);
  
  // Check for OpenWebRX specific objects
  const openwebrxCheck = await page.evaluate(() => {
    return {
      hasOpenWebRX: typeof OpenWebRX !== 'undefined',
      hasReceivers: typeof receivers !== 'undefined',
      hasWaterfall: !!document.querySelector('#openwebrx-waterfall-container'),
      hasSpectrum: !!document.querySelector('#openwebrx-spectrum-container'),
      hasControls: !!document.querySelector('.openwebrx-panel'),
      errorMessage: document.querySelector('.openwebrx-error')?.textContent
    };
  });
  
  console.log('\n🔍 OPENWEBRX+ COMPONENTS:\n');
  console.log('OpenWebRX Object:', openwebrxCheck.hasOpenWebRX ? '✅ Present' : '❌ Missing');
  console.log('Receivers Config:', openwebrxCheck.hasReceivers ? '✅ Present' : '❌ Missing');
  console.log('Waterfall:', openwebrxCheck.hasWaterfall ? '✅ Present' : '❌ Missing');
  console.log('Spectrum:', openwebrxCheck.hasSpectrum ? '✅ Present' : '❌ Missing');
  console.log('Controls:', openwebrxCheck.hasControls ? '✅ Present' : '❌ Missing');
  
  if (openwebrxCheck.errorMessage) {
    console.log('\n⚠️ ERROR MESSAGE:', openwebrxCheck.errorMessage);
  }
  
  // Try to find and click receiver selector
  console.log('\n🎮 ATTEMPTING TO ACTIVATE DEMO MODE:\n');
  
  // Look for receiver dropdown or menu
  const selectors = [
    '#openwebrx-sdr-profiles-listbox',
    '.openwebrx-sdr-profiles-listbox',
    '[data-selector="profile"]',
    '.profile-select',
    '#receiver-select',
    '.receiver-dropdown'
  ];
  
  let found = false;
  for (const selector of selectors) {
    const element = await page.$(selector);
    if (element) {
      console.log(`✅ Found receiver selector: ${selector}`);
      await element.click();
      found = true;
      break;
    }
  }
  
  if (!found) {
    console.log('❌ No receiver selector found');
    
    // Try to find any clickable profile text
    const profileLinks = await page.$$('a, button, div[onclick], span[onclick]');
    for (const link of profileLinks) {
      const text = await link.textContent();
      if (text && (text.includes('Demo') || text.includes('demo') || text.includes('20m'))) {
        console.log(`🎯 Found potential demo link: "${text}"`);
        await link.click();
        await page.waitForTimeout(2000);
        break;
      }
    }
  }
  
  // Check if waterfall started after clicking
  await page.waitForTimeout(3000);
  
  const waterfallStatus = await page.evaluate(() => {
    const canvas = document.querySelector('canvas');
    if (canvas) {
      const ctx = canvas.getContext('2d');
      const imageData = ctx.getImageData(0, 0, 10, 10);
      const hasData = imageData.data.some(pixel => pixel !== 0);
      return {
        found: true,
        hasData: hasData,
        width: canvas.width,
        height: canvas.height
      };
    }
    return { found: false };
  });
  
  console.log('\n📊 WATERFALL STATUS:\n');
  if (waterfallStatus.found) {
    console.log(`✅ Canvas found: ${waterfallStatus.width}x${waterfallStatus.height}`);
    console.log(`Data present: ${waterfallStatus.hasData ? '✅ Yes' : '❌ No'}`);
  } else {
    console.log('❌ No canvas element found');
  }
  
  // Get final console log summary
  console.log('\n📋 CONSOLE LOG SUMMARY:\n');
  const errorCount = consoleLogs.filter(log => log.type === 'error').length;
  const warningCount = consoleLogs.filter(log => log.type === 'warning').length;
  const infoCount = consoleLogs.filter(log => log.type === 'info').length;
  
  console.log(`Errors: ${errorCount}`);
  console.log(`Warnings: ${warningCount}`);
  console.log(`Info: ${infoCount}`);
  console.log(`Total logs: ${consoleLogs.length}`);
  
  // Save console logs to file
  const fs = require('fs');
  fs.writeFileSync('openwebrx_console_logs.json', JSON.stringify(consoleLogs, null, 2));
  console.log('\n💾 Console logs saved to: openwebrx_console_logs.json');
  
  // Take final screenshot
  await page.screenshot({ path: 'openwebrx_full_test.png', fullPage: true });
  console.log('📸 Screenshot saved: openwebrx_full_test.png');
  
  console.log('\n' + '='*60);
  console.log('✅ TEST COMPLETE - Browser will remain open for inspection');
  console.log('='*60 + '\n');
  
  // Keep browser open for manual inspection
  await page.waitForTimeout(60000);
  
  await browser.close();
}

// Run the test
fullyTestOpenWebRX().catch(console.error);