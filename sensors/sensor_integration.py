"""
Sensor integration module to connect ultrasonic sensor readings to the API
"""
import requests
import time
from ultra_sonic import setup, read_distance_cm, level_percent_from_distance

# API Configuration
API_BASE_URL = "http://localhost:8000"  # Adjust as needed
CONTAINER_ID = 1  # Default container ID - should be set based on your setup

class SensorAPI:
    def __init__(self, api_base_url=API_BASE_URL, container_id=CONTAINER_ID):
        self.api_base_url = api_base_url
        self.container_id = container_id
        self.session = requests.Session()

    def record_liquid_level(self, distance_cm):
        """Send liquid level measurement to API"""
        try:
            url = f"{self.api_base_url}/liquid/level"
            data = {
                "container_id": self.container_id,
                "distance_cm": distance_cm
            }
            response = self.session.post(url, json=data)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error sending data to API: {e}")
            return None

    def get_low_level_alerts(self, lab_id=None):
        """Get low level notifications from API"""
        try:
            if lab_id:
                url = f"{self.api_base_url}/liquid/notifications/low-level/{lab_id}"
            else:
                url = f"{self.api_base_url}/liquid/notifications/low-level"

            response = self.session.get(url)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error getting notifications: {e}")
            return []

def monitor_liquid_level(sensor_api, check_interval=30):
    """
    Continuously monitor liquid level and send data to API

    Args:
        sensor_api: SensorAPI instance
        check_interval: Time between readings in seconds (default: 30)
    """
    setup()
    print(f"Starting liquid level monitoring (checking every {check_interval}s)...")

    try:
        while True:
            # Read distance from ultrasonic sensor
            distance = read_distance_cm()

            if distance is None:
                print("No echo (timeout) - skipping measurement")
            else:
                # Send to API
                result = sensor_api.record_liquid_level(distance)

                if result:
                    level_percent = result.get('level_percent', 0)
                    is_low = result.get('is_low_level', False)

                    print(f"Distance: {distance:.2f} cm → Level: {level_percent:.1f}%", end="")
                    if is_low:
                        print(" ⚠️ LOW LEVEL ALERT!")
                    else:
                        print(" ✓")
                else:
                    # Fallback calculation if API fails
                    level_percent = level_percent_from_distance(distance)
                    print(f"Distance: {distance:.2f} cm → Level: {level_percent:.1f}% (API offline)")

            time.sleep(check_interval)

    except KeyboardInterrupt:
        print("\nMonitoring stopped by user")
    except Exception as e:
        print(f"Error in monitoring: {e}")
    finally:
        import RPi.GPIO as GPIO
        GPIO.cleanup()

def create_sample_container(sensor_api, lab_id=1, container_name="Default Tank"):
    """Helper function to create a sample container via API"""
    try:
        url = f"{sensor_api.api_base_url}/liquid/container"
        data = {
            "lab_id": lab_id,
            "name": container_name,
            "container_type": "tank",
            "height_cm": 20.0,  # Match the default from ultra_sonic.py
            "sensor_offset_cm": 0.0
        }
        response = sensor_api.session.post(url, json=data)
        response.raise_for_status()
        result = response.json()
        print(f"Created container: {result}")
        return result.get('container_id')
    except requests.exceptions.RequestException as e:
        print(f"Error creating container: {e}")
        return None

if __name__ == "__main__":
    # Example usage
    api = SensorAPI()

    # Optional: Create a sample container first
    # container_id = create_sample_container(api)
    # if container_id:
    #     api.container_id = container_id

    # Start monitoring
    monitor_liquid_level(api, check_interval=5)  # Check every 5 seconds for testing