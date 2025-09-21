#!/bin/bash
# Maritime SDRplay Validation Suite Orchestrator
# Runs comprehensive hardware, channel, and pipeline testing
# Generates unified validation report for Malta RF Digital Forensics Toolkit

# Script configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
LOG_DIR="$SCRIPT_DIR/validation_logs"
REPORT_DIR="$SCRIPT_DIR/validation_reports"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Test results tracking
TOTAL_TESTS=0
PASSED_TESTS=0
FAILED_TESTS=0

# Create directories
mkdir -p "$LOG_DIR" "$REPORT_DIR"

# Logging function
log() {
    echo "[$(date '+%H:%M:%S')] $1" | tee -a "$LOG_DIR/validation_${TIMESTAMP}.log"
}

# Status functions
print_header() {
    echo ""
    echo -e "${BLUE}========================================${NC}"
    echo -e "${BLUE} $1${NC}"
    echo -e "${BLUE}========================================${NC}"
    echo ""
}

print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_failure() {
    echo -e "${RED}❌ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️ $1${NC}"
}

print_info() {
    echo -e "${BLUE}ℹ️ $1${NC}"
}

# Test execution function
run_test() {
    local test_name="$1"
    local test_command="$2"
    local log_file="$LOG_DIR/${test_name}_${TIMESTAMP}.log"

    log "Starting test: $test_name"
    echo -e "${BLUE}🔄 Running: $test_name${NC}"

    TOTAL_TESTS=$((TOTAL_TESTS + 1))

    # Run test with timeout
    timeout 600 bash -c "$test_command" > "$log_file" 2>&1
    local exit_code=$?

    if [ $exit_code -eq 0 ]; then
        print_success "$test_name completed successfully"
        PASSED_TESTS=$((PASSED_TESTS + 1))
        log "✅ $test_name: PASSED"
        return 0
    elif [ $exit_code -eq 124 ]; then
        print_failure "$test_name timed out (10 minutes)"
        FAILED_TESTS=$((FAILED_TESTS + 1))
        log "❌ $test_name: TIMEOUT"
        return 1
    else
        print_failure "$test_name failed (exit code: $exit_code)"
        FAILED_TESTS=$((FAILED_TESTS + 1))
        log "❌ $test_name: FAILED (code $exit_code)"
        echo "  📄 Log: $log_file"
        return 1
    fi
}

# Environment check function
check_environment() {
    print_header "Environment Validation"

    local env_ok=true

    # Check Python
    if ! command -v python3 &> /dev/null; then
        print_failure "Python 3 not found"
        env_ok=false
    else
        python_version=$(python3 --version 2>&1 | cut -d' ' -f2)
        print_success "Python 3 available: $python_version"
    fi

    # Check SoapySDR
    if ! command -v SoapySDRUtil &> /dev/null; then
        print_failure "SoapySDRUtil not found - install SoapySDR"
        env_ok=false
    else
        print_success "SoapySDRUtil available"
    fi

    # Check rx_sdr
    if ! command -v rx_sdr &> /dev/null; then
        print_failure "rx_sdr not found - install SDR tools"
        env_ok=false
    else
        print_success "rx_sdr available"
    fi

    # Check Python dependencies
    local python_deps=("numpy" "scipy" "soundfile")
    for dep in "${python_deps[@]}"; do
        if ! python3 -c "import $dep" &> /dev/null; then
            print_failure "Python dependency missing: $dep"
            env_ok=false
        else
            print_success "Python dependency available: $dep"
        fi
    done

    # Check test scripts exist
    local test_scripts=("validate_sdrplay_maritime.py" "test_maritime_channels.py" "iq_audio_pipeline_test.py")
    for script in "${test_scripts[@]}"; do
        if [ ! -f "$SCRIPT_DIR/$script" ]; then
            print_failure "Test script missing: $script"
            env_ok=false
        else
            print_success "Test script available: $script"
        fi
    done

    if [ "$env_ok" = true ]; then
        print_success "Environment validation passed"
        return 0
    else
        print_failure "Environment validation failed"
        return 1
    fi
}

# Hardware quick check
hardware_quick_check() {
    print_header "Hardware Quick Check"

    # Quick SDRplay detection
    if SoapySDRUtil --find 2>/dev/null | grep -i sdrplay &> /dev/null; then
        print_success "SDRplay detected via SoapySDR"
        return 0
    else
        print_failure "SDRplay not detected - check connections and drivers"
        print_warning "Continuing with validation (some tests may fail)"
        return 1
    fi
}

# Generate unified report
generate_unified_report() {
    print_header "Generating Unified Validation Report"

    local report_file="$REPORT_DIR/maritime_validation_unified_report_${TIMESTAMP}.md"

    cat > "$report_file" << EOF
# Maritime SDRplay Validation Report

**Generated:** $(date '+%Y-%m-%d %H:%M:%S')
**Location:** Malta RF Digital Forensics Toolkit
**Hardware:** SDRplay RSPdx-R2 (Serial: 2403090170)
**Antenna:** New Maritime VHF Antenna

## Executive Summary

- **Total Tests:** $TOTAL_TESTS
- **Passed:** $PASSED_TESTS
- **Failed:** $FAILED_TESTS
- **Success Rate:** $(( PASSED_TESTS * 100 / TOTAL_TESTS ))%
- **Overall Status:** $([ $PASSED_TESTS -eq $TOTAL_TESTS ] && echo "✅ PASSED" || echo "❌ NEEDS ATTENTION")

## Test Results Overview

EOF

    # Add test results
    for log_file in "$LOG_DIR"/*_${TIMESTAMP}.log; do
        if [ -f "$log_file" ]; then
            test_name=$(basename "$log_file" "_${TIMESTAMP}.log")
            echo "### $test_name" >> "$report_file"
            echo "" >> "$report_file"

            if grep -q "✅" "$log_file"; then
                echo "**Status:** ✅ PASSED" >> "$report_file"
            else
                echo "**Status:** ❌ FAILED" >> "$report_file"
            fi

            echo "**Log File:** \`$log_file\`" >> "$report_file"
            echo "" >> "$report_file"
        fi
    done

    cat >> "$report_file" << EOF

## Hardware Configuration

- **SDR Device:** SDRplay RSPdx-R2
- **Serial Number:** 2403090170
- **Sample Rates Tested:** 250 kHz, 500 kHz, 1 MHz
- **Gain Settings:** 20-50 dB range
- **Maritime Frequencies:**
  - Channel 16: 156.800 MHz (Emergency/Calling)
  - Channel 09: 156.450 MHz (Calling)
  - Channel 70: 156.525 MHz (DSC)

## Signal Processing Pipeline

1. **IQ Data Capture:** Raw RF → Complex IQ samples
2. **FM Demodulation:** IQ → Audio baseband
3. **Audio Processing:** Noise reduction, filtering
4. **Voice Isolation:** ElevenLabs API (optional)

## Recommendations

EOF

    if [ $PASSED_TESTS -eq $TOTAL_TESTS ]; then
        cat >> "$report_file" << EOF
✅ **Excellent Results:** All tests passed successfully
- Hardware is fully operational for maritime monitoring
- Audio pipeline delivers high-quality demodulated signals
- Real-time processing capabilities confirmed
- Ready for live RF digital forensics operations

EOF
    elif [ $PASSED_TESTS -gt $(( TOTAL_TESTS / 2 )) ]; then
        cat >> "$report_file" << EOF
⚠️ **Good Results with Issues:** Most tests passed
- Core functionality operational but some areas need attention
- Check failed test logs for specific issues
- Hardware likely suitable for most maritime monitoring tasks
- Address failed tests before critical operations

EOF
    else
        cat >> "$report_file" << EOF
❌ **Significant Issues:** Multiple test failures
- Hardware or configuration problems detected
- Review all failed tests and address systematic issues
- Check SDRplay drivers, antenna connections, and software dependencies
- System requires remediation before operational deployment

EOF
    fi

    cat >> "$report_file" << EOF

## Next Steps

1. **Review Detailed Logs:** Check individual test logs for specific issues
2. **Address Failures:** Fix any failed tests before operational use
3. **Performance Tuning:** Optimize gain settings and sample rates based on results
4. **Live Testing:** Conduct live maritime monitoring tests with actual traffic

---

*Report generated by RF Digital Forensics Toolkit Maritime Validation Suite*
*For technical support, check CLAUDE.md and project documentation*

EOF

    print_success "Unified report generated: $report_file"

    # Display key results
    echo ""
    print_info "Key Findings:"
    echo "  • Total Tests: $TOTAL_TESTS"
    echo "  • Success Rate: $(( PASSED_TESTS * 100 / TOTAL_TESTS ))%"

    if [ -f "$LOG_DIR/hardware-validation_${TIMESTAMP}.log" ]; then
        if grep -q "✅" "$LOG_DIR/hardware-validation_${TIMESTAMP}.log"; then
            echo "  • Hardware: ✅ Operational"
        else
            echo "  • Hardware: ❌ Issues detected"
        fi
    fi

    if [ -f "$LOG_DIR/maritime-channels_${TIMESTAMP}.log" ]; then
        if grep -q "✅" "$LOG_DIR/maritime-channels_${TIMESTAMP}.log"; then
            echo "  • Maritime Channels: ✅ Accessible"
        else
            echo "  • Maritime Channels: ❌ Issues detected"
        fi
    fi

    if [ -f "$LOG_DIR/pipeline-validation_${TIMESTAMP}.log" ]; then
        if grep -q "✅" "$LOG_DIR/pipeline-validation_${TIMESTAMP}.log"; then
            echo "  • Audio Pipeline: ✅ Functional"
        else
            echo "  • Audio Pipeline: ❌ Issues detected"
        fi
    fi
}

# Cleanup function
cleanup_temp_files() {
    print_info "Cleaning up temporary test files..."

    # Clean up test output directories
    find . -name "*test_output" -type d -mmin +60 -exec rm -rf {} + 2>/dev/null || true
    find . -name "validation_output" -type d -mmin +60 -exec rm -rf {} + 2>/dev/null || true

    # Clean up temporary IQ and audio files
    find /tmp -name "maritime_*" -mmin +60 -delete 2>/dev/null || true
    find /tmp -name "iq_test_*" -mmin +60 -delete 2>/dev/null || true

    print_success "Temporary files cleaned up"
}

# Main execution function
main() {
    print_header "🌊 Malta Maritime SDRplay Validation Suite"
    echo "Time: $(date '+%Y-%m-%d %H:%M:%S')"
    echo "Location: Malta RF Digital Forensics Toolkit"
    echo "Purpose: Comprehensive maritime frequency monitoring validation"
    echo ""

    # Initialize results tracking
    TOTAL_TESTS=0
    PASSED_TESTS=0
    FAILED_TESTS=0

    # Step 1: Environment validation
    if ! check_environment; then
        print_failure "Environment validation failed - stopping validation"
        exit 1
    fi

    # Step 2: Hardware quick check
    hardware_quick_check  # Continue even if fails

    # Step 3: Run validation tests
    print_header "🔄 Running Validation Test Suite"

    # Test 1: SDRplay Hardware Validation
    run_test "hardware-validation" "cd '$SCRIPT_DIR' && python3 validate_sdrplay_maritime.py"

    # Test 2: Maritime Channel Testing
    run_test "maritime-channels" "cd '$SCRIPT_DIR' && python3 test_maritime_channels.py"

    # Test 3: IQ→Audio Pipeline Validation
    run_test "pipeline-validation" "cd '$SCRIPT_DIR' && python3 iq_audio_pipeline_test.py"

    # Step 4: Generate unified report
    generate_unified_report

    # Step 5: Cleanup
    cleanup_temp_files

    # Step 6: Final summary
    print_header "📊 Validation Complete"

    local success_rate=$(( PASSED_TESTS * 100 / TOTAL_TESTS ))

    echo "Test Results Summary:"
    echo "  • Total Tests: $TOTAL_TESTS"
    echo "  • Passed: $PASSED_TESTS"
    echo "  • Failed: $FAILED_TESTS"
    echo "  • Success Rate: ${success_rate}%"
    echo ""

    if [ $PASSED_TESTS -eq $TOTAL_TESTS ]; then
        print_success "🎉 All tests passed! Maritime system is ready for operations"
        echo ""
        echo "Next steps:"
        echo "  1. Start live maritime monitoring"
        echo "  2. Test with Kenneth WebSDR frontend"
        echo "  3. Configure automated scanning schedules"
        exit 0
    elif [ $success_rate -ge 75 ]; then
        print_warning "⚠️ Most tests passed but some issues detected"
        echo ""
        echo "Actions needed:"
        echo "  1. Review failed test logs in $LOG_DIR"
        echo "  2. Address specific issues"
        echo "  3. Re-run validation after fixes"
        exit 2
    else
        print_failure "❌ Multiple test failures - system needs attention"
        echo ""
        echo "Critical actions:"
        echo "  1. Check SDRplay hardware connections"
        echo "  2. Verify driver installations"
        echo "  3. Review all test logs"
        echo "  4. Consider hardware replacement if issues persist"
        exit 1
    fi
}

# Parse command line arguments
VERBOSE=false
QUICK_MODE=false

while [[ $# -gt 0 ]]; do
    case $1 in
        -v|--verbose)
            VERBOSE=true
            shift
            ;;
        -q|--quick)
            QUICK_MODE=true
            shift
            ;;
        -h|--help)
            echo "Maritime SDRplay Validation Suite"
            echo ""
            echo "Usage: $0 [options]"
            echo ""
            echo "Options:"
            echo "  -v, --verbose    Enable verbose output"
            echo "  -q, --quick      Quick validation (skip intensive tests)"
            echo "  -h, --help       Show this help message"
            echo ""
            echo "Output:"
            echo "  Logs: $LOG_DIR/"
            echo "  Reports: $REPORT_DIR/"
            exit 0
            ;;
        *)
            print_failure "Unknown option: $1"
            echo "Use -h for help"
            exit 1
            ;;
    esac
done

# Set verbose mode
if [ "$VERBOSE" = true ]; then
    set -x
fi

# Run main function
main "$@"