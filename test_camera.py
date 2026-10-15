import cv2
import numpy as np
import pyrealsense2 as rs

pipeline = rs.pipeline()
config = rs.config()

config.enable_stream(rs.stream.color, 640, 480, rs.format.bgr8, 30)
config.enable_stream(rs.stream.depth, 640, 480, rs.format.z16, 30)

# Iniciar la cámara y obtener el perfil
profile = pipeline.start(config)

# Verificar en qué modo USB arrancó
device = profile.get_device()
usb_type = device.get_info(rs.camera_info.usb_type_descriptor)
print(f"--> Cámara conectada en modo: USB {usb_type} <--")

colorizer = rs.colorizer()

try:
    while True:
        frames = pipeline.wait_for_frames()
        color_frame = frames.get_color_frame()
        depth_frame = frames.get_depth_frame()

        if not color_frame or not depth_frame:
            continue

        color_image = np.asanyarray(color_frame.get_data())
        depth_colormap = np.asanyarray(colorizer.colorize(depth_frame).get_data())

        images = np.hstack((color_image, depth_colormap))
        cv2.imshow("RealSense D435", images)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
finally:
    pipeline.stop()
    cv2.destroyAllWindows()