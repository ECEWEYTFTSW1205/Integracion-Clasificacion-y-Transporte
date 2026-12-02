import base64
import hashlib
import requests

MIR_IP = "192.168.0.20"  # Usar "192.168.12.20" si estás en la red Wi-Fi del MiR
BASE_URL = f"http://192.168.0.20/api/v2.0.0"

USUARIO = "distributor"
PASSWORD = "distributor"


def build_auth_header_sha256(user: str, password: str) -> str:
    pwd_hash = hashlib.sha256(password.encode("utf-8")).hexdigest().lower()
    raw = f"{user}:{pwd_hash}".encode("utf-8")
    token = base64.b64encode(raw).decode("ascii")
    return f"Basic {token}"


def obtener_guid(filtro_nombre: str = ""):
    url = f"{BASE_URL}/missions"
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Authorization": build_auth_header_sha256(USUARIO, PASSWORD),
    }

    response = requests.get(url, headers=headers, timeout=5)

    # Si el firmware usa Basic Auth tradicional en lugar de SHA-256, reintenta una vez
    if response.status_code == 401:
        response = requests.get(
            url,
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            auth=(USUARIO, PASSWORD),
            timeout=5,
        )

    response.raise_for_status()
    misiones = response.json()

    for mision in misiones:
        nombre = mision.get("name", "")
        guid = mision.get("guid", "")
        if filtro_nombre.lower() in nombre.lower():
            print(f"Nombre: {nombre} | GUID: {guid}")


if __name__ == "__main__":
    obtener_guid(filtro_nombre="")