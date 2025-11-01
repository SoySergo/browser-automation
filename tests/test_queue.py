"""
Test script to verify FIFO queue implementation.
Creates multiple concurrent session requests to test queue behavior.
"""

import asyncio
import httpx
import json
from datetime import datetime


BASE_URL = "http://localhost:8030/api/v1"


async def create_session(client: httpx.AsyncClient, request_num: int):
    """Create a session and track its lifecycle"""
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Request {request_num}: Sending...")
    
    with open("test_request_minimal.json", "r") as f:
        request_data = json.load(f)
    
    # Create session
    response = await client.post(f"{BASE_URL}/session/create", json=request_data)
    data = response.json()
    
    task_id = data["task_id"]
    status = data["status"]
    position = data.get("queue_position", "N/A")
    
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Request {request_num}: Created task {task_id[:8]}... | Status: {status} | Queue position: {position}")
    
    # Poll for completion
    while True:
        await asyncio.sleep(2)
        response = await client.get(f"{BASE_URL}/task/{task_id}")
        data = response.json()
        
        status = data["status"]
        position = data.get("queue_position", "N/A")
        
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Request {request_num}: Task {task_id[:8]}... | Status: {status} | Position: {position}")
        
        if status in ["completed", "failed"]:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Request {request_num}: ✓ FINISHED with status: {status}")
            break


async def get_queue_stats(client: httpx.AsyncClient):
    """Get queue statistics"""
    response = await client.get(f"{BASE_URL}/queue/stats")
    return response.json()


async def monitor_queue(client: httpx.AsyncClient):
    """Monitor queue statistics"""
    print("\n" + "=" * 80)
    print("QUEUE MONITOR (updates every 3 seconds)")
    print("=" * 80)
    
    while True:
        stats = await get_queue_stats(client)
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Queue: {stats['queue_size']}/{stats['max_queue_size']} | "
              f"Active: {stats['active_tasks']} | "
              f"Completed: {stats['completed_tasks']} | "
              f"Failed: {stats['failed_tasks']}")
        await asyncio.sleep(3)


async def test_queue_fifo():
    """Test FIFO queue with multiple concurrent requests"""
    print("\n" + "=" * 80)
    print("TESTING FIFO QUEUE - Creating 10 concurrent session requests")
    print("=" * 80 + "\n")
    
    async with httpx.AsyncClient(timeout=300.0) as client:
        # Check initial state
        stats = await get_queue_stats(client)
        print(f"Initial queue state: {stats}\n")
        
        # Start queue monitor
        monitor_task = asyncio.create_task(monitor_queue(client))
        
        # Create multiple requests
        tasks = [
            create_session(client, i)
            for i in range(1, 11)  # Create 10 requests
        ]
        
        # Wait for all to complete
        await asyncio.gather(*tasks)
        
        # Cancel monitor
        monitor_task.cancel()
        
        # Final stats
        stats = await get_queue_stats(client)
        print("\n" + "=" * 80)
        print(f"FINAL STATISTICS:")
        print(f"  Completed: {stats['completed_tasks']}")
        print(f"  Failed: {stats['failed_tasks']}")
        print(f"  Queue size: {stats['queue_size']}")
        print(f"  Active: {stats['active_tasks']}")
        print("=" * 80)


async def test_queue_overflow():
    """Test queue overflow behavior"""
    print("\n" + "=" * 80)
    print("TESTING QUEUE OVERFLOW - Attempting to exceed queue limit")
    print("=" * 80 + "\n")
    
    async with httpx.AsyncClient(timeout=300.0) as client:
        with open("test_request_minimal.json", "r") as f:
            request_data = json.load(f)
        
        # Try to create 105 requests (max is 100)
        created = 0
        rejected = 0
        
        for i in range(1, 106):
            response = await client.post(f"{BASE_URL}/session/create", json=request_data)
            
            if response.status_code == 200:
                created += 1
                print(f"✓ Request {i}: Accepted (queue position: {response.json()['queue_position']})")
            elif response.status_code == 429:
                rejected += 1
                print(f"✗ Request {i}: Rejected (queue full)")
        
        print(f"\nResults: {created} created, {rejected} rejected")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "overflow":
        asyncio.run(test_queue_overflow())
    else:
        asyncio.run(test_queue_fifo())
