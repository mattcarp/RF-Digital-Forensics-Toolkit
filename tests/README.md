# RF Digital Forensics Toolkit - Test Suite

## Architecture

Our Playwright test suite follows Edward Tufte's principles: **maximum information density with minimal visual clutter**. Every test has a purpose, no redundancy.

```
tests/
├── core/               # Fundamental WebSDR functionality
├── waterfall/          # WebGL spectrum visualization
├── rf-capture/         # Signal processing & demodulation
├── integration/        # OpenWebRX+ specific features
├── performance/        # Latency & resource benchmarks
├── e2e/               # Complete Kenneth workflows
└── utils/             # Shared test utilities
```

## Quick Start

```bash
# Install dependencies
npm install
npx playwright install

# Run all tests
npm test

# Run specific test suites
npm run test:core        # Core functionality
npm run test:waterfall   # Waterfall display
npm run test:rf          # RF capture
npm run test:integration # OpenWebRX+ integration
npm run test:performance # Performance benchmarks
npm run test:e2e         # End-to-end workflows

# Interactive UI mode
npm run test:ui

# View test report
npm run test:report
```

## Test Coverage

### Core Tests (`tests/core/`)
- ✅ WebSDR interface loading
- ✅ Operational status display
- ✅ Frequency control
- ✅ Audio controls

### Waterfall Tests (`tests/waterfall/`)
- ✅ WebGL rendering
- ✅ Real-time updates
- ✅ Click-to-tune functionality
- ✅ Frequency scale display

### RF Capture Tests (`tests/rf-capture/`)
- ✅ SDR hardware connection
- ✅ Marine VHF frequencies
- ✅ Demodulation mode selection
- ✅ Signal strength detection
- ✅ Bandwidth adjustment

### Integration Tests (`tests/integration/`)
- ✅ OpenWebRX+ interface
- ✅ SDRplay device support
- ✅ WebSocket connections
- ✅ Frequency bookmarks
- ✅ Digital mode decoding

### Performance Tests (`tests/performance/`)
- ✅ 3-second load time requirement
- ✅ 30+ FPS waterfall rendering
- ✅ <500ms frequency change latency
- ✅ Memory leak prevention

### E2E Tests (`tests/e2e/`)
- ✅ Complete maritime monitoring workflow
- ✅ Emergency detection workflow
- ✅ Frequency scanning workflow

## Test Utilities

The `RFTestUtils` class provides reusable functions:

```typescript
import { RFTestUtils } from '../utils/rf-test-utils';

const utils = new RFTestUtils(page);
await utils.tuneToFrequency(156.8);
await utils.selectMode('NFM');
await utils.tuneToMarine(16); // Channel 16
```

## Maritime Frequency Reference

| Channel | Frequency | Purpose |
|---------|-----------|---------|
| 16 | 156.8 MHz | International Distress |
| 70 | 156.525 MHz | DSC Digital Calling |
| 6 | 156.3 MHz | Ship-to-Ship |
| 13 | 156.65 MHz | Navigation Safety |
| 87/88 | 161.975/162.025 MHz | AIS |

## CI/CD Integration

```yaml
# GitHub Actions Example
- name: Install Playwright
  run: npx playwright install --with-deps

- name: Run Tests
  run: npm test

- name: Upload Report
  uses: actions/upload-artifact@v3
  if: always()
  with:
    name: playwright-report
    path: test-results/
```

## Best Practices

1. **Adaptive Selectors**: Use semantic selectors that adapt to UI changes
2. **Explicit Waits**: Use `waitForLoadState()` and `waitForSelector()`
3. **Error Handling**: Check element existence before interaction
4. **Performance**: Monitor FPS and memory in performance tests
5. **Screenshots**: Capture on failure for debugging

## Troubleshooting

### Common Issues

**SDR Not Connected**
```bash
# Check if SDRplay API is installed
ls /usr/local/lib/libsdrplay*

# Verify device permissions
ls -la /dev/bus/usb/
```

**OpenWebRX Not Starting**
```bash
# Check if port 8073 is in use
lsof -i:8073

# Start mock server for testing
python3 -m http.server 8073
```

**WebGL Not Rendering**
```bash
# Run with GPU enabled
npx playwright test --project=performance
```

## Contributing

1. Follow the existing test structure
2. Use `RFTestUtils` for common operations
3. Add maritime-specific frequencies to utils
4. Keep tests focused and minimal
5. Document any new test patterns

---

*"Perfection is achieved not when there is nothing more to add, but when there is nothing left to take away."* - Antoine de Saint-Exupéry
