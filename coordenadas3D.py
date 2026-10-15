import cv2
import numpy as np
import pyrealsense2 as rs
from ultralytics import YOLO

# 1. Cargar el modelo entrenado
modelo = YOLO('runs/detect/fresas_prueba-9/weights/best.pt')

# 2. Configurar e iniciar la Intel RealSense D435
pipeline = rs.pipeline()
config = rs.config()
config.enable_stream(rs.stream.color, 640, 480, rs.format.bgr8, 30)
config.enable_stream(rs.stream.depth, 640, 480, rs.format.z16, 30)

# Iniciar la cámara y obtener los parámetros intrínsecos
profile = pipeline.start(config)
depth_profile = rs.video_stream_profile(profile.get_stream(rs.stream.depth))
depth_intrinsics = depth_profile.get_intrinsics()

print("--- VISIÓN 3D INICIADA ---")
print("Presiona 'q' para salir.")

try:
    while True:
        frames = pipeline.wait_for_frames()
        depth_frame = frames.get_depth_frame()
        color_frame = frames.get_color_frame()

        if not depth_frame or not color_frame:
            continue

        color_image = np.asanyarray(color_frame.get_data())

        # 3. Inferencia de YOLOv8
        resultados = modelo(color_image, conf=0.5)
        frame_anotado = resultados[0].plot()

        # 4. Extracción de coordenadas 3D para cada fresa detectada
        for box in resultados[0].boxes:
            # Obtener las esquinas de la caja
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            
            # Calcular el centro (cx, cy) de la fresa
            cx = int((x1 + x2) / 2)
            cy = int((y1 + y2) / 2)
            
            # Obtener la distancia Z (profundidad) en metros directamente del sensor
            distancia_z = depth_frame.get_distance(cx, cy)
            
            # Desproyectar el pixel 2D a un punto 3D usando los intrínsecos de la cámara
            punto_3d = rs.rs2_deproject_pixel_to_point(depth_intrinsics, [cx, cy], distancia_z)
            
            # Convertir a milímetros para mayor facilidad con el UR3e
            x_mm = punto_3d[0] * 1000
            y_mm = punto_3d[1] * 1000
            z_mm = punto_3d[2] * 1000
            
            # Dibujar un punto central y el texto con las coordenadas
            cv2.circle(frame_anotado, (cx, cy), 5, (0, 255, 0), -1)
            texto_coord = f"X:{x_mm:.0f} Y:{y_mm:.0f} Z:{z_mm:.0f} mm"
            
            # Colocar el texto un poco más arriba de la etiqueta de clase
            cv2.putText(frame_anotado, texto_coord, (x1, y1 - 25), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 2)

        cv2.imshow("Coordenadas 3D - UR3e", frame_anotado)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
finally:
    pipeline.stop()
    cv2.destroyAllWindows()