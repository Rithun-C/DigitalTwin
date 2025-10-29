import requests
import os
from dotenv import load_dotenv

load_dotenv()
ANOMALY_URL = os.getenv("ANOMALY_URL", "http://localhost:8000/anomaly/")

data = {
    "temperature" : 25.0,
    "median_temperature" : 25.0,
    "minimum_temperature" : 30.0,
    "humidity" : 80.0,
    "median_humidity" : 71.0,
    "minimum_humidity" : 90.0,
    "cause" : "humidity_spike",
    "lab_id" : 1
}

try:
    response = requests.post(ANOMALY_URL, json=data, timeout=10)
    response.raise_for_status()
    print(f"Success: {response.json()}")
except requests.exceptions.RequestException as e:
    print(f"Error: {e}")


