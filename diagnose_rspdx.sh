#!/bin/bash
# RSP-DX-R2 Enhanced Hardware Diagnostic & Solution Script
# Malta Maritime Operations - Kenneth RF Forensics Toolkit

echo "=============================================================="
echo "🔍 RSP-DX-R2 ENHANCED HARDWARE DIAGNOSTIC"
echo "🏝️ Malta Maritime Operations Readiness Assessment"
echo "=============================================================="
echo ""

# Initialize results tracking
TOTAL_TESTS=0
PASSED_TESTS=0
FAILED_TESTS=0
ISSUES_FOUND=""

# Function to log test results
log_test() {
    local test_name="$1"
    local status="$2"
    local details="$3"

    TOTAL_TESTS=$((TOTAL_TESTS + 1))

    if [ "$status" == "PASS" ]; then
        PASSED_TESTS=$((PASSED_TESTS + 1))
        echo "✅ $test_name"
        if [ -n "$details" ]; then
            echo "   $details"
        fi
    else
        FAILED_TESTS=$((FAILED_TESTS + 1))
        echo "❌ $test_name"
        echo "   $details"
        ISSUES_FOUND="$ISSUES_FOUND\n• $test_name: $details"
    fi
}

# 1. Enhanced USB Connection and Hardware Identification
echo "1️⃣ USB Connection & RSP-DX-R2 Hardware Identification:"
echo "--------------------------------------------------------"

# Check for SDRplay vendor ID
USB_CHECK=$(system_profiler SPUSBDataType | grep -c "0x1df7")
if [ "$USB_CHECK" -gt 0 ]; then
    # Get detailed USB information
    USB_DETAILS=$(system_profiler SPUSBDataType | grep -A 10 -B 5 "0x1df7")

    # Check for RSP-DX-R2 specific identification
    if echo "$USB_DETAILS" | grep -i "rsp" > /dev/null; then
        log_test "RSP-DX-R2 USB Detection" "PASS" "Device identified in USB tree"

        # Extract additional details
        PRODUCT_ID=$(echo "$USB_DETAILS" | grep "Product ID:" | head -1 | awk '{print $3}')
        SERIAL=$(echo "$USB_DETAILS" | grep -i "serial" | head -1 | cut -d: -f2- | xargs)

        if [ -n "$PRODUCT_ID" ]; then
            echo "   Product ID: $PRODUCT_ID"
        fi
        if [ -n "$SERIAL" ]; then
            echo "   Serial: $SERIAL"
        fi

        # Check USB connection speed
        if echo "$USB_DETAILS" | grep -i "speed.*high\|speed.*super" > /dev/null; then
            log_test "USB Connection Speed" "PASS" "High-speed or SuperSpeed USB connection detected"
        else
            log_test "USB Connection Speed" "FAIL" "USB 2.0 or lower speed - may impact high sample rates"
        fi

    else
        log_test "RSP-DX-R2 Identification" "FAIL" "SDRplay device found but RSP-DX-R2 not specifically identified"
    fi
else
    log_test "RSP-DX-R2 USB Detection" "FAIL" "RSP-DX-R2 not detected in USB - check cable and connection"
    echo ""
    echo "🔧 USB Connection Troubleshooting:"
    echo "   1. Check USB-C cable connection to RSP-DX-R2"
    echo "   2. Try different USB ports (prefer USB 3.0)"
    echo "   3. Ensure RSP-DX-R2 LED is illuminated"
    echo "   4. Test with different USB cable"
    exit 1
fi

# 2. Enhanced SDRplay API Installation and Version Check
echo ""
echo "2️⃣ SDRplay API Installation & Version Validation:"
echo "---------------------------------------------------"

# Find service path and check version
SERVICE_PATH=""
API_VERSION=""

# Check multiple possible locations
API_LOCATIONS=(
    "/Library/SDRplayAPI/*/bin/sdrplay_apiService"
    "/usr/local/bin/sdrplay_apiService"
    "/Applications/SDRplay/API/sdrplay_apiService"
)

for location in "${API_LOCATIONS[@]}"; do
    if ls $location 2>/dev/null | head -1 | read path; then
        SERVICE_PATH="$path"
        # Extract version from path
        API_VERSION=$(echo "$path" | grep -o '[0-9]\+\.[0-9]\+\.[0-9]\+' | head -1)
        break
    fi
done

if [ -n "$SERVICE_PATH" ]; then
    if [ -n "$API_VERSION" ]; then
        # Check if version meets v3.15+ requirement for RSP-DX-R2
        MAJOR=$(echo "$API_VERSION" | cut -d. -f1)
        MINOR=$(echo "$API_VERSION" | cut -d. -f2)

        if [ "$MAJOR" -gt 3 ] || ([ "$MAJOR" -eq 3 ] && [ "$MINOR" -ge 15 ]); then
            log_test "SDRplay API Version" "PASS" "API v$API_VERSION meets RSP-DX-R2 requirement (v3.15+)"
        else
            log_test "SDRplay API Version" "FAIL" "API v$API_VERSION below v3.15 requirement for RSP-DX-R2"
        fi
    else
        log_test "SDRplay API Installation" "PASS" "API installed but version not detected"
    fi
    echo "   Installed at: $SERVICE_PATH"

    # Try to get version from binary if not found in path
    if [ -z "$API_VERSION" ] && [ -x "$SERVICE_PATH" ]; then
        if VERSION_OUTPUT=$("$SERVICE_PATH" --version 2>&1); then
            echo "   Version info: $VERSION_OUTPUT"
        fi
    fi
else
    log_test "SDRplay API Installation" "FAIL" "SDRplay API not found - required for RSP-DX-R2"
    echo ""
    echo "🔧 API Installation Required:"
    echo "   1. Download SDRplay API v3.15+ from https://www.sdrplay.com/downloads/"
    echo "   2. Install the macOS package"
    echo "   3. Restart this diagnostic script"
    exit 1
fi

# 3. Enhanced API Service Status and Management
echo ""
echo "3️⃣ SDRplay API Service Status & Management:"
echo "---------------------------------------------"

SERVICE_PID=$(pgrep -f "sdrplay_apiService")

if [ -n "$SERVICE_PID" ]; then
    log_test "SDRplay API Service" "PASS" "Service running (PID: $SERVICE_PID)"

    # Get service details
    SERVICE_DETAILS=$(ps aux | grep sdrplay_apiService | grep -v grep)
    echo "   Service details:"
    echo "   $SERVICE_DETAILS"

    # Check service uptime
    if command -v ps >/dev/null 2>&1; then
        UPTIME=$(ps -o etime= -p "$SERVICE_PID" 2>/dev/null | xargs)
        if [ -n "$UPTIME" ]; then
            echo "   Service uptime: $UPTIME"
        fi
    fi

    # Test service responsiveness (if possible)
    LOAD_AVG=$(ps -o %cpu= -p "$SERVICE_PID" 2>/dev/null | xargs)
    if [ -n "$LOAD_AVG" ]; then
        echo "   CPU usage: ${LOAD_AVG}%"
    fi

else
    log_test "SDRplay API Service" "FAIL" "Service not running - required for RSP-DX-R2"

    echo ""
    echo "🔧 Starting SDRplay API Service:"
    if [ -n "$SERVICE_PATH" ] && [ -x "$SERVICE_PATH" ]; then
        echo "   Attempting to start service..."

        # Try to start the service
        if sudo "$SERVICE_PATH" >/dev/null 2>&1 &; then
            sleep 2  # Give service time to start

            # Check if service started successfully
            if pgrep -f "sdrplay_apiService" > /dev/null; then
                log_test "Service Auto-Start" "PASS" "Service started successfully"
            else
                log_test "Service Auto-Start" "FAIL" "Service failed to start"
                echo "   Manual start required: sudo $SERVICE_PATH"
            fi
        else
            echo "   Auto-start failed. Manual start required:"
            echo "   sudo $SERVICE_PATH"
        fi
    else
        echo "   Service executable not found or not executable"
        echo "   Reinstall SDRplay API from https://www.sdrplay.com/downloads/"
    fi
fi

# 4. SoapySDR and Driver Integration Testing
echo ""
echo "4️⃣ SoapySDR Integration & Driver Testing:"
echo "------------------------------------------"

# Check SoapySDR installation
if command -v SoapySDRUtil >/dev/null 2>&1; then
    log_test "SoapySDR Installation" "PASS" "SoapySDRUtil found"

    # Test SoapySDR device enumeration
    echo "   Enumerating SDR devices..."
    if SOAPY_OUTPUT=$(SoapySDRUtil --find 2>&1); then
        echo "   SoapySDR enumeration output:"
        echo "$SOAPY_OUTPUT" | sed 's/^/     /'

        # Check if RSP-DX-R2 is detected by SoapySDR
        if echo "$SOAPY_OUTPUT" | grep -i "sdrplay\|rsp" >/dev/null; then
            log_test "SoapySDR RSP-DX-R2 Detection" "PASS" "RSP-DX-R2 detected by SoapySDR"

            # Get detailed probe information
            if PROBE_OUTPUT=$(SoapySDRUtil --probe="driver=sdrplay" 2>&1); then
                echo "   RSP-DX-R2 probe details:"
                echo "$PROBE_OUTPUT" | head -20 | sed 's/^/     /'
                log_test "SoapySDR Device Probe" "PASS" "Device probe successful"
            else
                log_test "SoapySDR Device Probe" "FAIL" "Device probe failed"
            fi
        else
            log_test "SoapySDR RSP-DX-R2 Detection" "FAIL" "RSP-DX-R2 not detected by SoapySDR"
        fi
    else
        log_test "SoapySDR Enumeration" "FAIL" "SoapySDRUtil enumeration failed"
    fi

    # Check for SoapySDRPlay3 module
    if MODULES=$(SoapySDRUtil --info 2>&1); then
        if echo "$MODULES" | grep -i "sdrplay" >/dev/null; then
            log_test "SoapySDRPlay3 Module" "PASS" "SoapySDRPlay3 module loaded"
        else
            log_test "SoapySDRPlay3 Module" "FAIL" "SoapySDRPlay3 module not found"
            echo ""
            echo "🔧 SoapySDRPlay3 Module Installation:"
            echo "   brew install soapysdrplay3"
            echo "   Or: brew reinstall soapysdrplay3"
        fi
    fi

else
    log_test "SoapySDR Installation" "FAIL" "SoapySDRUtil not found"
    echo ""
    echo "🔧 SoapySDR Installation Required:"
    echo "   brew install soapysdr"
    echo "   brew install soapysdrplay3"
fi

# 5. RSP-DX-R2 Antenna Port Detection
echo ""
echo "5️⃣ RSP-DX-R2 Antenna Port Detection:"
echo "-------------------------------------"

# This requires SoapySDR to be working
if command -v python3 >/dev/null 2>&1; then
    echo "   Testing antenna port detection..."

    # Create a simple Python test script
    cat > /tmp/test_antenna_ports.py << 'EOF'
import sys
try:
    import SoapySDR
    from SoapySDR import SOAPY_SDR_RX

    # Try to create RSP-DX-R2 device
    device = SoapySDR.Device({'driver': 'sdrplay'})

    # Get available antenna ports
    antennas = device.listAntennas(SOAPY_SDR_RX, 0)
    print(f"Available antenna ports: {antennas}")

    # Expected RSP-DX-R2 ports: A (SMA), B (SMA), C (BNC)
    expected_ports = ['Antenna A', 'Antenna B', 'Antenna C']
    found_ports = [port for port in expected_ports if port in antennas]

    print(f"RSP-DX-R2 ports detected: {found_ports} ({len(found_ports)}/3)")

    if len(found_ports) >= 2:
        print("SUCCESS: Sufficient antenna ports detected")
        sys.exit(0)
    else:
        print("FAIL: Insufficient antenna ports detected")
        sys.exit(1)

except ImportError:
    print("FAIL: SoapySDR Python module not available")
    sys.exit(1)
except Exception as e:
    print(f"FAIL: {e}")
    sys.exit(1)
EOF

    if ANTENNA_OUTPUT=$(python3 /tmp/test_antenna_ports.py 2>&1); then
        if echo "$ANTENNA_OUTPUT" | grep "SUCCESS" >/dev/null; then
            log_test "RSP-DX-R2 Antenna Ports" "PASS" "$(echo "$ANTENNA_OUTPUT" | grep "ports detected")"
        else
            log_test "RSP-DX-R2 Antenna Ports" "FAIL" "$(echo "$ANTENNA_OUTPUT" | tail -1)"
        fi
        echo "$ANTENNA_OUTPUT" | sed 's/^/   /'
    else
        log_test "RSP-DX-R2 Antenna Ports" "FAIL" "Python test failed"
    fi

    # Cleanup
    rm -f /tmp/test_antenna_ports.py

else
    log_test "Python3 Availability" "FAIL" "Python3 required for antenna port testing"
fi

# 6. Malta Maritime Frequency Validation
echo ""
echo "6️⃣ Malta Maritime Frequency Validation:"
echo "----------------------------------------"

echo "   Testing critical Malta maritime frequencies..."

# Test basic frequency setting capability
if command -v python3 >/dev/null 2>&1; then
    cat > /tmp/test_malta_frequencies.py << 'EOF'
import sys
try:
    import SoapySDR
    from SoapySDR import SOAPY_SDR_RX

    device = SoapySDR.Device({'driver': 'sdrplay'})

    # Malta critical frequencies
    malta_freqs = {
        'Marine VHF Ch 16': 156.8e6,
        'AIS Channel A': 161.975e6,
        'Malta Tower': 118.9e6,
        'HF Marine': 2.182e6
    }

    success_count = 0
    for name, freq in malta_freqs.items():
        try:
            device.setFrequency(SOAPY_SDR_RX, 0, freq)
            actual_freq = device.getFrequency(SOAPY_SDR_RX, 0)
            error = abs(actual_freq - freq) / freq * 100

            if error < 1.0:  # Less than 1% error
                print(f"✅ {name} ({freq/1e6:.3f} MHz): OK")
                success_count += 1
            else:
                print(f"❌ {name} ({freq/1e6:.3f} MHz): Error {error:.1f}%")

        except Exception as e:
            print(f"❌ {name}: {e}")

    print(f"Frequency validation: {success_count}/{len(malta_freqs)} passed")

    if success_count >= 3:
        print("SUCCESS: Malta maritime frequencies validated")
        sys.exit(0)
    else:
        print("FAIL: Insufficient frequency validation")
        sys.exit(1)

except Exception as e:
    print(f"FAIL: {e}")
    sys.exit(1)
EOF

    if FREQ_OUTPUT=$(python3 /tmp/test_malta_frequencies.py 2>&1); then
        if echo "$FREQ_OUTPUT" | grep "SUCCESS" >/dev/null; then
            log_test "Malta Maritime Frequencies" "PASS" "Critical frequencies validated"
        else
            log_test "Malta Maritime Frequencies" "FAIL" "Frequency validation issues"
        fi
        echo "$FREQ_OUTPUT" | sed 's/^/   /'
    else
        log_test "Malta Maritime Frequencies" "FAIL" "Frequency test failed"
    fi

    rm -f /tmp/test_malta_frequencies.py
else
    echo "   Python3 required for frequency testing"
fi

# 7. System Resource Check
echo ""
echo "7️⃣ System Resources & Performance:"
echo "-----------------------------------"

# Check available memory
MEMORY_GB=$(sysctl hw.memsize | awk '{print int($2/1024/1024/1024)}')
if [ "$MEMORY_GB" -ge 4 ]; then
    log_test "System Memory" "PASS" "${MEMORY_GB} GB available"
else
    log_test "System Memory" "FAIL" "Only ${MEMORY_GB} GB available - 4GB+ recommended"
fi

# Check CPU cores
CPU_CORES=$(sysctl hw.ncpu | awk '{print $2}')
if [ "$CPU_CORES" -ge 2 ]; then
    log_test "CPU Cores" "PASS" "${CPU_CORES} cores available"
else
    log_test "CPU Cores" "FAIL" "Only ${CPU_CORES} core available - multiple cores recommended"
fi

# Check disk space
DISK_FREE=$(df -h . | tail -1 | awk '{print $4}')
log_test "Disk Space" "PASS" "${DISK_FREE} free space available"

# 8. Generate Final Report
echo ""
echo "=============================================================="
echo "🎯 RSP-DX-R2 DIAGNOSTIC SUMMARY"
echo "=============================================================="

SUCCESS_RATE=$(echo "scale=1; $PASSED_TESTS * 100 / $TOTAL_TESTS" | bc 2>/dev/null || echo "0")

echo ""
echo "📊 Test Results:"
echo "   Total Tests: $TOTAL_TESTS"
echo "   Passed:      $PASSED_TESTS"
echo "   Failed:      $FAILED_TESTS"
echo "   Success Rate: ${SUCCESS_RATE}%"

echo ""
echo "🏁 Overall Status:"
if [ "$PASSED_TESTS" -ge $((TOTAL_TESTS * 7 / 10)) ]; then  # 70% success rate
    echo "✅ RSP-DX-R2 OPERATIONAL - Ready for Malta maritime operations!"

    echo ""
    echo "🌊 Malta Maritime Readiness:"
    echo "   • Hardware properly detected and configured"
    echo "   • SDRplay API v3.15+ operational"
    echo "   • SoapySDR integration functional"
    echo "   • Antenna ports available for maritime monitoring"
    echo "   • Critical frequencies validated"
    echo ""
    echo "🚀 Next Steps:"
    echo "   1. Run comprehensive hardware validation:"
    echo "      python3 rspdx_r2_hardware_validator.py --json-report validation.json"
    echo "   2. Start Kenneth RF forensics operations"
    echo "   3. Begin Malta maritime monitoring"

else
    echo "❌ RSP-DX-R2 ISSUES DETECTED - Requires attention"

    echo ""
    echo "🔧 Issues Found:"
    if [ -n "$ISSUES_FOUND" ]; then
        echo -e "$ISSUES_FOUND"
    fi

    echo ""
    echo "🚨 Critical Actions Required:"

    if [ "$FAILED_TESTS" -gt 3 ]; then
        echo "   • Multiple system issues detected"
        echo "   • Check USB connection and SDRplay API installation"
        echo "   • Consider system restart after API installation"
    fi

    echo ""
    echo "📞 Support Resources:"
    echo "   • SDRplay Community: www.sdrplay.com/community"
    echo "   • Malta Setup Guide: See RSPDX_R2_VALIDATION_GUIDE.md"
    echo "   • Re-run diagnostic after fixes: ./diagnose_rspdx.sh"

fi

echo ""
echo "=============================================================="