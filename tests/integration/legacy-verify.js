const { chromium } = require('playwright');

async function verifyDemoMode() {
  console.log('🎯 Verifying OpenWebRX+ Demo Mode\n');
  
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage();
  
  // Capture console logs
  page.on('console', msg => {
    if (msg.type() === 'error') {
      console.log('❌ Console Error:', msg.text());
    }
  });
  
  console.log('📡 Connecting to OpenWebRX+...');
  await page.goto('http://localhost:8073', { waitUntil: 'networkidle' });
  await page.waitForTimeout(5000);
  
  // Check for demo SDR
  const pageContent = await page.content();
  const hasDemo = pageContent.includes('Demo') || pageContent.includes('demo');
  console.log(`Demo mode available: ${hasDemo ? '✅ YES' : '❌ NO'}`);
  
  // Check for error
  const hasError = pageContent.includes('No SDR Devices available');
  console.log(`SDR Error present: ${hasError ? '❌ YES' : '✅ NO'}`);
  
  // Check for waterfall
  const waterfall = await page.$('canvas#openwebrx-waterfall-canvas, canvas[id*="waterfall"]');
  console.log(`Waterfall canvas: ${waterfall ? '✅ Found' : '❌ Not found'}`);
  
  // Get Docker logs
  console.log('\n📋 Recent Docker logs:');
  
  await browser.close();
}

verifyDemoMode().then(() => {
  const { exec } = require('child_process');
  exec('docker logs kenneth-websdr --tail 10', (err, stdout) => {
    console.log(stdout);
  });
}).catch(console.error);