# hcsr04_level.py
# Measures distance with HC-SR04 and computes fill level given container height.
# NOTE: Use a voltage divider on the ECHO line to 3.3V GPIO (e.g., 1k/2k)【6-3】.
# Ref: distance code pattern【6-1】; 5V echo caution and divider【6-3】

import RPi.GPIO as GPIO
import time

TRIG = 23  # BCM
ECHO = 24  # BCM

# Container geometry (example): total internal height in cm and sensor offset.
CONTAINER_HEIGHT_CM = 20.0  # change per vessel
SENSOR_TO_TOP_OFFSET_CM = 0.0  # if sensor sits flush at top

def setup():
    GPIO.setwarnings(False)
    GPIO.setmode(GPIO.BCM)
    GPIO.setup(TRIG, GPIO.OUT)
    GPIO.setup(ECHO, GPIO.IN)
    GPIO.output(TRIG, GPIO.LOW)
    time.sleep(0.2)

def read_distance_cm(timeout_s=0.05):
    # Send 10 µs trigger
    GPIO.output(TRIG, True)
    time.sleep(0.00001)
    GPIO.output(TRIG, False)

    start = time.time()
    # Wait for ECHO to go high
    while GPIO.input(ECHO) == 0:
        if time.time() - start > timeout_s:
            return None
    pulse_start = time.time()
    # Wait for ECHO to go low
    while GPIO.input(ECHO) == 1:
        if time.time() - pulse_start > timeout_s:
            return None
    pulse_end = time.time()
    duration = pulse_end - pulse_start
    # Speed of sound ~34300 cm/s → one-way distance = duration * 17150
    distance = duration * 17150.0
    return round(distance, 2)

def level_percent_from_distance(distance_cm):
    # distance is from sensor to liquid surface; liquid height is (H - d + offset)
    effective_height = CONTAINER_HEIGHT_CM - (distance_cm - SENSOR_TO_TOP_OFFSET_CM)
    level_cm = max(0.0, min(CONTAINER_HEIGHT_CM, effective_height))
    return round(100.0 * level_cm / CONTAINER_HEIGHT_CM, 1)

def main():
    try:
        setup()
        while True:
            d = read_distance_cm()
            if d is None:
                print("No echo (timeout)")
            else:
                lvl = level_percent_from_distance(d)
                print(f"Distance: {d:.2f} cm  →  Fill Level: {lvl:.1f}%")
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        GPIO.cleanup()

if __name__ == "__main__":
    main()
    