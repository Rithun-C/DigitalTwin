from sensors.dht11 import reading
from collections import deque
from statistics import median
from datetime import datetime
from sklearn.ensemble import IsolationForest
import numpy as np
import requests
from dotenv import load_dotenv
import os
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv()

def validate_config():
    """Validate configuration values and log warnings for defaults used."""
    config_warnings = []

    if not os.getenv("WINDOW_SIZE"):
        config_warnings.append("WINDOW_SIZE not set, using default: 50")
    if not os.getenv("MIN_DELTA_TEMP"):
        config_warnings.append("MIN_DELTA_TEMP not set, using default: 2.0")
    if not os.getenv("MIN_DELTA_HUM"):
        config_warnings.append("MIN_DELTA_HUM not set, using default: 5.0")
    if not os.getenv("ROBUST_Z_THRESHOLD"):
        config_warnings.append("ROBUST_Z_THRESHOLD not set, using default: 2.0")
    if not os.getenv("CONSECUTIVE_ANOMALIES"):
        config_warnings.append("CONSECUTIVE_ANOMALIES not set, using default: 3")
    if not os.getenv("ANOMALY_URL"):
        config_warnings.append("ANOMALY_URL not set, using default: http://localhost:8000/anomaly/")

    for warning in config_warnings:
        logger.warning(warning)

# Environment variables with proper type conversion and defaults
try:
    WINDOW_SIZE = int(os.getenv("WINDOW_SIZE", "50"))
    MIN_DELTA_TEMP = float(os.getenv("MIN_DELTA_TEMP", "2.0"))
    MIN_DELTA_HUM = float(os.getenv("MIN_DELTA_HUM", "5.0"))
    ROBUST_Z_THRESHOLD = float(os.getenv("ROBUST_Z_THRESHOLD", "2.0"))
    CONSECUTIVE_ANOMALIES = int(os.getenv("CONSECUTIVE_ANOMALIES", "3"))
    ANOMALY_URL = os.getenv("ANOMALY_URL", "http://localhost:8000/anomaly/")

    # Validate ranges
    if WINDOW_SIZE <= 0:
        raise ValueError("WINDOW_SIZE must be positive")
    if MIN_DELTA_TEMP < 0:
        raise ValueError("MIN_DELTA_TEMP must be non-negative")
    if MIN_DELTA_HUM < 0:
        raise ValueError("MIN_DELTA_HUM must be non-negative")
    if ROBUST_Z_THRESHOLD <= 0:
        raise ValueError("ROBUST_Z_THRESHOLD must be positive")
    if CONSECUTIVE_ANOMALIES <= 0:
        raise ValueError("CONSECUTIVE_ANOMALIES must be positive")

    validate_config()
    logger.info("Configuration loaded successfully")

except ValueError as e:
    logger.error(f"Configuration error: {e}")
    raise
except Exception as e:
    logger.error(f"Unexpected error loading configuration: {e}")
    raise

# ---- UTILITIES ----
def mad(values):
    m = median(values)
    return median([abs(x - m) for x in values]) or 1e-6

def robust_z(x, values):
    # Robust z-score using median and MAD
    m = median(values)
    m_ad = mad(values)
    return 0.6745 * (x - m) / m_ad

def log(payload):
    lab_id = 1
    payload['lab_id'] = lab_id
    try:
        response = requests.post(ANOMALY_URL, json=payload, timeout=10)
        response.raise_for_status()
        logger.info(f"Successfully logged anomaly: {payload['cause']}")
    except requests.exceptions.ConnectionError as e:
        logger.error(f"Failed to connect to anomaly API: {e}")
    except requests.exceptions.Timeout as e:
        logger.error(f"Timeout while posting to anomaly API: {e}")
    except requests.exceptions.HTTPError as e:
        logger.error(f"HTTP error while posting to anomaly API: {e}")
    except requests.exceptions.RequestException as e:
        logger.error(f"Unexpected error while posting to anomaly API: {e}")

# ---- STATE ----
temps = deque(maxlen=WINDOW_SIZE)
hums = deque(maxlen=WINDOW_SIZE)
recent_flags = deque(maxlen=CONSECUTIVE_ANOMALIES)

# Optional AI model state
USE_AI = False
ai_model = None
ai_trained = False

def maybe_train_ai():
    global ai_model, ai_trained
    if not USE_AI:
        return
    if len(temps) < 150:
        return
    X = np.column_stack([list(temps), list(hums)])
    ai_model = IsolationForest(n_estimators=100, contamination="auto", random_state=42)
    ai_model.fit(X)
    ai_trained = True

def ai_is_anomaly(temp, hum):
    if not (USE_AI and ai_trained):
        return False, 0.0
    score = ai_model.decision_function(np.array([[temp, hum]]))  # higher is more normal
    pred = ai_model.predict(np.array([[temp, hum]]))             # -1 = anomaly, 1 = normal
    return (pred[0] == -1), float(score[0])

# ---- MAIN PROCESSING ----
def process_reading(temperature_c, humidity_pct, ts=None):
    """
    Call this for each new reading.
    """
    ts = ts or datetime.utcnow().isoformat()

    # Build baseline
    if len(temps) >= 5:  # ensure some baseline
        zt = robust_z(temperature_c, temps)
        zh = robust_z(humidity_pct, hums)
        dt = 0.0 if not temps else abs(temperature_c - temps[-1])
        dh = 0.0 if not hums else abs(humidity_pct - hums[-1])

        # Rule-based anomaly
        rule_temp = (abs(zt) >= ROBUST_Z_THRESHOLD and dt >= MIN_DELTA_TEMP)
        rule_hum = (abs(zh) >= ROBUST_Z_THRESHOLD and dh >= MIN_DELTA_HUM)
        rule_flag = rule_temp or rule_hum


        # Optional AI anomaly
        ai_flag, ai_score = ai_is_anomaly(temperature_c, humidity_pct)

        # Combine: require consecutive rule flags to alert, or AI flag
        recent_flags.append(rule_flag)
        consecutive = sum(1 for f in recent_flags if f)

        log_anomaly = (consecutive >= CONSECUTIVE_ANOMALIES) or ai_flag

        if rule_flag or ai_flag:
            cause = []
            if rule_temp: cause.append("temp_spike")
            if rule_hum: cause.append("hum_spike")
            if ai_flag: cause.append("ai_outlier")
            cause_str = ",".join(cause) if cause else "unknown"

            method = "robust_z" + ("+isolation_forest" if ai_flag else "")
            print(ts, temperature_c, humidity_pct, zt, zh, dt, dh, cause_str, method)

            if log_anomaly:
                log(
                    {
                        "temperature" : temperature_c,
                        "median_temperature" : zt,
                        "minimum_temperature" : dt,
                        "humidity" : humidity_pct,
                        "median_humidity" : zh,
                        "minimum_humidity" : dh,
                        "cause" : cause_str,
                    }
                )


    # Update windows
    temps.append(temperature_c)
    hums.append(humidity_pct)

    # Train AI periodically
    if USE_AI and (len(temps) % 200 == 0):
        maybe_train_ai()

if __name__ == "__main__":
    USE_AI = True  # set True to enable Isolation Forest
    for temp_c, humidity in reading():
        process_reading(temp_c ,humidity)
