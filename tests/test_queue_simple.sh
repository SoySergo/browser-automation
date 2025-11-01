#!/bin/bash

echo "=== Testing Queue Implementation ==="
echo ""

# Check queue stats
echo "1. Initial queue statistics:"
curl -s http://localhost:8030/api/v1/queue/stats | python3 -m json.tool
echo ""

# Check health
echo "2. Health check:"
curl -s http://localhost:8030/api/v1/health | python3 -m json.tool
echo ""

# Create a session
echo "3. Creating a test session..."
TASK_ID=$(curl -s -X POST http://localhost:8030/api/v1/session/create \
  -H "Content-Type: application/json" \
  -d @test_request_minimal.json | python3 -c "import sys, json; print(json.load(sys.stdin)['task_id'])")

echo "Created task: $TASK_ID"
echo ""

# Check task status
echo "4. Task status:"
curl -s http://localhost:8030/api/v1/task/$TASK_ID | python3 -m json.tool
echo ""

# Check queue stats again
echo "5. Queue statistics after creating task:"
curl -s http://localhost:8030/api/v1/queue/stats | python3 -m json.tool
echo ""

echo "=== Test Complete ==="
