"""
Test queue behavior with mock scenario (no actual browser execution).
Tests:
1. Queue overflow (HTTP 429)
2. FIFO order with 4 workers
3. Tasks wait when workers are busy
"""

import asyncio
import httpx
import json
from datetime import datetime


BASE_URL = "http://localhost:8030/api/v1"


async def test_fifo_order():
    """Test that tasks are processed in FIFO order when workers are busy"""
    print("\n" + "=" * 80)
    print("TEST 1: FIFO Order - Creating 10 tasks (4 workers available)")
    print("=" * 80 + "\n")
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        # Check initial state
        stats = await client.get(f"{BASE_URL}/queue/stats")
        print(f"Initial state: {stats.json()}\n")
        
        # Request data with mock scenario
        request_data = {
            "proxy": {
                "ip": "127.0.0.1",
                "port": 8080,
                "username": "test",
                "password": "test"
            },
            "headers": {
                "User-Agent": "Test"
            },
            "service_name": "mock"  # This will trigger "Unsupported service" but we'll catch it
        }
        
        # Create 10 tasks quickly
        tasks = []
        created_at = {}
        
        print("Creating 10 tasks...")
        for i in range(1, 11):
            try:
                response = await client.post(f"{BASE_URL}/session/create", json=request_data)
                if response.status_code == 200:
                    data = response.json()
                    task_id = data["task_id"]
                    position = data.get("queue_position", 0)
                    created_at[task_id] = datetime.now()
                    tasks.append(task_id)
                    print(f"  Task {i}: {task_id[:8]}... | Position: {position}")
                else:
                    print(f"  Task {i}: Failed - {response.status_code}")
            except Exception as e:
                print(f"  Task {i}: Error - {e}")
        
        print(f"\nCreated {len(tasks)} tasks\n")
        
        # Wait a bit and check queue stats
        await asyncio.sleep(1)
        stats = await client.get(f"{BASE_URL}/queue/stats")
        stats_data = stats.json()
        print(f"After 1s: Queue={stats_data['queue_size']}, Active={stats_data['active_tasks']}\n")
        
        # Monitor for a few seconds
        print("Monitoring queue (5 seconds)...")
        for _ in range(5):
            await asyncio.sleep(1)
            stats = await client.get(f"{BASE_URL}/queue/stats")
            stats_data = stats.json()
            print(f"  Queue: {stats_data['queue_size']}, "
                  f"Active: {stats_data['active_tasks']}, "
                  f"Completed: {stats_data['completed_tasks']}, "
                  f"Failed: {stats_data['failed_tasks']}")
        
        # Final stats
        print("\nFinal statistics:")
        stats = await client.get(f"{BASE_URL}/queue/stats")
        print(json.dumps(stats.json(), indent=2))


async def test_queue_overflow():
    """Test that queue rejects tasks when full"""
    print("\n" + "=" * 80)
    print("TEST 2: Queue Overflow - Attempting to exceed max size (100)")
    print("=" * 80 + "\n")
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        # Check current state
        stats = await client.get(f"{BASE_URL}/queue/stats")
        current = stats.json()
        print(f"Current state: Queue={current['queue_size']}/{current['max_queue_size']}\n")
        
        # Calculate how many we can add
        available = current['max_queue_size'] - current['queue_size'] - current['active_tasks']
        to_create = available + 10  # Try to exceed by 10
        
        print(f"Available slots: {available}")
        print(f"Will try to create: {to_create} tasks\n")
        
        request_data = {
            "proxy": {"ip": "127.0.0.1", "port": 8080, "username": "test", "password": "test"},
            "headers": {"User-Agent": "Test"},
            "service_name": "mock"
        }
        
        accepted = 0
        rejected = 0
        
        print("Creating tasks...")
        for i in range(1, to_create + 1):
            response = await client.post(f"{BASE_URL}/session/create", json=request_data)
            
            if response.status_code == 200:
                accepted += 1
                if accepted <= 10 or accepted % 10 == 0:
                    print(f"  ✓ Task {i}: Accepted (queue position: {response.json()['queue_position']})")
            elif response.status_code == 429:
                rejected += 1
                if rejected <= 10:
                    print(f"  ✗ Task {i}: REJECTED - Queue full")
                    if rejected == 1:
                        print(f"     Response: {response.json()}")
            else:
                print(f"  ? Task {i}: Unexpected status {response.status_code}")
            
            # Stop if we got 10 rejections
            if rejected >= 10:
                print(f"  ... stopping after {rejected} rejections")
                break
        
        print(f"\n" + "=" * 80)
        print(f"Results: {accepted} accepted, {rejected} rejected")
        print("=" * 80)
        
        # Final stats
        stats = await client.get(f"{BASE_URL}/queue/stats")
        print("\nFinal queue state:")
        print(json.dumps(stats.json(), indent=2))


async def test_with_mock_delay():
    """Test with mock scenario that has delay to simulate work"""
    print("\n" + "=" * 80)
    print("TEST 3: Workers Processing with Delay")
    print("Creating tasks with intentional delays to observe queue behavior")
    print("=" * 80 + "\n")
    
    async with httpx.AsyncClient(timeout=120.0) as client:
        request_data = {
            "proxy": {"ip": "127.0.0.1", "port": 8080, "username": "test", "password": "test"},
            "headers": {"User-Agent": "Test"},
            "service_name": "idealista"  # Will fail but takes time
        }
        
        print("Creating 8 tasks...")
        tasks = []
        for i in range(1, 9):
            response = await client.post(f"{BASE_URL}/session/create", json=request_data)
            if response.status_code == 200:
                data = response.json()
                tasks.append(data["task_id"])
                print(f"  Task {i}: {data['task_id'][:8]}... | Position: {data['queue_position']}")
        
        print(f"\nCreated {len(tasks)} tasks")
        print("\nMonitoring for 20 seconds...")
        
        # Monitor every 2 seconds
        for i in range(10):
            await asyncio.sleep(2)
            stats = await client.get(f"{BASE_URL}/queue/stats")
            s = stats.json()
            
            # Get status of first few tasks
            task_statuses = []
            for task_id in tasks[:3]:
                try:
                    task_resp = await client.get(f"{BASE_URL}/task/{task_id}")
                    task_data = task_resp.json()
                    task_statuses.append(f"{task_id[:8]}={task_data['status']}")
                except:
                    pass
            
            print(f"  [{i*2}s] Queue: {s['queue_size']}, "
                  f"Active: {s['active_tasks']}, "
                  f"Done: {s['completed_tasks']}, "
                  f"Failed: {s['failed_tasks']} | "
                  f"Tasks: {', '.join(task_statuses)}")
        
        print("\nFinal state:")
        stats = await client.get(f"{BASE_URL}/queue/stats")
        print(json.dumps(stats.json(), indent=2))


async def main():
    """Run all tests"""
    print("\n" + "=" * 80)
    print("QUEUE TESTING SUITE")
    print("=" * 80)
    
    try:
        # Test 1: FIFO with unsupported service (will fail fast)
        await test_fifo_order()
        
        await asyncio.sleep(2)
        
        # Test 2: Queue overflow
        await test_queue_overflow()
        
        # Uncomment to test with actual delays
        # await asyncio.sleep(5)
        # await test_with_mock_delay()
        
    except KeyboardInterrupt:
        print("\n\nTests interrupted by user")
    except Exception as e:
        print(f"\n\nError during tests: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
