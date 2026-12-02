from pymodbus.client import ModbusTcpClient
import struct

MIR_IP = "192.168.XX.XX"
PORT = 502

def int_a_registros_modbus(valor):
    # Convierte un entero de 32 bits en dos registros de 16 bits (Big Endian)
    packed = struct.pack('>I', valor)
    word1, word2 = struct.unpack('>HH', packed)
    return [word1, word2]

def enviar_orden_a_cosecha():
    client = ModbusTcpClient(MIR_IP, port=PORT)
    if client.connect():
        print(f"[Estación de Empaquetado] Conectado al MiR250 en {MIR_IP}")
        
        # Dirección 1000 corresponde al PLC Register 1 (Valor 2 = Ir a cosecha)
        direccion = 1000
        valor_orden = 2
        
        payload = int_a_registros_modbus(valor_orden)
        resultado = client.write_registers(address=direccion, values=payload)
        
        if resultado.isError():
            print(f"[Estación de Empaquetado] Error al escribir en Modbus: {resultado}")
        else:
            print(f"[Estación de Empaquetado] Empaquetado finalizado. Orden enviada: MiR de regreso a Cosecha (Reg 1002 = 2)")
            
        client.close()
    else:
        print("[Estación de Empaquetado] No se pudo conectar al servidor Modbus del MiR.")

if __name__ == "__main__":
    input("Presiona Enter para simular que la Estación 2 terminó de emacar y mandar el MiR de regreso a Cosecha...")
    enviar_orden_a_cosecha()