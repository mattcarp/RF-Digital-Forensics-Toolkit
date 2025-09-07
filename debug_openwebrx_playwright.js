const { chromium } = require('playwright');

async function debugOpenWebRX() {
  console.log('🔍 OpenWebRX+ Deep Debugging with Console Logs\n');
  console.log('='*60 + '\n');
  
  const browser = await chromium.launch({ 
    headless: false,
    devtools: true,
    args: ['--disable-blink-features=AutomationControlled']
  });
  
  const context = await browser.newContext({
    ignoreHTTPSErrors: true
  });
  
  const page = await context.newPage();
  
  // Capture ALL console messages
  const consoleLogs = [];
  page.on('console', async msg => {
    const type = msg.type();
    const text = msg.text();
    const args = await Promise.all(msg.args().map(arg => arg.jsonValue().catch(() => 'Complex Object')));
    
    consoleLogs.push({ type, text, args });
    
    // Color code by type
    const colors = {
      'error': '❌',
      'warning': '⚠️',
      'info': 'ℹ️',
      'log': '📋',
      'debug': '🐛'
    };
    
    console.log(`${colors[type] || '📋'} Console [${type.toUpperCase()}]: ${text}`);
    if (args.length > 0 && text !== args[0]) {
      console.log(`   Args:`, args);
    }
  });
  
  // Capture network errors
  page.on('requestfailed', request => {
    console.log(`❌ Request Failed: ${request.url()}`);
    console.log(`   Failure: ${request.failure().errorText}`);
  });
  
  // Capture page errors
  page.on('pageerror', error => {
    console.log(`❌ Page Error: ${error.message}`);
  });
  
  console.log('🌐 Navigating to OpenWebRX+...\n');
  await page.goto('http://localhost:8073', { 
    waitUntil: 'networkidle',
    timeout: 30000 
  });
  
  console.log('⏳ Waiting for page to stabilize...\n');
  await page.waitForTimeout(3000);
  
  // Check WebSocket connections
  console.log('🔌 Checking WebSocket connections...');
  const wsConnections = await page.evaluate(() => {
    const sockets = [];
    // Try to find WebSocket instances
    if (window.ws) sockets.push({ name: 'window.ws', state: window.ws.readyState });
    if (window.websocket) sockets.push({ name: 'window.websocket', state: window.websocket.readyState });
    if (window.WebSocketConnection) sockets.push({ name: 'WebSocketConnection', exists: true });
    return sockets;
  });
  
  if (wsConnections.length > 0) {
    console.log('Found WebSocket connections:', wsConnections);
  } else {
    console.log('No WebSocket connections found in window object\n');
  }
  
  // Get OpenWebRX specific objects
  console.log('🎛️ Checking OpenWebRX objects...');
  const owrxObjects = await page.evaluate(() => {
    const objects = {};
    if (window.openwebrx) objects.openwebrx = typeof window.openwebrx;
    if (window.Demodulator) objects.Demodulator = typeof window.Demodulator;
    if (window.WaterfallCanvas) objects.WaterfallCanvas = typeof window.WaterfallCanvas;
    if (window.SpectrumCanvas) objects.SpectrumCanvas = typeof window.SpectrumCanvas;
    if (window.DigiMode) objects.DigiMode = typeof window.DigiMode;
    if (window.AudioEngine) objects.AudioEngine = typeof window.AudioEngine;
    return objects;
  });
  
  console.log('OpenWebRX objects found:', owrxObjects, '\n');
  
  // Try to get receiver configuration
  console.log('📡 Checking receiver configuration...');
  const receiverConfig = await page.evaluate(() => {
    try {
      // Look for config in various places
      const config = {};
      if (window.config) config.window_config = window.config;
      if (window.receiverConfig) config.receiver_config = window.receiverConfig;
      if (window.sdrs) config.sdrs = window.sdrs;
      
      // Check localStorage
      const localStorageData = {};
      for (let i = 0; i < localStorage.length; i++) {
        const key = localStorage.key(i);
        if (key.includes('openwebrx') || key.includes('receiver') || key.includes('sdr')) {
          localStorageData[key] = localStorage.getItem(key);
        }
      }
      if (Object.keys(localStorageData).length > 0) {
        config.localStorage = localStorageData;
      }
      
      return config;
    } catch (e) {
      return { error: e.message };
    }
  });
  
  console.log('Receiver config:', JSON.stringify(receiverConfig, null, 2), '\n');
  
  // Try to find and click settings or receiver selector
  console.log('🔧 Looking for controls to activate receiver...');
  
  // Look for settings menu
  const settingsSelectors = [
    'button[title*="Settings"]',
    'button[aria-label*="Settings"]',
    '.settings-button',
    '#openwebrx-settings-button',
    'button:has-text("Settings")',
    '[class*="settings"]'
  ];
  
  for (const selector of settingsSelectors) {
    const element = await page.$(selector);
    if (element) {
      console.log(`✅ Found settings element: ${selector}`);
      await element.click();
      await page.waitForTimeout(1000);
      break;
    }
  }
  
  // Look for receiver/profile selector
  const receiverSelectors = [
    'select#openwebrx-profile-select',
    'select[name="profile"]',
    '.profile-select',
    '#receiver-select',
    'select[data-receiver]',
    '.receiver-selector'
  ];
  
  for (const selector of receiverSelectors) {
    const element = await page.$(selector);
    if (element) {
      console.log(`✅ Found receiver selector: ${selector}`);
      
      // Get options
      const options = await page.evaluate((sel) => {
        const select = document.querySelector(sel);
        if (select && select.options) {
          return Array.from(select.options).map(opt => ({
            text: opt.text,
            value: opt.value
          }));
        }
        return [];
      }, selector);
      
      console.log('Available options:', options);
      
      // Try to select demo mode
      const demoOption = options.find(opt => 
        opt.text.toLowerCase().includes('demo') || 
        opt.value.toLowerCase().includes('demo')
      );
      
      if (demoOption) {
        console.log(`🎮 Selecting demo option: ${demoOption.text}`);
        await page.selectOption(selector, demoOption.value);
        await page.waitForTimeout(2000);
      }
      break;
    }
  }
  
  // Check for any JavaScript errors in the console
  console.log('\n📊 Console Log Summary:');
  const errorLogs = consoleLogs.filter(log => log.type === 'error');
  const warningLogs = consoleLogs.filter(log => log.type === 'warning');
  
  console.log(`   Errors: ${errorLogs.length}`);
  console.log(`   Warnings: ${warningLogs.length}`);
  console.log(`   Total logs: ${consoleLogs.length}\n`);
  
  if (errorLogs.length > 0) {
    console.log('❌ JavaScript Errors:');
    errorLogs.forEach(log => {
      console.log(`   - ${log.text}`);
    });
    console.log('');
  }
  
  // Get current SDR status
  const sdrStatus = await page.evaluate(() => {
    const statusEl = document.querySelector('.openwebrx-error-overlay, .error-message, [class*="error"]');
    return statusEl ? statusEl.textContent : null;
  });
  
  if (sdrStatus) {
    console.log(`📡 SDR Status: ${sdrStatus}\n`);
  }
  
  // Save detailed screenshot
  await page.screenshot({ path: 'openwebrx-debug.png', fullPage: true });
  console.log('📸 Saved debug screenshot: openwebrx-debug.png\n');
  
  // Try to execute commands in the browser console
  console.log('🖥️ Attempting to activate demo mode via console...');
  try {
    await page.evaluate(() => {
      // Try various methods to activate demo mode
      if (window.selectProfile) window.selectProfile('demo');
      if (window.setReceiver) window.setReceiver('demo');
      if (window.activateDemo) window.activateDemo();
      
      // Trigger any initialization
      if (window.init) window.init();
      if (window.startReceiver) window.startReceiver();
      if (window.connectReceiver) window.connectReceiver();
    });
  } catch (e) {
    console.log('Could not execute demo activation commands');
  }
  
  console.log('\n✅ Debug session complete!');
  console.log('Browser will remain open for inspection...');
  
  // Keep open for manual inspection
  await page.waitForTimeout(60000);
  
  await browser.close();
}

// Run the debug session
debugOpenWebRX().catch(console.error);