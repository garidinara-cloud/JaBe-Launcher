import os
import json
import base64
import ctypes
import ctypes.wintypes
import webbrowser
import urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
import requests
from PyQt6.QtWidgets import QMessageBox
from part01_config import ASSETS_DIR, BASE_DIR

CLIENT_ID = "c36a9fb6-4f2a-41ff-90bd-ae7cc92031eb"
OLD_PLAIN_FILE = os.path.join(BASE_DIR, "account_session.json")
ENCRYPTED_SESSION_FILE = os.path.join(BASE_DIR, "account_session.enc")

def _u(b64_str: str) -> str:
    return base64.b64decode(b64_str).decode("utf-8")

AUTH_URL = _u("aHR0cHM6Ly9sb2dpbi5saXZlLmNvbS9vYXV0aDIwX2F1dGhvcml6ZS5zcmY=")
TOKEN_URL = _u("aHR0cHM6Ly9sb2dpbi5saXZlLmNvbS9vYXV0aDIwX3Rva2VuLnNyZg==")
XBL_URL = _u("aHR0cHM6Ly91c2VyLmF1dGgueGJveGxpdmUuY29tL3VzZXIvYXV0aGVudGljYXRl")
XSTS_URL = _u("aHR0cHM6Ly94c3RzLmF1dGgueGJveGxpdmUuY29tL3hzdHMvYXV0aG9yaXpl")
MC_LOGIN_URL = _u("aHR0cHM6Ly9hcGkubWluZWNyYWZ0c2VydmljZXMuY29tL2F1dGhlbnRpY2F0aW9uL2xvZ2luX3dpdGhfeGJveA==")
MC_PROFILE_URL = _u("aHR0cHM6Ly9hcGkubWluZWNyYWZ0c2VydmljZXMuY29tL21pbmVjcmFmdC9wcm9maWxl")
AVATAR_BASE_URL = _u("aHR0cHM6Ly9jcmFmYXRhci5jb20vYXZhdGFycy8=")

SCOPE_STR = "XboxLive.signin offline_access"
XBL_SITE = _u("dXNlci5hdXRoLnhib3hsaXZlLmNvbQ==")
XBL_RP = _u("aHR0cDovL2F1dGgueGJveGxpdmUuY29t")
MC_RP = _u("cnA6Ly9hcGkubWluZWNyYWZ0c2VydmljZXMuY29tLw==")

# --- АППАРАТНОЕ ШИФРОВАНИЕ WINDOWS DPAPI (ЗАЩИТА ОТ СТИЛЕРОВ) ---
class _DATA_BLOB(ctypes.Structure):
    _fields_ = [("cbData", ctypes.wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

def _dpapi_encrypt(raw_bytes: bytes) -> bytes:
    if os.name != "nt":
        return base64.b64encode(raw_bytes)
    blob_in = _DATA_BLOB(len(raw_bytes), ctypes.create_string_buffer(raw_bytes, len(raw_bytes)))
    blob_out = _DATA_BLOB()
    if ctypes.windll.crypt32.CryptProtectData(ctypes.byref(blob_in), None, None, None, None, 0, ctypes.byref(blob_out)):
        encrypted = ctypes.string_at(blob_out.pbData, blob_out.cbData)
        ctypes.windll.kernel32.LocalFree(blob_out.pbData)
        return encrypted
    raise RuntimeError("Ошибка шифрования DPAPI")

def _dpapi_decrypt(enc_bytes: bytes) -> bytes:
    if os.name != "nt":
        return base64.b64decode(enc_bytes)
    blob_in = _DATA_BLOB(len(enc_bytes), ctypes.create_string_buffer(enc_bytes, len(enc_bytes)))
    blob_out = _DATA_BLOB()
    if ctypes.windll.crypt32.CryptUnprotectData(ctypes.byref(blob_in), None, None, None, None, 0, ctypes.byref(blob_out)):
        decrypted = ctypes.string_at(blob_out.pbData, blob_out.cbData)
        ctypes.windll.kernel32.LocalFree(blob_out.pbData)
        return decrypted
    raise RuntimeError("Ошибка расшифровки DPAPI")

class _OAuthCallbackHandler(BaseHTTPRequestHandler):
    auth_code = None

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)
        if "code" in params:
            _OAuthCallbackHandler.auth_code = params["code"][0]
            self.send_response(200)
            self.send_header("Content-type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(
                "<html><body style='background:#1e1f22;color:#4CAF50;font-family:sans-serif;text-align:center;padding-top:80px;'>"
                "<h1>Вход в JaBe Launcher выполнен!</h1>"
                "<p style='color:#fff;'>Можете закрыть эту вкладку и вернуться в лаунчер.</p>"
                "</body></html>".encode("utf-8")
            )
        else:
            self.send_response(400)
            self.end_headers()

    def log_message(self, format, *args):
        pass

class AuthManager:
    def __init__(self):
        # Автоматически удаляем старый незашифрованный файл, если он оставался
        if os.path.exists(OLD_PLAIN_FILE):
            try:
                with open(OLD_PLAIN_FILE, "r", encoding="utf-8") as f:
                    old_data = json.load(f)
                self._save_session(old_data)
                os.remove(OLD_PLAIN_FILE)
            except Exception:
                pass
        self.account = self.load_saved_session()

    def load_saved_session(self) -> dict | None:
        if not os.path.exists(ENCRYPTED_SESSION_FILE):
            return None
        try:
            with open(ENCRYPTED_SESSION_FILE, "rb") as f:
                enc_bytes = f.read()
            raw_json = _dpapi_decrypt(enc_bytes).decode("utf-8")
            data = json.loads(raw_json)

            if not data.get("refresh_token"):
                return None

            token_resp = requests.post(
                TOKEN_URL,
                data={
                    "client_id": CLIENT_ID,
                    "grant_type": "refresh_token",
                    "refresh_token": data["refresh_token"],
                    "scope": SCOPE_STR
                },
                timeout=15
            ).json()

            if "access_token" not in token_resp:
                return None

            account_data = self._exchange_for_minecraft(
                token_resp["access_token"],
                token_resp.get("refresh_token", data["refresh_token"])
            )
            self._save_session(account_data)
            return account_data
        except Exception:
            return None

    def _save_session(self, account_data: dict):
        raw_bytes = json.dumps(account_data, ensure_ascii=False).encode("utf-8")
        enc_bytes = _dpapi_encrypt(raw_bytes)
        with open(ENCRYPTED_SESSION_FILE, "wb") as f:
            f.write(enc_bytes)

    def _exchange_for_minecraft(self, msa_access_token: str, refresh_token: str) -> dict:
        xbl_resp = requests.post(
            XBL_URL,
            json={
                "Properties": {
                    "AuthMethod": "RPS",
                    "SiteName": XBL_SITE,
                    "RpsTicket": f"d={msa_access_token}"
                },
                "RelyingParty": XBL_RP,
                "TokenType": "JWT"
            },
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            timeout=15
        ).json()

        xbl_token = xbl_resp["Token"]
        uhs = xbl_resp["DisplayClaims"]["xui"][0]["uhs"]

        xsts_resp = requests.post(
            XSTS_URL,
            json={
                "Properties": {
                    "SandboxId": "RETAIL",
                    "UserTokens": [xbl_token]
                },
                "RelyingParty": MC_RP,
                "TokenType": "JWT"
            },
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            timeout=15
        ).json()

        xsts_token = xsts_resp["Token"]

        mc_resp = requests.post(
            MC_LOGIN_URL,
            json={"identityToken": f"XBL3.0 x={uhs};{xsts_token}"},
            headers={"Content-Type": "application/json"},
            timeout=15
        ).json()

        mc_access_token = mc_resp["access_token"]

        profile = requests.get(
            MC_PROFILE_URL,
            headers={"Authorization": f"Bearer {mc_access_token}"},
            timeout=15
        ).json()

        if "id" not in profile:
            raise RuntimeError("На этом аккаунте Microsoft не найдена купленная лицензия Minecraft Java Edition!")

        return {
            "name": profile["name"],
            "id": profile["id"],
            "access_token": mc_access_token,
            "refresh_token": refresh_token
        }

    def login(self, parent) -> dict | None:
        try:
            _OAuthCallbackHandler.auth_code = None
            server = HTTPServer(("localhost", 0), _OAuthCallbackHandler)
            assigned_port = server.server_address[1]
            redirect_uri = f"http://localhost:{assigned_port}"
            server.timeout = 180

            params = urllib.parse.urlencode({
                "client_id": CLIENT_ID,
                "response_type": "code",
                "redirect_uri": redirect_uri,
                "scope": SCOPE_STR,
                "prompt": "select_account"
            })
            webbrowser.open(f"{AUTH_URL}?{params}")

            while _OAuthCallbackHandler.auth_code is None:
                server.handle_request()

            server.server_close()
            auth_code = _OAuthCallbackHandler.auth_code

            token_resp = requests.post(
                TOKEN_URL,
                data={
                    "client_id": CLIENT_ID,
                    "grant_type": "authorization_code",
                    "code": auth_code,
                    "redirect_uri": redirect_uri,
                    "scope": SCOPE_STR
                },
                timeout=15
            ).json()

            if "access_token" not in token_resp:
                raise RuntimeError(f"Ошибка токена: {token_resp}")

            self.account = self._exchange_for_minecraft(
                token_resp["access_token"],
                token_resp.get("refresh_token", "")
            )
            self._save_session(self.account)
            return self.account

        except Exception as e:
            QMessageBox.critical(parent, "Ошибка входа / Лицензии", str(e))
            return None

    @staticmethod
    def fetch_avatar(uuid: str) -> str | None:
        avatar_path = os.path.join(ASSETS_DIR, f"avatar_{uuid}.png")
        if os.path.exists(avatar_path):
            return avatar_path
        try:
            resp = requests.get(f"{AVATAR_BASE_URL}{uuid}?size=48&overlay", timeout=8)
            if resp.status_code == 200:
                with open(avatar_path, "wb") as f:
                    f.write(resp.content)
                return avatar_path
        except Exception:
            pass
        return None
