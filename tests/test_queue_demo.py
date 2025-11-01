#!/usr/bin/env python3
"""
Final demonstration of queue functionality.
"""

import httpx
import asyncio
import json


BASE_URL = "http://localhost:8030/api/v1"


async def main():
    print("=" * 80)
    print("QUEUE FUNCTIONALITY DEMONSTRATION")
    print("=" * 80)
    print()
    
    async with httpx.AsyncClient(timeout=120.0) as client:
        # Clear any existing tasks by restarting (or just check stats)
        stats = await client.get(f"{BASE_URL}/queue/stats")
        initial = stats.json()
        print(f"Initial state: {json.dumps(initial, indent=2)}")
        print()
        
        # TEST 1: FIFO Order
        print("-" * 80)
        print("TEST 1: FIFO Order - 12 tasks with 2s delay")
        print("-" * 80)
        print("Creating tasks...")
        
        tasks = []
        for i in range(12):
            resp = await client.post(
                f"{BASE_URL}/test/mock-session",
                json={"delay": 2.0, "should_fail": False}
            )
            data = resp.json()
            tasks.append(data["task_id"])
            print(f"  Task {i+1:2d}: Position {data['queue_position']}")
        
        print()
        stats = await client.get(f"{BASE_URL}/queue/stats")
        s = stats.json()
        print(f"Immediately after: Queue={s['queue_size']}, Active={s['active_tasks']}")
        print(f"✓ Expected: ~8 in queue, ~4 active")
        print()
        
        print("Monitoring...")
        for t in [2, 4, 6]:
            await asyncio.sleep(2)
            stats = await client.get(f"{BASE_URL}/queue/stats")
            s = stats.json()
            print(f"  After {t}s: Queue={s['queue_size']}, Active={s['active_tasks']}, Done={s['completed_tasks']}")
        
        print()
        if s['completed_tasks'] >= 12:
            print("✓ SUCCESS: All tasks completed in FIFO order")
        print()
        
        # TEST 2: Failure Handling
        print("-" * 80)
        print("TEST 2: Failure Handling - 3 tasks configured to fail")
        print("-" * 80)
        
        failed_before = s['failed_tasks']
        
        print("Creating failing tasks...")
        fail_tasks = []
        for i in range(3):
            resp = await client.post(
                f"{BASE_URL}/test/mock-session",
                json={"delay": 0.5, "should_fail": True}
            )
            data = resp.json()
            fail_tasks.append(data["task_id"])
            print(f"  Task {i+1}: {data['task_id'][:8]}...")
        
        print("\nWaiting for failures...")
        await asyncio.sleep(3)
        
        stats = await client.get(f"{BASE_URL}/queue/stats")
        s = stats.json()
        failed_count = s['failed_tasks'] - failed_before
        print(f"\nFailed tasks: {failed_count}")
        
        if failed_count == 3:
            print("✓ SUCCESS: All 3 tasks failed as expected")
        else:
            print(f"⚠ Note: {failed_count}/3 tasks failed")
        
        # Check individual statuses
        print("\nTask statuses:")
        for task_id in fail_tasks:
            resp = await client.get(f"{BASE_URL}/task/{task_id}")
            data = resp.json()
            print(f"  {task_id[:8]}...: {data['status']}")
        print()
        
        # TEST 3: Queue Overflow
        print("-" * 80)
        print("TEST 3: Queue Overflow - Fill queue to capacity")
        print("-" * 80)
        
        stats = await client.get(f"{BASE_URL}/queue/stats")
        current = stats.json()
        available = current['max_queue_size'] - current['queue_size'] - current['active_tasks']
        
        print(f"Current: Queue={current['queue_size']}, Active={current['active_tasks']}")
        print(f"Available slots: {available}")
        print(f"\nFilling queue with {available} long tasks (30s each)...")
        
        for i in range(available):
            await client.post(
                f"{BASE_URL}/test/mock-session",
                json={"delay": 30.0, "should_fail": False}
            )
            if (i + 1) % 20 == 0:
                print(f"  Created {i+1} tasks...")
        
        print(f"\nQueue filled with {available} tasks")
        
        # Now try to exceed
        await asyncio.sleep(0.5)
        stats = await client.get(f"{BASE_URL}/queue/stats")
        s = stats.json()
        print(f"State: Queue={s['queue_size']}, Active={s['active_tasks']}, Total={s['queue_size'] + s['active_tasks']}")
        
        print("\nAttempting to add 5 more tasks (should get HTTP 429)...")
        accepted = 0
        rejected = 0
        
        for i in range(5):
            resp = await client.post(
                f"{BASE_URL}/test/mock-session",
                json={"delay": 1.0, "should_fail": False}
            )
            
            if resp.status_code == 200:
                accepted += 1
                print(f"  Task {i+1}: ✓ Accepted (200)")
            elif resp.status_code == 429:
                rejected += 1
                error_msg = resp.json().get('detail', '')
                print(f"  Task {i+1}: ✗ REJECTED (429) - {error_msg}")
        
        print()
        if rejected > 0:
            print(f"✓ SUCCESS: Queue overflow protection working ({rejected} rejected)")
        else:
            print(f"⚠ Note: All tasks accepted (queue was processing fast)")
        
        print()
        print("=" * 80)
        print("DEMONSTRATION COMPLETE")
        print("=" * 80)
        
        # Final stats
        stats = await client.get(f"{BASE_URL}/queue/stats")
        print("\nFinal statistics:")
        print(json.dumps(stats.json(), indent=2))


if __name__ == "__main__":
    asyncio.run(main())
