from machine import Pin, SoftSPI
import time
from mfrc522 import MFRC522

# Pines RC522 (ESP32)
sck = Pin(18)
mosi = Pin(23)
miso = Pin(19)
cs = Pin(22, Pin.OUT)
rst= Pin(21)

# Inicializar SPI y MFRC522
spi = SoftSPI(baudrate=1000000, polarity=0, phase=0, sck=sck, mosi=mosi, miso=miso)
reader = MFRC522(spi, cs)

print("📡 MFRC522 inicializado correctamente.")

def read_card():
    """Espera una tarjeta y devuelve su UID como texto."""
    (status, tag_type) = reader.request(reader.REQIDL)
    if status == reader.OK:
        (status, raw_uid) = reader.anticoll()
        if status == reader.OK:
            uid_str = "".join(["{:02X}".format(b) for b in raw_uid])
            print(f"✅ Tarjeta detectada UID: {uid_str}")
            return uid_str
    return None

