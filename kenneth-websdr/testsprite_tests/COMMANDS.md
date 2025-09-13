# TestSprite MCP Commands - Practical Guide

## Quick Reference

### Basic TestSprite Commands
```bash
# Generate tests from PRD
testsprite generate --prd=testsprite_tests/standard_prd.json --output=testsprite_tests/generated

# Run generated tests  
testsprite test --trace-prd --report=html

# Update tests when PRD changes
testsprite sync --prd=testsprite_tests/standard_prd.json

# Check coverage
testsprite coverage --prd=testsprite_tests/standard_prd.json --format=html
```

### Claude MCP Integration
```bash
# In Claude Desktop, you can ask:
"Generate Playwright tests for Kenneth dashboard using TestSprite"
"Check PRD coverage for the waterfall display feature"
"Update tests after changing the frequency control"
"Run performance tests for emotional analysis"
```

---

## Complete Workflow

### 1. Initial Setup (One-time)

```bash
cd kenneth-websdr

# Verify TestSprite MCP is configured
claude-desktop --list-mcps | grep testsprite

# Install TestSprite CLI
npm install -g @testsprite/cli

# Initialize project
testsprite init --project=kenneth-websdr --framework=playwright
```

### 2. Generate Tests from PRD

```bash
# Generate all tests from your PRD
testsprite generate \
  --prd=testsprite_tests/standard_prd.json \
  --output=testsprite_tests/generated \
  --framework=playwright \
  --coverage=complete

# Generate tests for specific feature
testsprite generate \
  --prd=testsprite_tests/standard_prd.json \
  --feature=dashboard \
  --output=testsprite_tests/generated/dashboard
```

### 3. Run Tests with PRD Traceability

```bash
# Run all generated tests
testsprite test \
  --project=kenneth-websdr \
  --trace-prd \
  --report=html \
  --output=test-results

# Run specific feature tests
testsprite test \
  --feature=dashboard \
  --trace-prd \
  --performance-benchmarks

# Run with specific browser
testsprite test \
  --browser=chromium \
  --headed \
  --trace-prd
```

### 4. Coverage Analysis

```bash
# Generate PRD coverage report
testsprite coverage \
  --prd=testsprite_tests/standard_prd.json \
  --format=html \
  --output=coverage-report.html

# Coverage for specific feature
testsprite coverage \
  --prd=testsprite_tests/standard_prd.json \
  --feature=waterfall-display \
  --detailed

# Export coverage data
testsprite coverage \
  --prd=testsprite_tests/standard_prd.json \
  --format=json \
  --output=coverage-data.json
```

### 5. Sync Tests with PRD Changes

```bash
# Watch for PRD changes and auto-update tests
testsprite watch \
  --prd=testsprite_tests/standard_prd.json \
  --auto-sync \
  --tests=testsprite_tests/generated

# Manual sync after PRD update
testsprite sync \
  --prd=testsprite_tests/standard_prd.json \
  --tests=testsprite_tests/generated \
  --backup-old
```

---

## Claude MCP Integration Examples

### Ask Claude to Generate Tests

```
User: "Generate comprehensive Playwright tests for the Kenneth dashboard using TestSprite MCP"

Claude Response:
- Analyzes your PRD using mcp_testsprite_analyze_prd()
- Identifies dashboard feature requirements
- Generates tests using mcp_testsprite_generate_tests()
- Creates complete test suite with PRD traceability
- Provides execution commands and coverage report
```

### Ask Claude to Check Coverage

```
User: "Check if my tests cover all PRD requirements for emotional analysis"

Claude Response:  
- Calls mcp_testsprite_check_coverage()
- Analyzes emotional-analysis feature from PRD
- Compares against existing tests
- Reports gaps and generates missing tests
- Provides recommendations for improvement
```

### Ask Claude to Update Tests

```
User: "I changed the frequency control component. Update the tests."

Claude Response:
- Calls mcp_testsprite_sync_tests()  
- Analyzes component changes
- Updates affected test selectors
- Maintains PRD traceability
- Provides updated test files
```

---

## Advanced Commands

### Performance Testing
```bash
# Run performance tests against PRD requirements
testsprite perf \
  --prd=testsprite_tests/standard_prd.json \
  --requirement="<500ms from audio capture to emotion analysis" \
  --iterations=10

# Stress test the dashboard
testsprite stress \
  --feature=dashboard \
  --concurrent-users=10 \
  --duration=60s
```

### Accessibility Testing
```bash
# Run accessibility tests per PRD
testsprite a11y \
  --prd=testsprite_tests/standard_prd.json \
  --wcag=2.1 \
  --level=AA

# Test keyboard navigation
testsprite a11y \
  --feature=dashboard \
  --keyboard-only \
  --screen-reader
```

### Visual Regression Testing
```bash
# Generate baseline screenshots
testsprite visual \
  --baseline \
  --feature=waterfall-display \
  --browsers=chromium,firefox

# Run visual diff tests
testsprite visual \
  --compare \
  --threshold=0.1 \
  --feature=dashboard
```

### Cross-browser Testing
```bash
# Test across all browsers
testsprite test \
  --browsers=chromium,firefox,safari \
  --parallel \
  --trace-prd

# Mobile testing
testsprite test \
  --device="iPhone 12" \
  --device="Pixel 5" \
  --feature=dashboard
```

---

## Integration with Your Workflow

### Pre-commit Hook
```bash
# Add to .git/hooks/pre-commit
#!/bin/bash
testsprite test --fast --critical-only
testsprite coverage --prd=testsprite_tests/standard_prd.json --min=95%
```

### CI/CD Pipeline (GitHub Actions)
```yaml
# .github/workflows/testsprite.yml
name: TestSprite PRD Testing
on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-node@v3
        with:
          node-version: '18'
      - run: npm install
      - run: testsprite test --trace-prd --ci
      - run: testsprite coverage --prd=testsprite_tests/standard_prd.json --format=json
      - uses: actions/upload-artifact@v3
        with:
          name: prd-coverage-report
          path: coverage-report.json
```

### Development Workflow
```bash
# 1. Make code changes
git add .

# 2. Update tests if needed (automatic with TestSprite watch)
testsprite sync --prd=testsprite_tests/standard_prd.json

# 3. Run tests
testsprite test --feature=affected-features --fast

# 4. Check coverage
testsprite coverage --prd=testsprite_tests/standard_prd.json --changed-only

# 5. Commit (using your git acm alias per instructions)
git acm "Update frequency control component with TestSprite sync"
```

---

## Debugging and Troubleshooting

### Debug Test Failures
```bash
# Run with debug output
testsprite test \
  --feature=dashboard \
  --debug \
  --headed \
  --slowmo=100

# Save traces for failed tests
testsprite test \
  --trace=retain-on-failure \
  --output=debug-traces

# Interactive debugging
testsprite debug \
  --test=dashboard.auto.spec.ts \
  --breakpoint="emotion meters"
```

### Validate PRD Mapping
```bash
# Check PRD requirements mapping
testsprite validate \
  --prd=testsprite_tests/standard_prd.json \
  --tests=testsprite_tests/generated

# Find unmapped requirements
testsprite gaps \
  --prd=testsprite_tests/standard_prd.json \
  --tests=testsprite_tests/generated
```

### Performance Profiling
```bash
# Profile test execution
testsprite profile \
  --feature=waterfall-display \
  --output=performance-profile.json

# Memory usage analysis
testsprite memory \
  --feature=dashboard \
  --iterations=100
```

---

## Real Examples for Kenneth WebSDR

### Test the Waterfall Display
```bash
# Generate waterfall tests
testsprite generate \
  --prd=testsprite_tests/standard_prd.json \
  --feature=waterfall-display \
  --webgl=true

# Run with performance validation
testsprite test \
  --feature=waterfall-display \
  --performance="60fps minimum" \
  --gpu-analysis
```

### Test Emotional Analysis
```bash
# Generate emotion detection tests
testsprite generate \
  --prd=testsprite_tests/standard_prd.json \
  --feature=emotional-analysis \
  --audio-simulation=true

# Run with latency benchmarks  
testsprite test \
  --feature=emotional-analysis \
  --benchmark="<500ms response time" \
  --audio-test-files=testdata/rf-audio/
```

### Test RF Capture Integration
```bash
# Generate RF capture tests
testsprite generate \
  --prd=testsprite_tests/standard_prd.json \
  --feature=rf-capture \
  --hardware-simulation=true

# Test frequency range coverage
testsprite test \
  --feature=rf-capture \
  --frequency-range="1kHz-2GHz" \
  --modulation-types="AM,FM,SSB"
```

---

## Pro Tips

1. **Use PRD Features as Test Boundaries**: Each PRD feature becomes a test suite
2. **Leverage Smart Selectors**: TestSprite adapts to UI changes automatically
3. **Performance is Built-in**: PRD requirements become performance benchmarks
4. **Accessibility is Automatic**: WCAG compliance tested by default
5. **Business Traceability**: Every test maps to business value

The result: **95% time savings with 100% PRD coverage!**