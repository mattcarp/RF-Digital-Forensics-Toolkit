#!/bin/bash
"""
Maritime Voice Isolation Test Orchestration Script

Comprehensive test orchestration for ElevenLabs maritime voice isolation pipeline.
Tests all components, validates integration, and generates comprehensive reports.

Usage:
    ./run_elevenlabs_maritime_test.sh [OPTIONS]

Options:
    --quick         Run quick validation tests only
    --full          Run comprehensive full test suite (default)
    --setup-only    Run credential setup and basic validation only
    --cost-limit    Maximum cost for processing tests (default: $2.00)
    --no-processing Skip actual ElevenLabs processing (API validation only)
    --help          Show this help message

Author: RF Digital Forensics Toolkit
License: MIT
"""

# Script configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$SCRIPT_DIR"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
TEST_SESSION_ID="maritime_test_$TIMESTAMP"
TEST_RESULTS_DIR="$PROJECT_ROOT/test_results/$TEST_SESSION_ID"

# Test configuration
DEFAULT_COST_LIMIT=2.00
COST_LIMIT=${COST_LIMIT:-$DEFAULT_COST_LIMIT}
QUICK_MODE=false
FULL_MODE=true
SETUP_ONLY=false
NO_PROCESSING=false
VERBOSE=true

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
WHITE='\033[1;37m'
NC='\033[0m' # No Color

# Test tracking
TESTS_PASSED=0
TESTS_FAILED=0
TESTS_TOTAL=0
TEST_ERRORS=()

# Function to print colored output
print_header() {
    echo -e "\n${WHITE}================================================================================================${NC}"
    echo -e "${WHITE}  $1${NC}"
    echo -e "${WHITE}================================================================================================${NC}\n"
}

print_success() {
    echo -e "${GREEN}✓${NC} $1"
    ((TESTS_PASSED++))
    ((TESTS_TOTAL++))
}

print_error() {
    echo -e "${RED}❌${NC} $1"
    TEST_ERRORS+=("$1")
    ((TESTS_FAILED++))
    ((TESTS_TOTAL++))
}

print_warning() {
    echo -e "${YELLOW}⚠️${NC} $1"
}

print_info() {
    echo -e "${BLUE}ℹ️${NC} $1"
}

print_step() {
    echo -e "${CYAN}🔍${NC} $1"
}

# Help function
show_help() {
    cat << EOF
Maritime Voice Isolation Test Orchestration Script

This script orchestrates comprehensive testing of the ElevenLabs maritime voice
isolation pipeline, including API validation, audio processing, cost control,
and quality validation.

USAGE:
    ./run_elevenlabs_maritime_test.sh [OPTIONS]

OPTIONS:
    --quick         Run quick validation tests only (~2 minutes)
    --full          Run comprehensive full test suite (~10-15 minutes, default)
    --setup-only    Run credential setup and basic validation only
    --cost-limit N  Maximum cost for processing tests (default: \$2.00)
    --no-processing Skip actual ElevenLabs processing (API validation only)
    --help          Show this help message

EXAMPLES:
    # Full test suite with default settings
    ./run_elevenlabs_maritime_test.sh

    # Quick validation only
    ./run_elevenlabs_maritime_test.sh --quick

    # Setup and validation without processing
    ./run_elevenlabs_maritime_test.sh --no-processing

    # Full test with custom cost limit
    ./run_elevenlabs_maritime_test.sh --cost-limit 5.00

REQUIREMENTS:
    - ElevenLabs API key configured in .env file
    - Python 3.8+ with required dependencies
    - Maritime audio samples (batch files or RF captures)
    - Internet connectivity for API testing

OUTPUTS:
    Test results saved to: test_results/$TEST_SESSION_ID/
    - Comprehensive test report (JSON)
    - Individual component test results
    - Quality validation reports
    - Cost analysis and recommendations

EOF
}

# Parse command line arguments
parse_arguments() {
    while [[ $# -gt 0 ]]; do
        case $1 in
            --quick)
                QUICK_MODE=true
                FULL_MODE=false
                shift
                ;;
            --full)
                FULL_MODE=true
                QUICK_MODE=false
                shift
                ;;
            --setup-only)
                SETUP_ONLY=true
                QUICK_MODE=false
                FULL_MODE=false
                shift
                ;;
            --cost-limit)
                COST_LIMIT="$2"
                shift 2
                ;;
            --no-processing)
                NO_PROCESSING=true
                shift
                ;;
            --help)
                show_help
                exit 0
                ;;
            *)
                echo "Unknown option: $1"
                echo "Use --help for usage information"
                exit 1
                ;;
        esac
    done
}

# Setup test environment
setup_test_environment() {
    print_header "SETTING UP TEST ENVIRONMENT"

    # Create test results directory
    print_step "Creating test results directory..."
    mkdir -p "$TEST_RESULTS_DIR"
    if [[ $? -eq 0 ]]; then
        print_success "Test directory created: $TEST_RESULTS_DIR"
    else
        print_error "Failed to create test directory"
        return 1
    fi

    # Change to project root
    cd "$PROJECT_ROOT" || {
        print_error "Cannot change to project root: $PROJECT_ROOT"
        return 1
    }

    # Check Python availability
    print_step "Checking Python environment..."
    if command -v python3 &> /dev/null; then
        PYTHON_VERSION=$(python3 --version)
        print_success "Python available: $PYTHON_VERSION"
    else
        print_error "Python 3 not found. Please install Python 3.8+"
        return 1
    fi

    # Check for required files
    print_step "Checking required files..."
    required_files=(
        "setup_elevenlabs_credentials.py"
        "test_elevenlabs_maritime.py"
        "maritime_voice_isolation_pipeline.py"
        "batch_cost_controller.py"
        "maritime_audio_quality_validator.py"
    )

    for file in "${required_files[@]}"; do
        if [[ -f "$file" ]]; then
            print_success "Found: $file"
        else
            print_error "Missing required file: $file"
            return 1
        fi
    done

    # Log test configuration
    cat > "$TEST_RESULTS_DIR/test_config.json" << EOF
{
    "test_session_id": "$TEST_SESSION_ID",
    "timestamp": "$(date -Iseconds)",
    "test_mode": "$(if $QUICK_MODE; then echo 'quick'; elif $SETUP_ONLY; then echo 'setup-only'; else echo 'full'; fi)",
    "cost_limit": $COST_LIMIT,
    "no_processing": $NO_PROCESSING,
    "project_root": "$PROJECT_ROOT",
    "python_version": "$PYTHON_VERSION"
}
EOF

    return 0
}

# Test 1: Environment and Prerequisites
test_environment_prerequisites() {
    print_header "ENVIRONMENT & PREREQUISITES TESTING"

    print_step "Checking .env file configuration..."
    if [[ -f ".env" ]]; then
        if grep -q "ELEVENLABS_API_KEY" ".env"; then
            print_success ".env file contains ElevenLabs API key"
        else
            print_warning ".env file exists but no ElevenLabs API key found"
        fi
    else
        print_warning "No .env file found - credentials may need setup"
    fi

    print_step "Checking for batch files..."
    batch_files=($(find . -name "elevenlabs_batch_*.txt" 2>/dev/null))
    if [[ ${#batch_files[@]} -gt 0 ]]; then
        print_success "Found ${#batch_files[@]} batch files for testing"
        for batch_file in "${batch_files[@]::3}"; do  # Show first 3
            echo "  • $(basename "$batch_file")"
        done
        if [[ ${#batch_files[@]} -gt 3 ]]; then
            echo "  • ... and $((${#batch_files[@]} - 3)) more"
        fi
    else
        print_warning "No batch files found (elevenlabs_batch_*.txt)"
    fi

    print_step "Checking for RF capture directories..."
    capture_dirs=($(find . -name "rf_captures" -type d 2>/dev/null))
    if [[ ${#capture_dirs[@]} -gt 0 ]]; then
        for capture_dir in "${capture_dirs[@]}"; do
            hunt_dirs=($(find "$capture_dir" -name "autonomous_hunt_*" -type d 2>/dev/null))
            if [[ ${#hunt_dirs[@]} -gt 0 ]]; then
                print_success "Found ${#hunt_dirs[@]} RF capture directories in $capture_dir"
                break
            fi
        done
    else
        print_warning "No RF capture directories found"
    fi

    print_step "Checking Python dependencies..."
    python3 -c "import requests, numpy, json, pathlib" 2>/dev/null
    if [[ $? -eq 0 ]]; then
        print_success "Core Python dependencies available"
    else
        print_error "Missing required Python dependencies"
        print_info "Install with: pip install requests numpy"
        return 1
    fi

    return 0
}

# Test 2: Credential Setup and Validation
test_credential_setup() {
    print_header "CREDENTIAL SETUP & VALIDATION"

    # Check if API key is already configured
    print_step "Checking existing API key configuration..."
    if [[ -f ".env" ]] && grep -q "ELEVENLABS_API_KEY=" ".env"; then
        api_key=$(grep "ELEVENLABS_API_KEY=" ".env" | cut -d'=' -f2 | tr -d '"')
        if [[ -n "$api_key" ]] && [[ "$api_key" != "your_elevenlabs_api_key_here" ]]; then
            print_success "ElevenLabs API key already configured"
        else
            print_warning "API key placeholder found - needs configuration"
            if [[ "$SETUP_ONLY" == true ]] || [[ "$QUICK_MODE" == false ]]; then
                print_step "Running credential setup..."
                python3 setup_elevenlabs_credentials.py 2>&1 | tee "$TEST_RESULTS_DIR/credential_setup.log"
                if [[ ${PIPESTATUS[0]} -eq 0 ]]; then
                    print_success "Credential setup completed"
                else
                    print_error "Credential setup failed - check log for details"
                    return 1
                fi
            fi
        fi
    else
        print_error "No .env file or API key configuration found"
        if [[ "$SETUP_ONLY" == true ]] || [[ "$QUICK_MODE" == false ]]; then
            print_step "Running credential setup..."
            python3 setup_elevenlabs_credentials.py 2>&1 | tee "$TEST_RESULTS_DIR/credential_setup.log"
            if [[ ${PIPESTATUS[0]} -eq 0 ]]; then
                print_success "Credential setup completed"
            else
                print_error "Credential setup failed - check log for details"
                return 1
            fi
        else
            return 1
        fi
    fi

    return 0
}

# Test 3: API Connectivity and Maritime Processing
test_api_maritime_processing() {
    if [[ "$SETUP_ONLY" == true ]]; then
        return 0
    fi

    print_header "API CONNECTIVITY & MARITIME PROCESSING TESTING"

    print_step "Running comprehensive maritime API tests..."
    python3 test_elevenlabs_maritime.py 2>&1 | tee "$TEST_RESULTS_DIR/maritime_api_test.log"
    test_exit_code=${PIPESTATUS[0]}

    # Parse results from the test output
    if [[ $test_exit_code -eq 0 ]]; then
        print_success "Maritime API testing completed successfully"

        # Extract key metrics from log
        if grep -q "API Connectivity Results:" "$TEST_RESULTS_DIR/maritime_api_test.log"; then
            api_results=$(grep "API Connectivity Results:" "$TEST_RESULTS_DIR/maritime_api_test.log" | tail -1)
            print_info "$api_results"
        fi

        if grep -q "Maritime Processing Results:" "$TEST_RESULTS_DIR/maritime_api_test.log"; then
            processing_results=$(grep "Maritime Processing Results:" "$TEST_RESULTS_DIR/maritime_api_test.log" | tail -1)
            print_info "$processing_results"
        fi

        if grep -q "Total processing cost:" "$TEST_RESULTS_DIR/maritime_api_test.log"; then
            cost_info=$(grep "Total processing cost:" "$TEST_RESULTS_DIR/maritime_api_test.log" | tail -1)
            print_info "$cost_info"
        fi

    else
        print_error "Maritime API testing failed - check log for details"

        # Show last few lines of error log
        if [[ -f "$TEST_RESULTS_DIR/maritime_api_test.log" ]]; then
            echo -e "\n${RED}Last few lines of error log:${NC}"
            tail -10 "$TEST_RESULTS_DIR/maritime_api_test.log"
        fi
        return 1
    fi

    return 0
}

# Test 4: Cost Controller Validation
test_cost_controller() {
    if [[ "$SETUP_ONLY" == true ]] || [[ "$QUICK_MODE" == true ]]; then
        return 0
    fi

    print_header "COST CONTROLLER VALIDATION"

    # Find batch files for cost analysis
    batch_file=$(find . -name "elevenlabs_batch_*.txt" | head -1)
    if [[ -z "$batch_file" ]]; then
        print_warning "No batch files found - skipping cost controller test"
        return 0
    fi

    print_step "Testing cost controller with batch file: $(basename "$batch_file")"
    python3 batch_cost_controller.py --strategy balanced --budget "$COST_LIMIT" 2>&1 | tee "$TEST_RESULTS_DIR/cost_controller_test.log"
    cost_exit_code=${PIPESTATUS[0]}

    if [[ $cost_exit_code -eq 0 ]]; then
        print_success "Cost controller validation completed"

        # Extract processing analysis
        if grep -q "Processing Analysis" "$TEST_RESULTS_DIR/cost_controller_test.log"; then
            analysis_info=$(grep -A 5 "Processing Analysis" "$TEST_RESULTS_DIR/cost_controller_test.log")
            echo -e "\n${BLUE}Cost Analysis Results:${NC}"
            echo "$analysis_info"
        fi
    else
        print_error "Cost controller validation failed"
        return 1
    fi

    return 0
}

# Test 5: Quality Validator Testing
test_quality_validator() {
    if [[ "$SETUP_ONLY" == true ]] || [[ "$QUICK_MODE" == true ]]; then
        return 0
    fi

    print_header "QUALITY VALIDATOR TESTING"

    # Find batch files for quality validation
    batch_file=$(find . -name "elevenlabs_batch_*.txt" | head -1)
    if [[ -z "$batch_file" ]]; then
        print_warning "No batch files found - skipping quality validator test"
        return 0
    fi

    print_step "Testing quality validator with batch file: $(basename "$batch_file")"
    python3 maritime_audio_quality_validator.py --batch "$batch_file" --output-dir "$TEST_RESULTS_DIR/quality_validation" 2>&1 | tee "$TEST_RESULTS_DIR/quality_validator_test.log"
    quality_exit_code=${PIPESTATUS[0]}

    if [[ $quality_exit_code -eq 0 ]]; then
        print_success "Quality validator testing completed"

        # Check for generated reports
        if [[ -d "$TEST_RESULTS_DIR/quality_validation" ]]; then
            report_files=($(find "$TEST_RESULTS_DIR/quality_validation" -name "*.json"))
            if [[ ${#report_files[@]} -gt 0 ]]; then
                print_info "Generated ${#report_files[@]} quality validation reports"
            fi
        fi
    else
        print_error "Quality validator testing failed"
        return 1
    fi

    return 0
}

# Test 6: Pipeline Integration Test
test_pipeline_integration() {
    if [[ "$SETUP_ONLY" == true ]] || [[ "$NO_PROCESSING" == true ]]; then
        return 0
    fi

    print_header "PIPELINE INTEGRATION TESTING"

    print_step "Running maritime voice isolation pipeline (dry run)..."
    python3 maritime_voice_isolation_pipeline.py --dry-run --budget "$COST_LIMIT" 2>&1 | tee "$TEST_RESULTS_DIR/pipeline_dry_run.log"
    dry_run_exit_code=${PIPESTATUS[0]}

    if [[ $dry_run_exit_code -eq 0 ]]; then
        print_success "Pipeline dry run completed successfully"

        # Show dry run results
        if grep -q "Found.*maritime audio files" "$TEST_RESULTS_DIR/pipeline_dry_run.log"; then
            discovery_info=$(grep "Found.*maritime audio files" "$TEST_RESULTS_DIR/pipeline_dry_run.log")
            print_info "$discovery_info"
        fi

        if grep -q "After cost filtering:" "$TEST_RESULTS_DIR/pipeline_dry_run.log"; then
            filtering_info=$(grep "After cost filtering:" "$TEST_RESULTS_DIR/pipeline_dry_run.log")
            print_info "$filtering_info"
        fi

        if [[ "$FULL_MODE" == true ]]; then
            print_step "Running limited pipeline processing test..."
            # Run with very limited budget for actual processing test
            limited_budget=$(echo "$COST_LIMIT * 0.5" | bc 2>/dev/null || echo "1.0")

            python3 maritime_voice_isolation_pipeline.py --budget "$limited_budget" 2>&1 | tee "$TEST_RESULTS_DIR/pipeline_processing_test.log"
            processing_exit_code=${PIPESTATUS[0]}

            if [[ $processing_exit_code -eq 0 ]]; then
                print_success "Pipeline processing test completed"

                # Extract processing results
                if grep -q "Summary:" "$TEST_RESULTS_DIR/pipeline_processing_test.log"; then
                    summary_info=$(grep "Summary:" "$TEST_RESULTS_DIR/pipeline_processing_test.log" | tail -1)
                    print_info "$summary_info"
                fi
            else
                print_warning "Pipeline processing test encountered issues - check log"
            fi
        fi
    else
        print_error "Pipeline dry run failed"
        return 1
    fi

    return 0
}

# Generate comprehensive test report
generate_test_report() {
    print_header "GENERATING COMPREHENSIVE TEST REPORT"

    local report_file="$TEST_RESULTS_DIR/comprehensive_test_report.json"
    local summary_file="$TEST_RESULTS_DIR/test_summary.txt"

    # Calculate success rate
    local success_rate=0
    if [[ $TESTS_TOTAL -gt 0 ]]; then
        success_rate=$(echo "scale=2; $TESTS_PASSED * 100 / $TESTS_TOTAL" | bc 2>/dev/null || echo "0")
    fi

    # Generate JSON report
    cat > "$report_file" << EOF
{
    "test_session": {
        "session_id": "$TEST_SESSION_ID",
        "timestamp": "$(date -Iseconds)",
        "test_mode": "$(if $QUICK_MODE; then echo 'quick'; elif $SETUP_ONLY; then echo 'setup-only'; else echo 'full'; fi)",
        "cost_limit": $COST_LIMIT,
        "no_processing": $NO_PROCESSING
    },
    "test_results": {
        "total_tests": $TESTS_TOTAL,
        "tests_passed": $TESTS_PASSED,
        "tests_failed": $TESTS_FAILED,
        "success_rate_percent": $success_rate
    },
    "test_errors": $(printf '%s\n' "${TEST_ERRORS[@]}" | jq -R . | jq -s .),
    "files_generated": [
        $(find "$TEST_RESULTS_DIR" -type f -name "*.log" -o -name "*.json" | sed 's|'"$TEST_RESULTS_DIR"'/||g' | jq -R . | paste -sd, -)
    ],
    "recommendations": $(generate_recommendations_json)
}
EOF

    # Generate human-readable summary
    cat > "$summary_file" << EOF
MARITIME VOICE ISOLATION TEST RESULTS SUMMARY
=============================================
Test Session ID: $TEST_SESSION_ID
Test Date: $(date)
Test Mode: $(if $QUICK_MODE; then echo 'Quick Validation'; elif $SETUP_ONLY; then echo 'Setup Only'; else echo 'Full Test Suite'; fi)

OVERALL RESULTS:
• Total Tests: $TESTS_TOTAL
• Passed: $TESTS_PASSED
• Failed: $TESTS_FAILED
• Success Rate: ${success_rate}%

TEST STATUS:
$(if [[ $success_rate -ge 80 ]]; then
    echo "✅ EXCELLENT: System ready for maritime voice isolation production use"
elif [[ $success_rate -ge 60 ]]; then
    echo "⚠️  GOOD: System functional but may need optimization"
else
    echo "❌ NEEDS WORK: Significant issues need resolution before production use"
fi)

$(if [[ ${#TEST_ERRORS[@]} -gt 0 ]]; then
    echo "ERRORS ENCOUNTERED:"
    printf '• %s\n' "${TEST_ERRORS[@]}"
    echo
fi)

NEXT STEPS:
$(if [[ $success_rate -ge 80 ]]; then
    echo "• Begin processing maritime audio files with the pipeline"
    echo "• Monitor costs and quality through the validation tools"
    echo "• Scale up batch processing as needed"
elif [[ $success_rate -ge 60 ]]; then
    echo "• Review and resolve failed tests"
    echo "• Optimize configuration for better performance"
    echo "• Run focused tests on problem areas"
else
    echo "• Resolve critical errors before proceeding"
    echo "• Check API credentials and connectivity"
    echo "• Verify all required files and dependencies"
fi)

DETAILED LOGS:
• Test results directory: $TEST_RESULTS_DIR
• Individual test logs available in the results directory
• JSON report: comprehensive_test_report.json

EOF

    print_success "Comprehensive test report generated"
    print_info "Report location: $report_file"
    print_info "Summary: $summary_file"

    # Display summary
    echo -e "\n${WHITE}TEST SUMMARY:${NC}"
    cat "$summary_file" | tail -n +4  # Skip the header we already showed
}

# Generate recommendations JSON
generate_recommendations_json() {
    local recommendations=()

    if [[ $TESTS_FAILED -eq 0 ]]; then
        recommendations+=("\"All tests passed - system ready for production use\"")
        recommendations+=("\"Begin maritime audio processing with confidence\"")
        recommendations+=("\"Monitor costs and quality metrics during operations\"")
    else
        if grep -q "API key" <<< "${TEST_ERRORS[*]}"; then
            recommendations+=("\"Configure ElevenLabs API key using setup_elevenlabs_credentials.py\"")
        fi

        if grep -q "dependencies" <<< "${TEST_ERRORS[*]}"; then
            recommendations+=("\"Install missing Python dependencies: pip install -r requirements.txt\"")
        fi

        if grep -q "batch files" <<< "${TEST_ERRORS[*]}"; then
            recommendations+=("\"Ensure maritime audio batch files are available for testing\"")
        fi

        recommendations+=("\"Review individual test logs for specific error details\"")
        recommendations+=("\"Re-run tests after resolving identified issues\"")
    fi

    # Add cost optimization recommendations if applicable
    if [[ "$COST_LIMIT" != "$DEFAULT_COST_LIMIT" ]]; then
        recommendations+=("\"Custom cost limit used: \$${COST_LIMIT} - monitor spending closely\"")
    fi

    printf '[%s]' "$(IFS=,; echo "${recommendations[*]}")"
}

# Cleanup function
cleanup() {
    print_info "Cleaning up temporary files..."
    # Add any cleanup tasks here
    return 0
}

# Main execution function
main() {
    # Setup signal handlers
    trap cleanup EXIT
    trap 'print_error "Test interrupted by user"; cleanup; exit 1' INT TERM

    # Parse arguments
    parse_arguments "$@"

    # Show test configuration
    print_header "MARITIME VOICE ISOLATION TEST SUITE"
    echo -e "${BLUE}Test Configuration:${NC}"
    echo "• Test Mode: $(if $QUICK_MODE; then echo 'Quick Validation'; elif $SETUP_ONLY; then echo 'Setup Only'; else echo 'Full Test Suite'; fi)"
    echo "• Cost Limit: \$${COST_LIMIT}"
    echo "• Processing: $(if $NO_PROCESSING; then echo 'Disabled'; else echo 'Enabled'; fi)"
    echo "• Session ID: $TEST_SESSION_ID"

    # Setup test environment
    if ! setup_test_environment; then
        print_error "Failed to setup test environment"
        exit 1
    fi

    # Run test phases
    local test_phases=(
        "test_environment_prerequisites"
        "test_credential_setup"
    )

    # Add additional test phases based on mode
    if [[ "$SETUP_ONLY" == false ]]; then
        test_phases+=(
            "test_api_maritime_processing"
        )

        if [[ "$QUICK_MODE" == false ]]; then
            test_phases+=(
                "test_cost_controller"
                "test_quality_validator"
                "test_pipeline_integration"
            )
        fi
    fi

    # Execute test phases
    for phase in "${test_phases[@]}"; do
        if ! $phase; then
            print_error "Test phase failed: $phase"
            # Continue with other tests even if one fails
        fi
    done

    # Generate comprehensive report
    generate_test_report

    # Final status
    local success_rate=0
    if [[ $TESTS_TOTAL -gt 0 ]]; then
        success_rate=$(echo "scale=0; $TESTS_PASSED * 100 / $TESTS_TOTAL" | bc 2>/dev/null || echo "0")
    fi

    echo
    if [[ $success_rate -ge 80 ]]; then
        print_success "Maritime voice isolation testing PASSED (${success_rate}% success rate)"
        echo -e "${GREEN}🎉 Your RF Digital Forensics Toolkit is ready for maritime voice isolation!${NC}"
        exit 0
    elif [[ $success_rate -ge 60 ]]; then
        print_warning "Maritime voice isolation testing PARTIALLY SUCCESSFUL (${success_rate}% success rate)"
        echo -e "${YELLOW}⚠️  Review failed tests before production use${NC}"
        exit 1
    else
        print_error "Maritime voice isolation testing FAILED (${success_rate}% success rate)"
        echo -e "${RED}❌ Significant issues need resolution${NC}"
        exit 1
    fi
}

# Execute main function if script is run directly
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main "$@"
fi