#!/bin/bash

echo "================================"
echo "Test 1: FIFO Order with 4 Workers"
echo "================================"
echo ""
echo "Creating 12 tasks with 2s delay..."
echo ""

for i in {1..12}; do
    curl -s -X POST http://localhost:8030/api/v1/test/mock-session \
      -H "Content-Type: application/json" \
      -d '{"delay": 2.0, "should_fail": false}' | \
      python3 -c "import sys, json; d=json.load(sys.stdin); print(f'Task {i:2d}: {d[\"task_id\"][:8]}... | Position: {d[\"queue_position\"]}')"
done

echo ""
echo "Queue state after creating 12 tasks:"
curl -s http://localhost:8030/api/v1/queue/stats | python3 -m json.tool

echo ""
echo "Waiting 8 seconds for tasks to process..."
sleep 8

echo ""
echo "Final state:"
curl -s http://localhost:8030/api/v1/queue/stats | python3 -m json.tool

echo ""
echo "================================"
echo "Test 2: Queue Overflow (429)"
echo "================================"
echo ""
echo "Step 1: Fill queue with 100 tasks (60s delay to keep them in queue)"

# Create 100 tasks in background
for i in {1..100}; do
    curl -s -X POST http://localhost:8030/api/v1/test/mock-session \
      -H "Content-Type: application/json" \
      -d '{"delay": 60.0, "should_fail": false}' > /dev/null 2>&1
    
    if [ $((i % 20)) -eq 0 ]; then
        echo "Created $i tasks..."
    fi
done

echo ""
echo "Queue state after filling:"
curl -s http://localhost:8030/api/v1/queue/stats | python3 -m json.tool

echo ""
echo "Step 2: Try to add more tasks (should get 429)..."
echo ""

for i in {1..5}; do
    HTTP_CODE=$(curl -s -o /tmp/response.json -w "%{http_code}" \
      -X POST http://localhost:8030/api/v1/test/mock-session \
      -H "Content-Type: application/json" \
      -d '{"delay": 1.0, "should_fail": false}')
    
    if [ "$HTTP_CODE" = "200" ]; then
        echo "Task $i: ✓ Accepted (200)"
    elif [ "$HTTP_CODE" = "429" ]; then
        echo "Task $i: ✗ REJECTED (429)"
        cat /tmp/response.json | python3 -m json.tool
    else
        echo "Task $i: ? Unexpected code: $HTTP_CODE"
    fi
done

echo ""
echo "================================"
echo "Test 3: Failure Handling"
echo "================================"
echo ""
echo "Creating 5 tasks that will fail (1s delay)..."

# Kill long-running tasks first
curl -s -X POST http://localhost:8030/api/v1/test/mock-session \
  -H "Content-Type: application/json" \
  -d '{"delay": 0.1, "should_fail": false}' > /dev/null

sleep 2

for i in {1..5}; do
    curl -s -X POST http://localhost:8030/api/v1/test/mock-session \
      -H "Content-Type: application/json" \
      -d '{"delay": 0.5, "should_fail": true}' | \
      python3 -c "import sys, json; d=json.load(sys.stdin); print(f'Task {i}: {d[\"task_id\"][:8]}...')"
done

echo ""
echo "Waiting 3 seconds for tasks to fail..."
sleep 3

echo ""
echo "Final stats:"
curl -s http://localhost:8030/api/v1/queue/stats | python3 -m json.tool

echo ""
echo "================================"
echo "ALL TESTS COMPLETE"
echo "================================"
