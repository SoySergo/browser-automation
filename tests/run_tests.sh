#!/bin/bash

# Test runner script for Browser Automation Service
# Usage: ./run_tests.sh [test_name]

set -e

BASE_URL="http://localhost:8030"
TESTS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "=================================="
echo "Browser Automation Service Tests"
echo "=================================="
echo ""

# Check if service is running
echo "Checking if service is running..."
if ! curl -s "${BASE_URL}/api/v1/health" > /dev/null 2>&1; then
    echo "❌ Service is not running at ${BASE_URL}"
    echo "Please start the service first:"
    echo "  docker-compose up -d"
    echo "  OR"
    echo "  uvicorn app.main:app --reload --host 0.0.0.0 --port 8030"
    exit 1
fi
echo "✅ Service is running"
echo ""

# Function to run a test
run_test() {
    local test_file=$1
    echo "Running: $test_file"
    echo "=================================="
    if [[ $test_file == *.py ]]; then
        python "$test_file"
    elif [[ $test_file == *.sh ]]; then
        bash "$test_file"
    fi
    echo ""
}

# If specific test provided, run it
if [ $# -eq 1 ]; then
    TEST_NAME=$1
    if [ -f "${TESTS_DIR}/${TEST_NAME}" ]; then
        run_test "${TESTS_DIR}/${TEST_NAME}"
    else
        echo "❌ Test file not found: ${TEST_NAME}"
        echo ""
        echo "Available tests:"
        ls -1 "${TESTS_DIR}"/test_*.py "${TESTS_DIR}"/test_*.sh 2>/dev/null | xargs -n1 basename
        exit 1
    fi
else
    # Run all tests
    echo "Running all tests..."
    echo ""
    
    # Run Python tests
    for test in "${TESTS_DIR}"/test_*.py; do
        if [ -f "$test" ]; then
            run_test "$test"
        fi
    done
    
    # Run shell tests
    for test in "${TESTS_DIR}"/test_*.sh; do
        if [ -f "$test" ] && [ -x "$test" ]; then
            run_test "$test"
        fi
    done
fi

echo "=================================="
echo "Tests completed!"
echo "=================================="
