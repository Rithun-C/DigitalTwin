# rfid_mfrc522_reader.py
# Reads tag ID and text via MFRC522 RC522 over SPI.
# Requires: pip install mfrc522-python (or mfrc522) and SPI enabled.
# Ref: SimpleMFRC522 usage【2-6】; library overview【2-0】【2-1】; setup guide【2-7】

import RPi.GPIO as GPIO
from mfrc522 import SimpleMFRC522
import time

def main():
    reader = SimpleMFRC522()
    try:
        while True:
            print("Hold a tag near the reader...")
            tag_id, text = reader.read()
            print(f"Tag ID: {tag_id}")
            if text:
                print(f"Tag Text: {text.strip()}")
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        GPIO.cleanup()

if __name__ == "__main__":
    main()
