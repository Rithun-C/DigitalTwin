"""
Test script to demonstrate the liquid level API functionality
Run this after starting the FastAPI server
"""
import requests
import json
import os

API_BASE_URL = os.getenv("API_BASE_URL")

def test_api():
    """Test the liquid level API endpoints"""
    session = requests.Session()

    print("=== Testing Liquid Level API ===\n")

    # Test 1: Create a lab (assuming lab endpoint exists)
    print("1. Testing lab creation...")
    try:
        lab_response = session.post(f"{API_BASE_URL}/lab/", json={"name": "Test Lab"})
        if lab_response.status_code == 201:
            lab_data = lab_response.json()
            lab_id = lab_data.get("lab_id")
            print(f"   ✓ Lab created: ID {lab_id}")
        else:
            lab_id = 1  # Fallback
            print(f"   ! Lab creation failed, using default ID: {lab_id}")
    except Exception as e:
        lab_id = 1
        print(f"   ! Lab creation error: {e}, using default ID: {lab_id}")

    # Test 2: Create containers/tubes
    print("\n2. Creating containers...")
    containers = [
        {"name": "Tube A", "container_type": "tube", "height_cm": 15.0},
        {"name": "Tank B", "container_type": "tank", "height_cm": 25.0},
        {"name": "Container C", "container_type": "container", "height_cm": 20.0}
    ]

    container_ids = []
    for container in containers:
        try:
            container_data = {
                "lab_id": lab_id,
                **container,
                "sensor_offset_cm": 0.0
            }
            response = session.post(f"{API_BASE_URL}/liquid/container", json=container_data)
            if response.status_code == 201:
                result = response.json()
                container_id = result.get("container_id")
                container_ids.append(container_id)
                print(f"   ✓ Created {container['name']}: ID {container_id}")
            else:
                print(f"   ! Failed to create {container['name']}: {response.text}")
        except Exception as e:
            print(f"   ! Error creating {container['name']}: {e}")

    # Test 3: Record liquid levels
    print("\n3. Recording liquid level measurements...")
    test_measurements = [
        {"container_id": container_ids[0] if container_ids else 1, "distance_cm": 2.5},  # ~83% full
        {"container_id": container_ids[1] if len(container_ids) > 1 else 1, "distance_cm": 20.0},  # ~20% full (LOW)
        {"container_id": container_ids[2] if len(container_ids) > 2 else 1, "distance_cm": 1.0},   # ~95% full
    ]

    for measurement in test_measurements:
        try:
            response = session.post(f"{API_BASE_URL}/liquid/level", json=measurement)
            if response.status_code == 201:
                result = response.json()
                level_percent = result.get("level_percent")
                is_low = result.get("is_low_level")
                status_text = "LOW LEVEL!" if is_low else "Normal"
                print(f"   ✓ Container {measurement['container_id']}: {level_percent}% - {status_text}")
            else:
                print(f"   ! Failed to record measurement: {response.text}")
        except Exception as e:
            print(f"   ! Error recording measurement: {e}")

    # Test 4: Get containers for lab
    print(f"\n4. Retrieving containers for lab {lab_id}...")
    try:
        response = session.get(f"{API_BASE_URL}/liquid/container/{lab_id}")
        if response.status_code == 200:
            containers = response.json()
            print(f"   ✓ Found {len(containers)} containers:")
            for container in containers:
                print(f"      - {container['name']} ({container['container_type']}) - {container['height_cm']}cm")
        else:
            print(f"   ! Failed to get containers: {response.text}")
    except Exception as e:
        print(f"   ! Error getting containers: {e}")

    # Test 5: Get low level notifications
    print("\n5. Checking for low level notifications...")
    try:
        response = session.get(f"{API_BASE_URL}/liquid/notifications/low-level")
        if response.status_code == 200:
            notifications = response.json()
            if notifications:
                print(f"   ⚠️ Found {len(notifications)} low level alerts:")
                for notif in notifications:
                    print(f"      - {notif['container_name']}: {notif['level_percent']}%")
                    print(f"        {notif['message']}")
            else:
                print("   ✓ No low level alerts")
        else:
            print(f"   ! Failed to get notifications: {response.text}")
    except Exception as e:
        print(f"   ! Error getting notifications: {e}")

    # Test 6: Get latest level for a container
    if container_ids:
        print(f"\n6. Getting latest level for container {container_ids[0]}...")
        try:
            response = session.get(f"{API_BASE_URL}/liquid/level/{container_ids[0]}/latest")
            if response.status_code == 200:
                latest = response.json()
                print(f"   ✓ Latest: {latest['level_percent']}% at {latest['timestamp']}")
            else:
                print(f"   ! Failed to get latest level: {response.text}")
        except Exception as e:
            print(f"   ! Error getting latest level: {e}")

    print("\n=== Test Complete ===")

if __name__ == "__main__":
    print("Make sure the FastAPI server is running (uvicorn server.main:app --reload)")
    print("Press Enter to start testing...")
    input()

    test_api()