#!/bin/bash
echo "TEST 1: FIFO with 4 workers"
echo "Creating 12 tasks with 2s delay..."
for i in {1..12}; do
    curl -s -X POST http://localhost:8030/api/v1/test/mock-session \
      -H "Content-Type: application/json" \
      -d '{"delay": 2.0, "should_fail": false}' | \
      python3 -c "import sys, json; d=json.load(sys.stdin); print(f'Task {i:2d}: Position {d[\"queue_position\"]}')"
done

echo ""
echo "Immediate state:"
curl -s http://localhost:8030/api/v1/queue/stats | python3 -c "import sys, json; d=json.load(sys.stdin); print(f'Queue: {d[\"queue_size\"]}, Active: {d[\"active_tasks\"]}')"

sleep 3
echo "After 3s:"
curl -s http://localhost:8030/api/v1/queue/stats | python3 -c "import sys, json; d=json.load(sys.stdin); print(f'Queue: {d[\"queue_size\"]}, Active: {d[\"active_tasks\"]}, Completed: {d[\"completed_tasks\"]}')"

sleep 3
echo "After 6s (should be done):"
curl -s http://localhost:8030/api/v1/queue/stats | python3 -c "import sys, json; d=json.load(sys.stdin); print(f'Queue: {d[\"queue_size\"]}, Active: {d[\"active_tasks\"]}, Completed: {d[\"completed_tasks\"]}')"

echo ""
echo "TEST 2: Queue Overflow"
echo "Filling with 100 tasks (30s delay)..."
for i in {1..100}; do
    curl -s -X POST http://localhost:8030/api/v1/test/mock-session \
      -H "Content-Type: application/json" \
      -d '{"delay": 30.0, "should_fail": false}' > /dev/null 2>&1
done

echo "Queue filled. Trying to add 3 more..."
for i in {1..3}; do
    HTTP_CODE=$(curl -s -o /tmp/resp.json -w "%{http_code}" \
      -X POST http://localhost:8030/api/v1/test/mock-session \
      -H "Content-Type: application/json" \
      -d '{"delay": 1.0, "should_fail": false}')
    
    if [ "$HTTP_CODE" = "429" ]; then
        echo "Task $i: ✗ REJECTED (429) - Queue full!"
    else
        echo "Task $i: ✓ Accepted ($HTTP_CODE)"
    fi
done
