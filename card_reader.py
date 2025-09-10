from machine import Pin, SPI
import time
from mfrc522 import MFRC522

# Pines RC522 (ESP32)
sck = 18
mosi = 23
miso = 19
cs = 22

# Inicializar SPI por hardware
spi = SPI(2, baudrate=2500000, polarity=0, phase=0, sck=Pin(sck), mosi=Pin(mosi), miso=Pin(miso))
reader = MFRC522(spi=spi, cs=Pin(cs, Pin.OUT))

print("📡 MFRC522 inicializado correctamente.")

def read_card():
    """Espera una tarjeta y devuelve su UID como texto."""
    (status, tag_type) = reader.request(reader.REQIDL)
    if status == reader.OK:
        (status, raw_uid) = reader.anticoll()
        if status == reader.OK:
            uid_str = ":".join(["{:02X}".format(b) for b in raw_uid])
            print(f"✅ Tarjeta detectada UID: {uid_str}")
            return uid_str
    return None

