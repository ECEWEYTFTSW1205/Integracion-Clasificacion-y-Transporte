# Sistemas Ciberfísicos: Clasificación y transporte — Percepción, Orquestación y Control con MiR250

Repositorio del módulo de visión por computadora, extracción de coordenadas 3D, gestión de charolas y coordinación del robot móvil autónomo **MiR250** y manipulador **UR3e** para la estación de cosecha de fresas (**Fresitas Clasistas**), desarrollado en el **Tecnológico de Monterrey (Campus Querétaro)** — Concentración en Sistemas Ciberfísicos y Mecatrónica.

---

## Flujo general del sistema

El programa principal (`integracionVisionCosechaTransporte.py`) coordina la celda de cosecha mediante el siguiente ciclo:

1. **Espera de orden MQTT:** Escucha el tópico `Traslado_MIR_Cosecha` por el evento `ENVIAR_MIR_COSECHA`.
2. **Despacho del MiR250 por API REST:** Encola la misión correspondiente en `/api/v2.0.0/mission_queue`.
3. **Confirmación de llegada por Modbus TCP:** Monitorea los registros del MiR250 (puerto `502`, enteros de 32 bits en dos palabras de 16 bits *Big Endian*: registro de llegada `1002` y registro de respuesta/estado `1000`).
4. **Captura y percepción:** Toma fotografías RGB y de profundidad alineada con la cámara **Intel RealSense D435**, registra la pose del TCP en cada captura y detecta fresas (`grande_roja`, `chica_roja`) con **YOLOv8** (`ultralytics`) y **OpenCV**.
5. **Detección de huecos y calibración de charola:** Mediante `charola.py`, detecta los puntos blancos circulares en HSV para identificar espacios libres/ocupados en las charolas (`seccion_1` y `seccion_2`) y calcula coordenadas de depósito en el sistema base.
6. **Cosecha y colocación:** Ordena las fresas (de abajo hacia arriba y de izquierda a derecha), desplaza las rutinas de agarre respecto a la fresa de referencia, acciona el *gripper* vía **MQTT** (`robot/gripper/comando` / `robot/gripper/estado` con el ESP32) y deposita cada fresa en el hueco libre correspondiente.
7. **Reporte y liberación del MiR250:** Publica la matriz `4x6` con el estado y tamaño de las fresas colocadas en el tópico MQTT `cosecha`, actualiza el registro Modbus de finalización y, si hubo cosecha, ejecuta `rutina_final`.

---

## Estructura del repositorio

| Archivo | Rol en el proyecto |
| :--- | :--- |
| `integracionVisionCosechaTransporte.py` | Programa principal de integración (MQTT, API REST del MiR250, Modbus TCP, RealSense D435, YOLOv8, UR3e y modo `--calibrar`). |
| `charola.py` | Módulo de gestión de charolas: detecta con visión los huecos libres (puntos blancos en HSV), calcula las coordenadas XY de depósito con calibración por charola, valida la configuración y ejecuta el depósito de la fresa con el *gripper* (MQTT + ESP32). Ver detalle abajo. |
| `coordenadas3D.py` | Prototipo en tiempo real para inferencia YOLOv8 y desproyección de píxeles a coordenadas 3D (`mm`) usando intrínsecos de profundidad de RealSense. |
| `prototipo_realsense.py` | Visualización en paralelo de detección YOLOv8 y mapa de color de profundidad con Intel RealSense D435. |
| `test_camera.py` | Verificación rápida de streams RGB/profundidad y modo de conexión USB de la RealSense D435. |
| `capturar fotos.py` | Captura interactiva de imágenes (`s` para guardar en `dataset_fotos/`, `q` para salir) para construir *datasets*. |
| `entrenar.py` | Entrenamiento de modelo YOLOv8 (`yolov8n.pt`) sobre `Strawberry Harvest Detection.v2i.yolov8/data.yaml`. |
| `Guid API.py` | Consulta por API REST (`GET /api/v2.0.0/missions`) para listar nombres y GUIDs de misiones en el MiR250. |
| `REST API.py` | Prueba independiente para encolar una misión en el MiR250 mediante `POST /api/v2.0.0/mission_queue`. |
| `pruebaConexionModbusMiR.py` | Consola interactiva (`A`, `B`, `Q`) para probar escritura de registros Modbus TCP (`1000` y `1002`) en el MiR250. |
| `pruebaMiRCosecha.py` | Script de prueba para enviar señal de transición hacia empaquetado (`1000 = 1`). |
| `pruebaMiREmpaquetado.py` | Script de prueba para enviar señal de regreso a cosecha (`1000 = 2`). |
| `requirements.txt` | Dependencias de Python del proyecto. |
| `.gitignore` | Exclusión de entornos virtuales, archivos `.env`, caché, paquetes comprimidos, pesos y *datasets*. |

---

## Detalle de `charola.py`

Módulo que decide **dónde** colocar cada fresa y ejecuta el depósito. El programa principal le entrega la imagen, las funciones de conversión píxel ↔ sistema base del robot y las funciones de movimiento.

**Configuración**
* `ORDEN_POR_SECCION`: orden de llenado de los 9 huecos de cada charola (`seccion_1` y `seccion_2`).
* `POSES_HUECOS`: pose `arriba` (aproximación) y `abajo` (depósito) de los 18 huecos, en el sistema base del UR3e. La calibración de cámara solo corrige X e Y; Z y orientación se conservan.
* Parámetros de visión: rango HSV, área mínima y máxima, circularidad mínima y radio de asociación (`RADIO_MATCH_PX`).
* Tolerancia respecto a la pose nominal (`MAX_DIF_NOMINAL_M`, 60 mm) y ajuste fino manual (`OFFSET_FINO_X` / `OFFSET_FINO_Y`).

**Calibración**
* `cargar_calibracion()` y `guardar_calibracion()` leen y escriben `calibracion_charola.json` con la corrección XY de cada charola. El proceso se ejecuta con `--calibrar` desde el programa principal.

**Detección y estado (`EstadoCharola`)**
* `detectar_blobs()`: segmenta los puntos blancos circulares en HSV y filtra por área y circularidad.
* `actualizar()`: estima el corrimiento global de la charola en la imagen, asocia cada punto blanco con su hueco, mide su posición XY con la profundidad y lo marca como libre u ocupado. Descarta las mediciones sin profundidad válida o a más de 60 mm de la pose nominal.
* `libres()`, `ocupados()`, `sin_pose()` y `siguiente_libre()`: consultan el estado de los huecos en el orden de llenado.
* `poses_hueco()`: devuelve las poses finales (medición de cámara + calibración + ajuste fino).

**Gripper**
* `controlar_electrovalvula("OPEN" | "CLOSE")`: publica el comando por MQTT y espera la confirmación del ESP32 (tiempo máximo de 40 s). Ignora los mensajes retenidos.

**Depósito**
* `colocar_en_hueco()`: se mueve arriba del hueco, baja, abre el *gripper*, sube, vuelve al punto de origen y marca el hueco como ocupado.

**Validación**
* `validar_configuracion()`: revisa las poses y la calibración antes de mover el robot.

---

## Requisitos e instalación

1. Crea y activa un entorno virtual de Python (se recomienda Python 3.11):
   ```bash
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```
2. Instala las dependencias:
   ```bash
   pip install -r requirements.txt
   ```
   Asegúrate de tener instalados `ur-rtde` (`rtde_control`, `rtde_receive`) y `pyrealsense2` compatibles con tu sistema operativo y versión de Python.

---

## Uso y ejecución

* **Verificar cámara RealSense:**
  ```bash
  python test_camera.py
  python prototipo_realsense.py
  ```
* **Probar detección y coordenadas 3D:**
  ```bash
  python coordenadas3D.py
  ```
* **Calibrar charolas (genera `calibracion_charola.json`):**
  ```bash
  python integracionVisionCosechaTransporte.py --calibrar
  ```
* **Ejecutar el ciclo completo de cosecha:**
  ```bash
  python integracionVisionCosechaTransporte.py
  ```

---

## Notas de configuración y seguridad

* **Direcciones IP y credenciales:** Antes de ejecutar en campo o laboratorio, verifica las direcciones IP del MiR250, del controlador UR3e y de los *brokers* MQTT, así como los GUIDs de misión, evitando subir credenciales o direcciones sensibles en archivos de configuración locales (`.env`).
* **Archivos de pesos y *datasets*:** El código espera los pesos entrenados de YOLO en las rutas configuradas (por ejemplo `runs/detect/fresas_3clases/weights/best.pt` en el script principal y `runs/detect/fresas_prueba-9/weights/best.pt` en los prototipos de visión). Al estar excluidos en `.gitignore`, deben colocarse en el entorno local de ejecución.

---

## Autoría y contexto académico

* **Autores:** Equipo de clasificación y transporte
* **Institución:** Tecnológico de Monterrey — Campus Querétaro
* **Programa:** Concentración en Sistemas Ciberfísicos
