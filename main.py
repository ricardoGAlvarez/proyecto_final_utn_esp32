import network
import urequests
import time
import json
import card_reader # Importamos el módulo que acabas de crear
from machine import Pin, PWM 




last_uid = None


# --- Credenciales de tu red WiFi ---
# SSID = 'FBWAY-c2e9ca_2.4'
# PASSWORD = '6ZqWDTgv'
SSID = 'TP-Link_4780'
PASSWORD = '46238283'
# --- URL de tu servidor Next.js ---
# API_URL = 'http://192.168.100.14:3000/api'
API_URL = 'http://192.168.0.105:3000/api'

def do_connect():
    """Conecta el ESP32 a la red WiFi."""
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        print('Conectando a la red...')
        wlan.connect(SSID, PASSWORD)
        timeout = 10
        while not wlan.isconnected() and timeout > 0:
            time.sleep(1)
            timeout -= 1
            print('.', end='')
        if wlan.isconnected():
            print('\nConexión exitosa!')
            print('IP del ESP32:', wlan.ifconfig()[0])
        else:
            print('\nNo se pudo conectar a la red.')
            wlan.active(False)
            return None
    else:
        print('Ya está conectado.')
        print('IP del ESP32:', wlan.ifconfig()[0])



# ------------------------
# Pines del puente H
# ------------------------
IN1 = Pin(25, Pin.OUT)
IN2 = Pin(26, Pin.OUT)
ENA = PWM(Pin(27), freq=1000)  # PWM para velocidad

# ------------------------
# Pines de finales de carrera
# Se configura cada pin con la resistencia PULL_DOWN interna.
# Cuando el sensor está presionado, el pin lee un valor de 1.
# ------------------------
fin_derecho = Pin(33, Pin.IN, Pin.PULL_DOWN)
fin_izquierdo = Pin(32, Pin.IN, Pin.PULL_DOWN)
fin_medio = Pin(14, Pin.IN, Pin.PULL_DOWN)

# ------------------------
# Pines de control de pulsos
# ------------------------
# Estos pines controlarán los pulsos para tu lógica PLC.
PIN_RELE = Pin(2, Pin.OUT)
PIN_PULSADOR = Pin(4, Pin.OUT)

# ------------------------
# Configuración del servomotor
# ------------------------
SERVO_PIN = 16
SERVO = PWM(Pin(SERVO_PIN), freq=50) # Servo PWM en 50Hz
POS_INICIAL = 20   # Valor PWM para 0 grados (ajustar si es necesario)
POS_FINAL = 120    # Valor PWM para 180 grados (ajustar si es necesario)

# ------------------------
# Configuración motor DC
# ------------------------
VELOCIDAD = 450   # 0 - 1023
posicion_actual = "Desconocida"

# ------------------------
# Control del motor DC
# ------------------------
def parar_motor():
    IN1.value(0)
    IN2.value(0)
    ENA.duty(0)

def motor_derecha():
    IN1.value(1)
    IN2.value(0)
    ENA.duty(VELOCIDAD)

def motor_izquierda():
    IN1.value(0)
    IN2.value(1)
    ENA.duty(VELOCIDAD)


def controlar_uuid(uuid_a_comparar):
    """Busca un usuario por UUID en la API y devuelve sus datos."""
    headers = {'Content-Type': 'application/json'}
    api_url = f"{API_URL}/usuario/readcard/{uuid_a_comparar}"
    
    print(f"Buscando UUID en: {api_url}")
    
    try:
        response = urequests.get(api_url, headers=headers)
        
        if response.status_code == 200:
            user_data = response.json()
            print("UUID encontrado. Datos:", user_data)
            return user_data
        elif response.status_code == 404:
            print("UUID no encontrado.")
            return None
        else:
            print(f"Error en la petición: {response.status_code}")
            return None
    except Exception as e:
        print(f"Error al conectar con la API: {e}")
        return None
    finally:
        if 'response' in locals():
            response.close()

def actualizar_estado_paquete(package_id, status):
    """Actualiza el estado de un paquete en la base de datos."""
    headers = {'Content-Type': 'application/json'}
    api_url = f"{API_URL}/paquete/update/{package_id}"
    
    try:
        data = json.dumps({"status": status})
        response = urequests.put(api_url, headers=headers, data=data)
        
        if response.status_code == 200:
            print(f"Estado del paquete {package_id} actualizado a '{status}' correctamente.")
        else:
            print(f"Error al actualizar el estado del paquete: {response.status_code}")
    except Exception as e:
        print(f"Error al conectar con la API para actualizar el estado: {e}")
    finally:
        if 'response' in locals():
            response.close()


# ------------------------
# Control del servomotor y pulsos
# ------------------------
def mover_servo_lento(pos_inicio, pos_fin, velocidad_ms):
    if pos_inicio < pos_fin:
        rango = range(pos_inicio, pos_fin + 1)
    else:
        rango = range(pos_inicio, pos_fin - 1, -1)

    for pos in rango:
        SERVO.duty(pos)
        time.sleep_ms(velocidad_ms)

def ejecutar_accion_total():
    # ------------------------
    # Secuencia de inicio (Pulso y servo simultáneamente)
    # ------------------------
    print("Enviando pulso para activar la cinta (GPIO02)...")
    PIN_RELE.value(1)
    time.sleep(0.1)
    PIN_RELE.value(0)
    print("Pulso en GPIO02 completado.")
    
    # Mueve el servo de 0° a 180° y vuelve a 0°
    print("Moviendo servo a 180°...")
    mover_servo_lento(POS_INICIAL, POS_FINAL, 15)
    time.sleep(0.5)
    print("Regresando servo a 0°...")
    mover_servo_lento(POS_FINAL, POS_INICIAL, 15)
    time.sleep(0.5)

    # ------------------------
    # Secuencia de finalización (Espera y pulso)
    # ------------------------
    print("Esperando 6 segundos...")
    time.sleep(6)
    
    print("Enviando pulso de parada (GPIO04)...")
    PIN_PULSADOR.value(1)
    time.sleep(0.1)
    PIN_PULSADOR.value(0)
    print("Pulso en GPIO04 completado.")


# ------------------------
# Función de posición
# ------------------------
def obtener_posicion():
    estado_derecho = fin_derecho.value()
    estado_izquierdo = fin_izquierdo.value()
    estado_medio = fin_medio.value()

    activos = estado_derecho + estado_izquierdo + estado_medio

    if activos > 2:
        return "ERROR: múltiples posiciones activas"
    if estado_derecho:
        return "1"
    elif estado_izquierdo:
        return "2"
    elif estado_medio:
        return "3"
    else:
        return "0"

# ------------------------
# Movimiento a una posición
# ------------------------
def mover_a(destino):
    global posicion_actual

    pos = obtener_posicion()
    print("Posición actual:", pos)

    if "ERROR" in pos:
        print("No se puede mover por error en finales de carrera")
        return

    if destino == pos:
        print("Ya está en", destino)
    else:
        if destino == "2":
            motor_izquierda()
            while not fin_izquierdo.value():
                time.sleep(0.05)
            parar_motor()
            print("Llegada a 2.")
        elif destino == "1":
            motor_derecha()
            while not fin_derecho.value():
                time.sleep(0.05)
            parar_motor()
            print("Llegada a 1.")
        elif destino == "3":
            if pos == "2":
                motor_derecha()
                while not fin_medio.value():
                    time.sleep(0.05)
                parar_motor()
            elif pos == "1":
                motor_izquierda()
                while not fin_medio.value():
                    time.sleep(0.05)
                parar_motor()
            else:
                print("No puedo ir al medio desde posición desconocida")
    
    posicion_actual = obtener_posicion()
    print("Ahora en posición:", posicion_actual)
    
    ejecutar_accion_total()

# ------------------------
# Bucle principal de movimiento a casillero
# ------------------------
do_connect()
while True:
    print("\nEsperando una tarjeta NFC...")
    # Llama a la función del módulo `card_reader`
    uid_obtenido = card_reader.read_card() 

    # Esto es crucial para no procesar el mismo UID múltiples veces
    if uid_obtenido and uid_obtenido != last_uid:
        last_uid = uid_obtenido
        if network.WLAN(network.STA_IF).isconnected():
            usuario_encontrado = controlar_uuid(uid_obtenido)

            if usuario_encontrado:
                print(f"Verificando paquetes...")
                paquetes_del_usuario = usuario_encontrado.get('pedidosUsuarioUuid', []) 
                
                if paquetes_del_usuario:
                    print(f"Paquetes pendientes: {len(paquetes_del_usuario)}")
                    for paquete in paquetes_del_usuario:
                        estado_paquete = paquete.get('status')
                        
                        if estado_paquete:
                            print(f"Hay paquetes para entregar.")

                           # aqui va la logica de los finales de carrera, hay q ponerle el nombre uuid
                           # a los casilleros
                            if mover_a(paquete['casillero']):
                                print(f"Buscando paquete.")
                                mover_servo_lento()
                                actualizar_estado_paquete(paquete['id'], 'Entregado')
                        else:
                            print("No hay paquetes para entregar.")
                else:
                    print("No hay paquetes pendientes para este usuario.")
            else:
                print("El usuario con ese UID no existe.")
        else:
            print("No hay conexión a internet. Reconectando...")
            do_connect()
    else:
        # Si no hay tarjeta, resetea el 'last_uid' para que pueda detectar una nueva
        if not uid_obtenido:
            last_uid = None

    time.sleep(2) # Intervalo de espera para la detección de la tarjeta






# def menu():
#     # Inicializa los pines de salida en estado bajo
#     PIN_RELE.value(0)
#     PIN_PULSADOR.value(0)

#     # Inicializa el servo al inicio del programa
#     print("Inicializando servo a 0°...")
#     mover_servo_lento(SERVO.duty(), POS_INICIAL, 15)
    
#     while True:
#         try:
#             print("\n--- Consola de prueba ---")
#             print("1. Ir a Izquierda")
#             print("2. Ir a Medio")
#             print("3. Ir a Derecha")
#             print("4. Ver posición actual")
#             opcion = input("Selecciona una opción: ")

#             if opcion == "1":
#                 mover_a("Izquierda")
#             elif opcion == "2":
#                 mover_a("Medio")
#             elif opcion == "3":
#                 mover_a("Derecha")
#             elif opcion == "4":
#                 print("Posición actual:", obtener_posicion())
#             else:
#                 print("Opción inválida")
        
#         except (KeyboardInterrupt, Exception) as e:
#             print("\nPrograma terminado. Deteniendo motor...")
#             parar_motor()
#             break

# ------------------------
# Iniciar programa
# ------------------------
# --- Bucle Principal ---
do_connect()
menu()