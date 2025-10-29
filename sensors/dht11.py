import time
import board
import adafruit_dht
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DHT_PIN = board.D4


dht_device = adafruit_dht.DHT11(DHT_PIN)

def reading():
    retry_count = 0
    max_retries = 5

    try:
        while True:
            try:
                temp_c = dht_device.temperature
                humidity = dht_device.humidity

                if temp_c is not None and humidity is not None:
                    # Validate reasonable ranges
                    if -40 <= temp_c <= 80 and 0 <= humidity <= 100:
                        logger.info(f"Temperature: {temp_c:.1f} °C  Humidity: {humidity:.1f} %")
                        retry_count = 0  # Reset retry count on successful read
                        yield temp_c, humidity
                    else:
                        logger.warning(f"Sensor readings out of range - Temp: {temp_c}°C, Humidity: {humidity}%")
                        continue
                else:
                    retry_count += 1
                    logger.warning(f"Reading failed (attempt {retry_count}/{max_retries}), retrying...")

                    if retry_count >= max_retries:
                        logger.error("Max retries reached, sensor may be disconnected")
                        retry_count = 0  # Reset for next cycle

            except RuntimeError as e:
                logger.error(f"RuntimeError: {e}")
                retry_count += 1
            except Exception as e:
                logger.error(f"Unexpected error reading sensor: {e}")
                retry_count += 1
            finally:
                time.sleep(2.0)

    except KeyboardInterrupt:
        logger.info("Sensor reading interrupted by user")
    except Exception as e:
        logger.error(f"Critical error in sensor reading: {e}")
