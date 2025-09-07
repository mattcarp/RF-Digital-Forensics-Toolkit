#!/bin/bash

# RF Digital Forensics Toolkit - Comprehensive Test Runner
# Elegant test execution with clear reporting

echo "╔════════════════════════════════════════════════════════════╗"
echo "║     RF Digital Forensics Toolkit - Test Suite              ║"
echo "║     Maximum Coverage, Minimum Redundancy                   ║"
echo "╔════════════════════════════════════════════════════════════╝"
echo ""

# Check if Playwright is installed
if ! command -v npx &> /dev/null; then
    echo "❌ npx not found. Please install Node.js first."
    exit 1
fi

# Install dependencies if needed
if [ ! -d "node_modules/@playwright" ]; then
    echo "📦 Installing Playwright..."
    npm install --save-dev @playwright/test
    npx playwright install
fi

# Start services if needed
echo "🚀 Starting test services..."

# Check if OpenWebRX is running
if ! lsof -i:8073 > /dev/null 2>&1; then
    echo "  Starting OpenWebRX+ mock server..."
    python3 -m http.server 8073 &
    SERVER_PID=$!
    sleep 2
fi

# Run tests based on argument
case "$1" in
    "core")
        echo "🧪 Running Core Tests..."
        npx playwright test tests/core/
        ;;
    "waterfall")
        echo "🌊 Running Waterfall Tests..."
        npx playwright test tests/waterfall/
        ;;
    "rf")
        echo "📡 Running RF Capture Tests..."
        npx playwright test tests/rf-capture/
        ;;
    "integration")
        echo "🔗 Running Integration Tests..."
        npx playwright test tests/integration/
        ;;
    "performance")
        echo "⚡ Running Performance Tests..."
        npx playwright test tests/performance/ --project=performance
        ;;
    "e2e")
        echo "🎯 Running End-to-End Tests..."
        npx playwright test tests/e2e/
        ;;
    "all")
        echo "🔄 Running All Tests..."
        npx playwright test
        ;;
    "ui")
        echo "🖥️  Opening Playwright UI..."
        npx playwright test --ui
        ;;
    "report")
        echo "📊 Opening Test Report..."
        npx playwright show-report
        ;;
    *)
        echo "Usage: $0 {core|waterfall|rf|integration|performance|e2e|all|ui|report}"
        echo ""
        echo "Test Categories:"
        echo "  core        - Core WebSDR functionality"
        echo "  waterfall   - Waterfall display and WebGL"
        echo "  rf          - RF capture and signal processing"
        echo "  integration - OpenWebRX+ integration"
        echo "  performance - Performance benchmarks"
        echo "  e2e         - End-to-end Kenneth workflows"
        echo "  all         - Run all tests"
        echo "  ui          - Open Playwright UI mode"
        echo "  report      - Show last test report"
        ;;
esac

# Cleanup
if [ ! -z "$SERVER_PID" ]; then
    echo ""
    echo "🧹 Cleaning up test server..."
    kill $SERVER_PID 2>/dev/null
fi

echo ""
echo "✅ Testing complete!"
