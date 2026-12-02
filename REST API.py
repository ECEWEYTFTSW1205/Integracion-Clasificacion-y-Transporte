import base64
import hashlib
import requests

MIR_IP = "192.168.0.20"  # Ajusta a "192.168.1.115" si estás en el router Teradye Expo2026
BASE_URL = f"http://192.168.0.20/api/v2.0.0"

USUARIO = "distributor"
PASSWORD = "distributor"

MISSION_GUID = "082d67c7-d702-11f1-8f42-000e8eb5ae71"


def build_auth_header_sha256(user: str, password: str) -> str:
    pwd_hash = hashlib.sha256(password.encode("utf-8")).hexdigest().lower()
    raw = f"{user}:{pwd_hash}".encode("utf-8")
    token = base64.b64encode(raw).decode("ascii")
    return f"Basic {token}"


def enviar_mision(mission_guid: str, mensaje: str = "Trigger Team 4 Queretaro"):
    url = f"{BASE_URL}/mission_queue"
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Authorization": build_auth_header_sha256(USUARIO, PASSWORD),
    }
    payload = {
        "mission_id": mission_guid,
        "message": mensaje,
    }

    response = requests.post(url, headers=headers, json=payload, timeout=5)

    if response.status_code == 401:
        response = requests.post(
            url,
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            auth=(USUARIO, PASSWORD),
            json=payload,
            timeout=5,
        )

    response.raise_for_status()
    data = response.json()
    print("Misión encolada correctamente:", data)
    return data


if __name__ == "__main__":
    enviar_mision(MISSION_GUID)