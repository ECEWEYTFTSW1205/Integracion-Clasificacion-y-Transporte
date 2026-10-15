import os
import cv2
import numpy as np
import pyrealsense2 as rs

# 1. Crear carpeta para guardar las fotos
os.makedirs("dataset_fotos", exist_ok=True)

# 2. Configurar e iniciar la cámara
pipeline = rs.pipeline()
config = rs.config()
config.enable_stream(rs.stream.color, 640, 480, rs.format.bgr8, 30)
pipeline.start(config)

contador = 0
print("--- CONTROLES ---")
print("Presiona 's' para guardar una foto.")
print("Presiona 'q' para terminar.")

try:
    while True:
        frames = pipeline.wait_for_frames()
        color_frame = frames.get_color_frame()
        if not color_frame:
            continue

        color_image = np.asanyarray(color_frame.get_data())

        # Mostrar la vista previa en vivo
        cv2.imshow("Captura para Dataset", color_image)

        key = cv2.waitKey(1) & 0xFF

        # Guardar imagen con la tecla 's'
        if key == ord("s"):
            nombre_foto = f"dataset_fotos/fresa_{contador:03d}.png"
            cv2.imwrite(nombre_foto, color_image)
            print(f"¡Foto guardada con éxito!: {nombre_foto}")
            contador += 1

        # Salir con la tecla 'q'
        elif key == ord("q"):
            break

finally:
    pipeline.stop()
    cv2.destroyAllWindows()