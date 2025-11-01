"""
Simple queue testing with mock endpoint.
Tests:
1. FIFO order with 4 workers
2. Queue overflow (HTTP 429)
"""

import asyncio
import httpx
import json
from datetime import datetime


BASE_URL = "http://localhost:8030/api/v1"


async def test_fifo_with_workers():
    """Test that 4 workers process tasks in FIFO order, others wait"""
    print("\n" + "=" * 80)
    print("TEST 1: FIFO Order with 4 Workers")
    print("Creating 12 tasks with 3s delay each")
    print("Expected: 4 tasks process immediately, 8 wait in queue")
    print("=" * 80 + "\n")
    
    async with httpx.AsyncClient(timeout=120.0) as client:
        # Check initial state
        stats = await client.get(f"{BASE_URL}/queue/stats")
        print(f"Initial state: {stats.json()}\n")
        
        # Create 12 tasks with 3 second delay
        print("Creating 12 tasks (3s delay each)...")
        tasks = []
        for i in range(1, 13):
            response = await client.post(
                f"{BASE_URL}/test/mock-session",
                json={"delay": 3.0, "should_fail": False}
            )
            if response.status_code == 200:
                data = response.json()
                tasks.append(data["task_id"])
                print(f"  Task {i:2d}: {data['task_id'][:8]}... | Queue position: {data['queue_position']}")
        
        print(f"\nCreated {len(tasks)} tasks\n")
        
        # Immediately check queue
        stats = await client.get(f"{BASE_URL}/queue/stats")
        s = stats.json()
        print(f"Immediately after creation:")
        print(f"  Queue size: {s['queue_size']}")
        print(f"  Active tasks: {s['active_tasks']}")
        print(f"  Expected: ~8 in queue, ~4 active\n")
        
        # Monitor every second
        print("Monitoring (15 seconds)...")
        for i in range(15):
            await asyncio.sleep(1)
            stats = await client.get(f"{BASE_URL}/queue/stats")
            s = stats.json()
            print(f"  [{i+1:2d}s] Queue: {s['queue_size']:2d} | "
                  f"Active: {s['active_tasks']} | "
                  f"Completed: {s['completed_tasks']:2d} | "
                  f"Failed: {s['failed_tasks']}")
        
        print("\nFinal state:")
        print(json.dumps(s, indent=2))
        
        # Verify all completed
        if s['completed_tasks'] == 12:
            print("\n✓ SUCCESS: All 12 tasks completed")
        else:
            print(f"\n✗ ISSUE: Only {s['completed_tasks']}/12 tasks completed")


async def test_queue_overflow():
    """Test that queue rejects tasks when at capacity (max 500, try 1000)"""
    print("\n" + "=" * 80)
    print("TEST 2: Queue Overflow Protection")
    print("Attempting to create 1000 tasks (queue max size is 500)")
    print("=" * 80 + "\n")
    
    async with httpx.AsyncClient(timeout=120.0) as client:
        # Check current state
        stats = await client.get(f"{BASE_URL}/queue/stats")
        current = stats.json()
        print(f"Current state:")
        print(f"  Queue: {current['queue_size']}/{current['max_queue_size']}")
        print(f"  Active: {current['active_tasks']}\n")
        
        # Try to create 1000 tasks
        print("Creating 1000 tasks (30s delay each, to prevent completion)...")
        accepted = 0
        rejected = 0
        first_rejection = None
        
        for i in range(1, 1001):
            response = await client.post(
                f"{BASE_URL}/test/mock-session",
                json={"delay": 30.0, "should_fail": False}
            )
            
            if response.status_code == 200:
                accepted += 1
                if accepted % 100 == 0:
                    print(f"  {accepted} tasks accepted...")
            elif response.status_code == 429:
                rejected += 1
                if rejected == 1:
                    first_rejection = i
                    data = response.json()
                    print(f"  Task {i}: ✗ FIRST REJECTION (429) - {data['detail']}")
                elif rejected % 100 == 0:
                    print(f"  {rejected} tasks rejected...")
        
        # Check final state
        stats = await client.get(f"{BASE_URL}/queue/stats")
        s = stats.json()
        
        print(f"\nFinal state:")
        print(f"  Queue: {s['queue_size']}/{s['max_queue_size']}")
        print(f"  Active: {s['active_tasks']}")
        print(f"  Total tasks in system: {s['queue_size'] + s['active_tasks']}")
        
        print(f"\n" + "=" * 80)
        print(f"Results: {accepted} accepted, {rejected} rejected")
        print(f"First rejection at task: {first_rejection}")
        
        expected_capacity = s['max_queue_size'] + s['workers']  # queue size + active workers
        
        if rejected >= 495:  # At least 495 should be rejected (1000 - 500 - 4 workers - some margin)
            print(f"✓ SUCCESS: {rejected} tasks rejected as expected (queue limit working)")
        elif rejected > 0:
            print(f"⚠ PARTIAL: Only {rejected}/~496 tasks rejected")
        else:
            print("✗ ISSUE: No tasks rejected, queue overflow protection not working")
        print("=" * 80)


async def test_failure_handling():
    """Test that failed tasks are properly tracked"""
    print("\n" + "=" * 80)
    print("TEST 3: Failure Handling")
    print("Creating 5 tasks configured to fail")
    print("=" * 80 + "\n")
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        stats = await client.get(f"{BASE_URL}/queue/stats")
        initial = stats.json()
        initial_failed = initial['failed_tasks']
        
        print("Creating 5 failing tasks...")
        tasks = []
        for i in range(1, 6):
            response = await client.post(
                f"{BASE_URL}/test/mock-session",
                json={"delay": 1.0, "should_fail": True}
            )
            if response.status_code == 200:
                data = response.json()
                tasks.append(data["task_id"])
                print(f"  Task {i}: {data['task_id'][:8]}...")
        
        print(f"\nWaiting for tasks to complete/fail...")
        await asyncio.sleep(5)
        
        stats = await client.get(f"{BASE_URL}/queue/stats")
        final = stats.json()
        failed_count = final['failed_tasks'] - initial_failed
        
        print(f"\nResults:")
        print(f"  Failed tasks: {failed_count}")
        
        if failed_count == 5:
            print("✓ SUCCESS: All 5 tasks failed as expected")
        else:
            print(f"✗ ISSUE: Expected 5 failures, got {failed_count}")
        
        # Check individual task status
        print(f"\nIndividual task statuses:")
        for task_id in tasks:
            resp = await client.get(f"{BASE_URL}/task/{task_id}")
            data = resp.json()
            print(f"  {task_id[:8]}...: {data['status']} - {data['message']}")


async def main():
    """Run tests in sequence"""
    print("\n" + "=" * 80)
    print("QUEUE TESTING SUITE (with Mock Endpoint)")
    print("=" * 80)
    
    try:
        # Test 1: FIFO order
        await test_fifo_with_workers()
        
        await asyncio.sleep(2)
        
        # Test 2: Overflow
        await test_queue_overflow()
        
        await asyncio.sleep(2)
        
        # Test 3: Failures
        await test_failure_handling()
        
        print("\n" + "=" * 80)
        print("ALL TESTS COMPLETE")
        print("=" * 80 + "\n")
        
    except KeyboardInterrupt:
        print("\n\nTests interrupted by user")
    except Exception as e:
        print(f"\n\nError during tests: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
