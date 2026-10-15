import cv2
import numpy as np
import pyrealsense2 as rs
from ultralytics import YOLO

# 1. Cargar tu modelo entrenado de la versión 2
modelo = YOLO('runs/detect/fresas_prueba-9/weights/best.pt')

# 2. Inicializar la tubería de la RealSense D435
pipeline = rs.pipeline()
config = rs.config()
config.enable_stream(rs.stream.color, 640, 480, rs.format.bgr8, 30)
config.enable_stream(rs.stream.depth, 640, 480, rs.format.z16, 30)

pipeline.start(config)
colorizer = rs.colorizer()

print("--- PROTOTIPO DE VISIÓN INICIADO ---")
print("Presiona 'q' para salir.")

try:
    while True:
        # Esperar un par coherente de fotogramas (color y profundidad)
        frames = pipeline.wait_for_frames()
        color_frame = frames.get_color_frame()
        depth_frame = frames.get_depth_frame()

        if not color_frame or not depth_frame:
            continue

        # Convertir imágenes a arreglos numpy
        color_image = np.asanyarray(color_frame.get_data())
        depth_colormap = np.asanyarray(colorizer.colorize(depth_frame).get_data())

        # 3. Inferencia de YOLOv8 sobre el frame de color
        resultados = modelo(color_image, conf=0.5)

        # 4. Dibujar las etiquetas (madura/inmadura) sobre la imagen
        frame_anotado = resultados[0].plot()

        # Apilar las imágenes horizontalmente (YOLO a la izq, Profundidad a la der)
        images = np.hstack((frame_anotado, depth_colormap))
        
        # Mostrar el resultado
        cv2.imshow("Prototipo de Deteccion - RealSense D435", images)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
finally:
    pipeline.stop()
    cv2.destroyAllWindows()