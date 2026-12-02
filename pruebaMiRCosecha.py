from pymodbus.client import ModbusTcpClient
import struct

MIR_IP = "192.168.XX.XX"
PORT = 502

def int_a_registros_modbus(valor):
    # Convierte un entero de 32 bits en dos registros de 16 bits (Big Endian)
    packed = struct.pack('>I', valor)
    word1, word2 = struct.unpack('>HH', packed)
    return [word1, word2]

def enviar_orden_a_empaquetado():
    client = ModbusTcpClient(MIR_IP, port=PORT)
    if client.connect():
        print(f"[Estación de Cosecha] Conectado al MiR250 en {MIR_IP}")
        
        # Dirección 1000 corresponde al PLC Register 1 (Valor 1 = Ir a empaquetado)
        direccion = 1000
        valor_orden = 1
        
        payload = int_a_registros_modbus(valor_orden)
        resultado = client.write_registers(address=direccion, values=payload)
        
        if resultado.isError():
            print(f"[Estación de Cosecha] Error al escribir en Modbus: {resultado}")
        else:
            print(f"[Estación de Cosecha] Cosecha finalizada. Orden enviada: MiR en camino a Empaquetado (Reg 1000 = 1)")
            
        client.close()
    else:
        print("[Estación de Cosecha] No se pudo conectar al servidor Modbus del MiR.")

if __name__ == "__main__":
    input("Presiona Enter para simular que la Estación 1 terminó de cargar y enviar el MiR a Empaquetado...")
    enviar_orden_a_empaquetado()