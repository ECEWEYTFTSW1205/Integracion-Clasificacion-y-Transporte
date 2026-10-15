from ultralytics import YOLO

if __name__ == '__main__':
    # Cargar el modelo base
    model = YOLO('yolov8n.pt')

    # Iniciar entrenamiento con la ruta exacta de tu dataset
    results = model.train(
        data='Strawberry Harvest Detection.v2i.yolov8/data.yaml', 
        epochs=30,
        imgsz=640,
        batch=8,
        name='fresas_prueba'
    )