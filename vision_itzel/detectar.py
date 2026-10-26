import argparse, time
import cv2
import numpy as np
from ultralytics import YOLO

RECOGER = {"grande_roja", "chica_roja"}

def dibujar(img, caja, nombre, conf, xyz=None):
    x1, y1, x2, y2 = map(int, caja)
    rec = nombre in RECOGER
    color = (0, 200, 0) if rec else (0, 0, 255)
    txt = f"{nombre} {conf:.2f} -> {'RECOGER' if rec else 'NO'}"
    cv2.rectangle(img, (x1, y1), (x2, y2), color, 2)
    cv2.putText(img, txt, (x1, max(15, y1 - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2)
    if xyz is not None:
        t = f"X{xyz[0]:.0f} Y{xyz[1]:.0f} Z{xyz[2]:.0f} mm"
        cv2.putText(img, t, (x1, y2 + 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

def abrir(a):
    if a.webcam:
        return None, None, None, None, None, cv2.VideoCapture(0)
    import pyrealsense2 as rs
    pipe = rs.pipeline()
    cfg = rs.config()
    cfg.enable_stream(rs.stream.color, 640, 480, rs.format.bgr8, 30)
    cfg.enable_stream(rs.stream.depth, 640, 480, rs.format.z16, 30)
    prof = pipe.start(cfg)
    align = rs.align(rs.stream.color)
    intr = prof.get_stream(rs.stream.color).as_video_stream_profile().get_intrinsics()
    scale = prof.get_device().first_depth_sensor().get_depth_scale()
    return rs, pipe, align, intr, scale, None

def bucle(model, a):
    rs, pipe, align, intr, scale, cap = abrir(a)
    ultimo = 0
    try:
        while True:
            depth = None
            if cap is not None:
                ok, frame = cap.read()
                if not ok:
                    break
            else:
                fr = align.process(pipe.wait_for_frames())
                c, d = fr.get_color_frame(), fr.get_depth_frame()
                if not c or not d:
                    continue
                frame = np.asanyarray(c.get_data())
                depth = np.asanyarray(d.get_data())
            r = model(frame, conf=a.conf, imgsz=640, verbose=False)[0]
            salida = []
            for b in r.boxes:
                nombre = r.names[int(b.cls[0])]
                x1, y1, x2, y2 = b.xyxy[0].tolist()
                xyz = None
                if depth is not None and nombre in RECOGER:
                    cx, cy = int((x1 + x2) / 2), int((y1 + y2) / 2)
                    v = depth[max(0, cy - 4):cy + 5, max(0, cx - 4):cx + 5]
                    v = v[v > 0]
                    if v.size:
                        z = float(np.median(v)) * scale
                        p = rs.rs2_deproject_pixel_to_point(intr, [cx, cy], z)
                        xyz = [p[0] * 1000, p[1] * 1000, p[2] * 1000]
                        salida.append((nombre, xyz))
                dibujar(frame, (x1, y1, x2, y2), nombre, float(b.conf[0]), xyz)
            if salida and time.time() - ultimo > 1.0:
                for n, p in salida:
                    print(f"RECOGER {n}: X={p[0]:.0f} Y={p[1]:.0f} Z={p[2]:.0f} mm")
                ultimo = time.time()
            cv2.imshow("detectar (q = salir)", frame)
            k = cv2.waitKey(1) & 0xFF
            if k in (ord("q"), ord("Q"), 27):
                break
    finally:
        if pipe:
            pipe.stop()
        if cap:
            cap.release()
        cv2.destroyAllWindows()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelo", default="runs/detect/fresas_3clases/weights/best.pt")
    ap.add_argument("--conf", type=float, default=0.5)
    ap.add_argument("--img", help="probar con una foto (sin camara)")
    ap.add_argument("--webcam", action="store_true", help="webcam normal, sin 3D")
    a = ap.parse_args()
    model = YOLO(a.modelo)
    if a.img:
        frame = cv2.imread(a.img)
        r = model(frame, conf=a.conf, imgsz=640, verbose=False)[0]
        for b in r.boxes:
            dibujar(frame, b.xyxy[0].tolist(), r.names[int(b.cls[0])], float(b.conf[0]))
        cv2.imshow("detectar", frame)
        cv2.waitKey(0)
    else:
        bucle(model, a)

main()
