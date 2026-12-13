"""
MiDeck - servidor del PC
========================
Convierte una tablet Android conectada por USB en un panel de control
tipo Stream Deck para Windows.

    python servidor.py          -> modo normal (Windows)
    python servidor.py --demo   -> datos de prueba (cualquier sistema)
    python servidor.py --debug  -> mas detalle en mideck.log

La tablet abre http://localhost:8765 a traves del cable USB gracias a
"adb reverse", que este mismo programa configura solo cada vez que
conectas la tablet.
"""

import asyncio
import base64
import hashlib
import json
import logging
import math
import os
import random
import shutil
import struct
import subprocess
import sys
import threading
import time
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

VERSION = "2.2"
ES_WINDOWS = sys.platform == "win32"
# Empaquetado como MiDeck.exe (PyInstaller): el programa va en la carpeta de instalacion y
# los datos del usuario (config, registro, iconos) en %APPDATA%\MiDeck.
CONGELADO = bool(getattr(sys, "frozen", False))
CODIGO = Path(__file__).resolve().parent
RECURSOS = Path(getattr(sys, "_MEIPASS", CODIGO))
if CONGELADO:
    BASE = Path(os.environ.get("APPDATA") or Path.home()) / "MiDeck"
    BASE.mkdir(parents=True, exist_ok=True)
else:
    BASE = CODIGO
CONFIG_PATH = BASE / "config.json"
if not CONFIG_PATH.exists() and (RECURSOS / "config_inicial.json").exists():
    try:
        shutil.copy(RECURSOS / "config_inicial.json", CONFIG_PATH)
    except OSError:
        pass
PANEL_PATH = RECURSOS / "panel.html"
BIENVENIDA_PATH = RECURSOS / "bienvenida.html"
LOG_PATH = BASE / "mideck.log"


def comando_propio(*args):
    """Cómo volver a lanzar MiDeck: MiDeck.exe ... o pythonw servidor.py ..."""
    if CONGELADO:
        return [sys.executable] + list(args)
    return [sys.executable, str(CODIGO / "servidor.py")] + list(args)
DEMO = ("--demo" in sys.argv) or not ES_WINDOWS

# COM en modo multihilo (evita choques entre pycaw y las APIs de Windows)
sys.coinit_flags = 0
SIN_VENTANA = 0x08000000 if ES_WINDOWS else 0  # CREATE_NO_WINDOW

# MiDeck funciona con dos procesos: un "guardian" muy simple que arranca el programa de verdad
# (el "hijo") y lo vuelve a lanzar si se cierra, se cae o deja de responder.
ES_HIJO = "--hijo" in sys.argv

# ----------------------------------------------------------------- registro
log = logging.getLogger("mideck")
log.setLevel(logging.DEBUG if "--debug" in sys.argv else logging.INFO)
_fmt = logging.Formatter("%(asctime)s  %(message)s" if ES_HIJO else "%(asctime)s  [guardian] %(message)s", "%H:%M:%S")
try:
    if not ES_HIJO and LOG_PATH.exists() and LOG_PATH.stat().st_size > 1_000_000:
        os.replace(LOG_PATH, LOG_PATH.with_suffix(".old.log"))
    _fh = logging.FileHandler(LOG_PATH, mode="a", encoding="utf-8")
    _fh.setFormatter(_fmt)
    log.addHandler(_fh)
except OSError:
    pass
if ES_HIJO:   # si el programa se cae por un fallo interno de Windows/Python, apunta donde
    try:
        import faulthandler
        _fallos = open(BASE / "mideck_fallos.log", "a", encoding="utf-8")
        _fallos.write(f"\n--- arranque {time.strftime('%Y-%m-%d %H:%M:%S')} ---\n")
        _fallos.flush()
        faulthandler.enable(_fallos, all_threads=True)
    except Exception:
        pass
if sys.stdout is not None and not ES_HIJO:  # con pythonw no hay consola
    _sh = logging.StreamHandler(sys.stdout)
    _sh.setFormatter(_fmt)
    log.addHandler(_sh)


# ----------------------------------------------------------- configuracion
CONFIG_POR_DEFECTO = {
    "puerto": 8765,
    "permitir_wifi": False,
    "adb": "",
    "tablet": {"abrir_panel_al_conectar": True, "pantalla_siempre_encendida": True,
               "spotify_en_tablet": True, "brillo_reposo": 12},
    "panel": {"columnas": 3, "filas": 5, "reposo_minutos": 5},
    "tiempo": {"ciudad": "Madrid"},
    "calendario": {"ical": [], "dias": 7},
    "avisos": {"apps": ["whatsapp", "discord"], "mostrar_texto": True},
    "compartir": {"carpeta": ""},
    "reproductor": {"app_preferida": "spotify"},
    "discord": {"silenciar": "ctrl+shift+alt+f9", "ensordecer": "ctrl+shift+alt+f10"},
    "mezclador": {"ocultar": [], "nombres": {}, "orden": []},
    "salidas": {"ocultar": ["Hands-Free"], "nombres": {}},
    "botones": [],
}

NOMBRES_APPS = {
    "spotify.exe": "Spotify", "discord.exe": "Discord", "chrome.exe": "Chrome",
    "msedge.exe": "Edge", "firefox.exe": "Firefox", "opera.exe": "Opera",
    "brave.exe": "Brave", "steam.exe": "Steam", "steamwebhelper.exe": "Steam",
    "whatsapp.exe": "WhatsApp", "whatsapp.root.exe": "WhatsApp", "vlc.exe": "VLC",
    "obs64.exe": "OBS", "teams.exe": "Teams", "ms-teams.exe": "Teams",
}


class Config:
    def __init__(self):
        self.data = json.loads(json.dumps(CONFIG_POR_DEFECTO))
        self.mtime = 0.0
        self.cargar()

    def cargar(self):
        try:
            mt = CONFIG_PATH.stat().st_mtime
        except OSError:
            log.warning("No encuentro config.json, uso la configuracion por defecto")
            return False
        if mt == self.mtime:
            return False
        try:
            nuevo = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        except Exception as e:  # JSON mal escrito: avisamos y seguimos con el anterior
            log.error("config.json tiene un error y no lo cargo: %s", e)
            self.mtime = mt
            return False
        datos = json.loads(json.dumps(CONFIG_POR_DEFECTO))
        for k, v in nuevo.items():
            if isinstance(v, dict) and isinstance(datos.get(k), dict):
                datos[k].update(v)
            else:
                datos[k] = v
        for i, b in enumerate(datos.get("botones", [])):
            b.setdefault("id", f"b{i}")
            b.setdefault("accion", {})
        self.data = datos
        self.mtime = mt
        log.info("Configuracion cargada (%d botones)", len(datos.get("botones", [])))
        return True

    def guardar(self):
        tmp = CONFIG_PATH.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, CONFIG_PATH)
        self.mtime = CONFIG_PATH.stat().st_mtime

    def __getitem__(self, k):
        return self.data[k]

    def boton(self, bid):
        for b in self.data.get("botones", []):
            if b.get("id") == bid:
                return b
        return None


CFG = Config()


# ----------------------------------------------------------- utilidades
def ejecutar(cmd, timeout=8, env=None):
    """Lanza un programa sin abrir ventanas y devuelve su salida."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env, stdin=subprocess.DEVNULL,
                           encoding="utf-8", errors="replace", creationflags=SIN_VENTANA)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except Exception as e:
        return -1, str(e)


def ejecutar_adb(cmd, timeout=15):
    """Como ejecutar(), pero sin tuberias: si adb arranca su servidor en segundo plano,
    ese servidor hereda las tuberias y subprocess se queda esperando para siempre."""
    import tempfile
    try:
        with tempfile.TemporaryFile() as f:
            p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT,
                                 creationflags=SIN_VENTANA)
            try:
                code = p.wait(timeout)
            except subprocess.TimeoutExpired:
                p.kill()
                return -1, "tiempo agotado"
            f.seek(0)
            return code, f.read().decode("utf-8", "replace")
    except Exception as e:
        return -1, str(e)


def png(ancho, alto, pixel):
    """Codificador PNG minimo (RGB) para no depender de librerias de imagen."""
    filas = bytearray()
    for y in range(alto):
        filas.append(0)
        for x in range(ancho):
            filas += bytes(pixel(x, y))

    def trozo(tipo, datos):
        c = struct.pack("!I", len(datos)) + tipo + datos
        return c + struct.pack("!I", zlib.crc32(tipo + datos) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n"
            + trozo(b"IHDR", struct.pack("!IIBBBBB", ancho, alto, 8, 2, 0, 0, 0))
            + trozo(b"IDAT", zlib.compress(bytes(filas), 9))
            + trozo(b"IEND", b""))


_iconos = {}


def icono_app(tam):
    """Icono de la app: rejilla 2x2 sobre fondo oscuro."""
    if tam in _iconos:
        return _iconos[tam]
    fondo, claro, tenue = (11, 12, 14), (236, 236, 239), (92, 97, 107)
    lado = tam * 0.2       # cada cuadradito
    hueco = tam * 0.06
    radio = lado * 0.22
    ini = (tam - (2 * lado + hueco)) / 2

    def pixel(x, y):
        for fila in range(2):
            for col in range(2):
                x0 = ini + col * (lado + hueco)
                y0 = ini + fila * (lado + hueco)
                if x0 <= x < x0 + lado and y0 <= y < y0 + lado:
                    dx = max(x0 + radio - x, 0, x - (x0 + lado - radio))
                    dy = max(y0 + radio - y, 0, y - (y0 + lado - radio))
                    if dx * dx + dy * dy <= radio * radio:
                        return tenue if (fila, col) == (1, 1) else claro
        return fondo

    _iconos[tam] = png(tam, tam, pixel)
    return _iconos[tam]


# ------------------------------------------------------------- teclado
VK = {"ctrl": 0x11, "control": 0x11, "shift": 0x10, "mayus": 0x10, "alt": 0x12,
      "win": 0x5B, "windows": 0x5B, "enter": 0x0D, "intro": 0x0D, "esc": 0x1B,
      "escape": 0x1B, "tab": 0x09, "espacio": 0x20, "space": 0x20,
      "backspace": 0x08, "retroceso": 0x08, "supr": 0x2E, "delete": 0x2E,
      "insert": 0x2D, "ins": 0x2D, "inicio": 0x24, "home": 0x24, "fin": 0x23,
      "end": 0x23, "repag": 0x21, "pageup": 0x21, "avpag": 0x22, "pagedown": 0x22,
      "izquierda": 0x25, "left": 0x25, "arriba": 0x26, "up": 0x26,
      "derecha": 0x27, "right": 0x27, "abajo": 0x28, "down": 0x28,
      "impr": 0x2C, "printscreen": 0x2C, "pausa": 0x13, "pause": 0x13,
      "play": 0xB3, "siguiente": 0xB0, "anterior": 0xB1, "stop": 0xB2,
      "silencio": 0xAD, "volmenos": 0xAE, "volmas": 0xAF}
VK.update({f"f{i}": 0x6F + i for i in range(1, 25)})
VK.update({chr(c).lower(): c for c in range(ord("A"), ord("Z") + 1)})
VK.update({str(d): 0x30 + d for d in range(10)})
VK.update({f"num{d}": 0x60 + d for d in range(10)})
EXTENDIDAS = {0x5B, 0x2E, 0x2D, 0x24, 0x23, 0x21, 0x22, 0x25, 0x26, 0x27, 0x28,
              0x2C, 0xB3, 0xB0, 0xB1, 0xB2, 0xAD, 0xAE, 0xAF}


def pulsar_teclas(combo):
    """Pulsa una combinacion tipo 'ctrl+shift+alt+f9'."""
    codigos = []
    for parte in combo.lower().replace(" ", "").split("+"):
        if parte not in VK:
            raise ValueError(f"No conozco la tecla '{parte}'")
        codigos.append(VK[parte])
    if DEMO:
        log.info("[demo] teclas: %s", combo)
        return
    import ctypes
    u32 = ctypes.windll.user32

    def tecla(vk, arriba):
        flags = (0x0002 if arriba else 0) | (0x0001 if vk in EXTENDIDAS else 0)
        u32.keybd_event(vk, u32.MapVirtualKeyW(vk, 0) & 0xFF, flags, 0)

    for c in codigos:
        tecla(c, False)
        time.sleep(0.015)
    time.sleep(0.03)
    for c in reversed(codigos):
        tecla(c, True)
        time.sleep(0.015)


def abrir(destino, args=None):
    """Abre apps, webs y carpetas a traves de explorer.exe, en un proceso aparte.
    (Abrirlas desde dentro de MiDeck con os.startfile podia tumbar el programa entero.)"""
    if DEMO:
        log.info("[demo] abrir: %s %s", destino, args or "")
        return
    if args:
        subprocess.Popen([destino] + list(args), creationflags=SIN_VENTANA, cwd=str(Path.home()))
        return
    esquema = destino.split(":", 1)[0].lower() if ":" in destino else ""
    if len(esquema) > 1 and esquema not in ("shell", "http", "https") and not Path(destino).exists():
        import winreg   # protocolo tipo whatsapp:// -> comprobar que hay una app que lo abra
        try:
            winreg.CloseKey(winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, esquema))
        except OSError:
            raise ValueError(f"no hay ninguna app instalada que abra '{destino}'")
    if destino.lower() in ("explorer.exe", "explorer"):
        cmd = ["explorer.exe"]
    elif not esquema and not Path(destino).exists() and all(c.isalnum() or c in "._-" for c in destino):
        cmd = ["cmd", "/c", "start", "", destino]   # programa por nombre, p. ej. notepad.exe
    else:
        cmd = ["explorer.exe", destino]
    subprocess.Popen(cmd, cwd=str(Path.home()), creationflags=SIN_VENTANA,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# ------------------------------------------------------- reproductor (SMTC)
def _segundos(v):
    if v is None:
        return 0.0
    if hasattr(v, "total_seconds"):
        return v.total_seconds()
    if hasattr(v, "duration"):
        return v.duration / 1e7
    try:
        return float(v) / 1e7
    except Exception:
        return 0.0


def _nombre_reproductor(aumid):
    a = (aumid or "").lower()
    for clave, nombre in (("spotify", "Spotify"), ("chrome", "Chrome"), ("msedge", "Edge"),
                          ("308046b0af4a39cb", "Firefox"), ("firefox", "Firefox"),
                          ("opera", "Opera"), ("brave", "Brave"), ("vlc", "VLC"),
                          ("zunemusic", "Reproductor multimedia"), ("youtube", "YouTube")):
        if clave in a:
            return nombre
    base = (aumid or "").split("!")[0].split("\\")[-1]
    return base[:-4] if base.lower().endswith(".exe") else (base or "Reproductor")


class Reproductor:
    def __init__(self):
        self.ok = False
        self.gestor = None
        self.mods = None
        self.info = None
        self.caratula = None   # (bytes, tipo)
        self.car_clave = None
        self.car_hash = None
        self.car_ver = 0
        self.car_reintentos = 0
        # demo
        self._d_pistas = [("Midnight City", "M83", "Hurry Up, We're Dreaming", 243),
                          ("Intro", "The xx", "xx", 128),
                          ("Teardrop", "Massive Attack", "Mezzanine", 330)]
        self._d_i, self._d_pos, self._d_play, self._d_t = 0, 37.0, True, time.time()

    # ---- hilo propio: si Windows o una app (p. ej. Chrome) se cuelga al responder,
    #      solo se queda parado este hilo, nunca el panel entero
    def _nuevo_hilo(self):
        loop = asyncio.new_event_loop()

        def correr():
            if ES_WINDOWS:
                try:
                    import ctypes
                    ctypes.windll.ole32.CoInitializeEx(None, 0)
                except Exception:
                    pass
            asyncio.set_event_loop(loop)
            loop.run_forever()

        threading.Thread(target=correr, daemon=True, name="multimedia").start()
        self.mloop = loop
        self.atascos = 0

    async def _en_hilo(self, coro, limite):
        fut = asyncio.run_coroutine_threadsafe(coro, self.mloop)
        try:
            r = await asyncio.wait_for(asyncio.wrap_future(fut), limite)
            self.atascos = 0
            return r
        except asyncio.TimeoutError:
            fut.cancel()
            self.atascos += 1
            if self.atascos >= 3:
                log.warning("Los controles multimedia de Windows no responden: reinicio esa parte")
                self._nuevo_hilo()
                self.ok = False
                asyncio.ensure_future(self.iniciar())
            raise

    async def iniciar(self):
        if not hasattr(self, "mloop"):
            self._nuevo_hilo()
        try:
            await self._en_hilo(self._iniciar(), 15)
        except Exception as e:
            log.warning("Reproductor: no arranca (%s)", e)

    async def leer(self):
        try:
            return await self._en_hilo(self._leer(), 4)
        except Exception:
            return self.info

    async def orden(self, cmd, valor=None):
        await self._en_hilo(self._orden(cmd, valor), 4)

    async def _iniciar(self):
        if DEMO:
            self.ok = True
            self._caratula_demo()
            return
        try:
            try:
                from winrt.windows.media import control as mc
                from winrt.windows.storage import streams as st
            except ImportError:
                from winsdk.windows.media import control as mc
                from winsdk.windows.storage import streams as st
            self.mods = (mc, st)
            self.gestor = await mc.GlobalSystemMediaTransportControlsSessionManager.request_async()
            self.ok = True
            log.info("Reproductor: conectado a los controles multimedia de Windows")
        except Exception as e:
            log.warning("Reproductor: sin info de canciones (%s). Los botones usaran teclas multimedia.", e)

    def _elegir_sesion(self):
        try:
            sesiones = list(self.gestor.get_sessions())
        except Exception:
            sesiones = []
        if not sesiones:
            return None
        pref = (CFG["reproductor"].get("app_preferida") or "").lower()

        def suena(s):
            try:
                return int(s.get_playback_info().playback_status) == 4
            except Exception:
                return False

        def es_pref(s):
            return bool(pref) and pref in (s.source_app_user_model_id or "").lower()

        sonando = [s for s in sesiones if suena(s)]
        for grupo in (
            [s for s in sonando if es_pref(s)], sonando,
            [s for s in sesiones if es_pref(s)],
        ):
            if grupo:
                return grupo[0]
        try:
            return self.gestor.get_current_session() or sesiones[0]
        except Exception:
            return sesiones[0]

    async def _leer_caratula(self, ref):
        if ref is None:
            return None
        _, st = self.mods
        flujo = await ref.open_read_async()
        try:
            tam = int(flujo.size)
            if tam <= 0 or tam > 8_000_000:
                return None
            buf = st.Buffer(tam)
            await flujo.read_async(buf, tam, st.InputStreamOptions.READ_AHEAD)
            try:
                datos = bytes(buf)
            except Exception:
                lector = st.DataReader.from_buffer(buf)
                arr = bytearray(buf.length)
                lector.read_bytes(arr)
                datos = bytes(arr)
            tipo = "image/png" if datos[:4] == b"\x89PNG" else "image/jpeg"
            return datos, tipo
        finally:
            try:
                flujo.close()
            except Exception:
                pass

    async def _leer(self):
        if DEMO:
            return self._leer_demo()
        if not self.ok:
            return None
        s = self._elegir_sesion()
        if s is None:
            self.info = None
            return None
        try:
            props = await s.try_get_media_properties_async()
            pb = s.get_playback_info()
            tl = s.get_timeline_properties()
            sonando = int(pb.playback_status) == 4
            dur = max(0.0, _segundos(tl.end_time) - _segundos(tl.start_time))
            pos = _segundos(tl.position)
            if sonando and dur > 0:
                try:
                    lu = tl.last_updated_time
                    if lu.tzinfo is None:
                        lu = lu.replace(tzinfo=timezone.utc)
                    extra = (datetime.now(timezone.utc) - lu).total_seconds()
                    if 0 < extra < dur:
                        pos += extra
                except Exception:
                    pass
            pos = min(max(pos, 0.0), dur) if dur else 0.0
            clave = (props.title, props.artist, props.album_title)
            if clave != self.car_clave:
                self.car_clave = clave
                self.car_reintentos = 4   # Spotify a veces manda la caratula con retraso
            if self.car_reintentos > 0:
                self.car_reintentos -= 1
                try:
                    c = await self._leer_caratula(props.thumbnail)
                except Exception as e:
                    log.debug("caratula: %s", e)
                    c = None
                h = hashlib.md5(c[0]).hexdigest() if c else None
                if h != self.car_hash:
                    self.car_hash, self.caratula = h, c
                    self.car_ver += 1
            self.info = {
                "titulo": props.title or "", "artista": props.artist or "",
                "album": props.album_title or "",
                "app": _nombre_reproductor(s.source_app_user_model_id),
                "sonando": sonando, "pos": round(pos, 2), "dur": round(dur, 2),
                "caratula": f"/caratula?v={self.car_ver}" if self.caratula else None,
            }
        except Exception as e:
            log.debug("reproductor: %s", e)
        return self.info

    async def _orden(self, cmd, valor=None):
        if DEMO:
            if cmd == "toggle":
                self._leer_demo()
                self._d_play = not self._d_play
            elif cmd in ("next", "prev"):
                self._d_i = (self._d_i + (1 if cmd == "next" else -1)) % len(self._d_pistas)
                self._d_pos = 0.0
                self._d_t = time.time()
                self._caratula_demo()
            elif cmd == "seek":
                self._d_pos, self._d_t = float(valor or 0), time.time()
            return
        teclas = {"toggle": "play", "next": "siguiente", "prev": "anterior"}
        s = self._elegir_sesion() if self.ok else None
        if s is None:
            if cmd in teclas:
                await asyncio.get_running_loop().run_in_executor(None, pulsar_teclas, teclas[cmd])
            return
        if cmd == "toggle":
            await s.try_toggle_play_pause_async()
        elif cmd == "next":
            await s.try_skip_next_async()
        elif cmd == "prev":
            await s.try_skip_previous_async()
        elif cmd == "seek":
            await s.try_change_playback_position_async(int(float(valor) * 10_000_000))

    # ---- demo
    def _leer_demo(self):
        t, a, al, d = self._d_pistas[self._d_i]
        ahora = time.time()
        if self._d_play:
            self._d_pos += ahora - self._d_t
        self._d_t = ahora
        if self._d_pos >= d:
            self._d_i = (self._d_i + 1) % len(self._d_pistas)
            self._d_pos = 0.0
            self._caratula_demo()
            return self._leer_demo()
        self.info = {"titulo": t, "artista": a, "album": al, "app": "Spotify",
                     "sonando": self._d_play, "pos": round(self._d_pos, 2), "dur": d,
                     "caratula": f"/caratula?v={self.car_ver}"}
        return self.info

    def _caratula_demo(self):
        paletas = [((40, 44, 92), (196, 92, 120)), ((22, 22, 24), (210, 210, 214)),
                   ((18, 52, 60), (228, 160, 90))]
        c1, c2 = paletas[self._d_i % len(paletas)]
        n = 240

        def pixel(x, y):
            t = (x + y) / (2 * n)
            r = math.hypot(x - n * 0.62, y - n * 0.4) / n
            k = max(0.0, 1 - r * 2.2) * 0.35
            return tuple(min(255, int(c1[i] + (c2[i] - c1[i]) * t + 255 * k)) for i in range(3))

        self.caratula = (png(n, n, pixel), "image/png")
        self.car_ver += 1


# ------------------------------------------------------- salidas de audio
_IPOLICY = None


def _politica_audio():
    """Interfaz (no documentada, pero estable desde Windows 7) para cambiar la salida por defecto."""
    global _IPOLICY
    from comtypes import CLSCTX_ALL, GUID, HRESULT, STDMETHOD, CoCreateInstance, IUnknown
    from ctypes import c_int, c_void_p, c_wchar_p
    if _IPOLICY is None:
        relleno = ["GetMixFormat", "GetDeviceFormat", "ResetDeviceFormat", "SetDeviceFormat",
                   "GetProcessingPeriod", "SetProcessingPeriod", "GetShareMode", "SetShareMode",
                   "GetPropertyValue", "SetPropertyValue"]

        class IPolicyConfig(IUnknown):
            _iid_ = GUID("{f8679f50-850a-41cf-9c72-430f290290c8}")
            _methods_ = [STDMETHOD(HRESULT, n, [c_wchar_p, c_void_p, c_void_p]) for n in relleno] + [
                STDMETHOD(HRESULT, "SetDefaultEndpoint", [c_wchar_p, c_int]),
                STDMETHOD(HRESULT, "SetEndpointVisibility", [c_wchar_p, c_int])]
        _IPOLICY = IPolicyConfig
    return CoCreateInstance(GUID("{870af99c-171d-4f9e-af0d-e63df40c2bc9}"), _IPOLICY, CLSCTX_ALL)


GENERICOS = {"altavoces", "auriculares", "speakers", "headphones", "headset", "cascos",
             "auriculares con micrófono", "auriculares con microfono", "salida", "output"}


def _nombre_salida(completo, alias):
    for clave, nombre in alias.items():
        if clave.lower() in completo.lower():
            return nombre, ""
    if " (" in completo and completo.endswith(")"):
        x, y = completo.split(" (", 1)
        y = y[:-1]
    else:
        x, y = completo, ""
    y = y.replace("(R)", "").replace("(TM)", "").replace("  ", " ").strip()
    if y and x.strip().lower() in GENERICOS:
        return y, x.strip()
    return x.strip(), y


def _icono_salida(completo):
    b = completo.lower()
    if any(k in b for k in ("auric", "headphone", "buds", "headset", "cascos", "airpods", "hands-free")):
        return "headphones"
    if any(k in b for k in ("nvidia", "hdmi", "displayport", "monitor", "display audio", "amd high definition")):
        return "monitor"
    return "speaker"


# ------------------------------------------------------- mezclador (pycaw)
class Mezclador:
    MASTER = "__general__"

    def __init__(self):
        self.ok = False
        self.mic_ok = False
        self.hilo = ThreadPoolExecutor(1, initializer=self._init_com)
        self.cache = {}
        self.ep_cache = {}
        self.nombres = {}
        self.pendiente = {}
        self.vaciando = False
        self.demo = {self.MASTER: [0.62, False], "spotify.exe": [0.48, False],
                     "discord.exe": [0.8, False], "chrome.exe": [0.35, True],
                     "cs2.exe": [1.0, False]}
        self.demo_mic = False
        self.demo_salidas = [("{a}", "Altavoces (Realtek(R) Audio)"),
                             ("{b}", "Auriculares (OnePlus Buds Pro 3)"),
                             ("{c}", "LG ULTRAGEAR (NVIDIA High Definition Audio)"),
                             ("{d}", "Auriculares con micrófono (OnePlus Buds Pro 3 Hands-Free)")]
        self.demo_salida = "{a}"

    def _init_com(self):
        if DEMO:
            return
        try:
            import comtypes
            comtypes.CoInitializeEx(comtypes.COINIT_MULTITHREADED)
        except Exception:
            pass

    async def _en_hilo(self, fn, *a):
        return await asyncio.wait_for(asyncio.get_running_loop().run_in_executor(self.hilo, fn, *a), 6)

    async def iniciar(self):
        if DEMO:
            self.ok = self.mic_ok = True
            return
        try:
            await self._en_hilo(self._probar)
            self.ok = True
            log.info("Mezclador: listo")
        except Exception as e:
            log.warning("Mezclador: no disponible (%s). Instala pycaw con iniciar.bat", e)
        try:
            self.mic_ok = (await self._en_hilo(self._mic_get)) is not None
        except Exception:
            self.mic_ok = False

    # --- todo lo de abajo se ejecuta en el hilo COM
    # OJO: nunca usar ctypes.cast() con objetos COM. Crea dos "dueños" del mismo objeto y Windows
    # lo libera dos veces: el programa se caia cada ~13 min con "access violation" por eso.
    def _volumen(self, flujo):
        """Control de volumen del dispositivo por defecto (0 = salida, 1 = microfono), reutilizado."""
        from comtypes import CLSCTX_ALL
        from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
        en = AudioUtilities.GetDeviceEnumerator()
        try:
            dev = en.GetDefaultAudioEndpoint(flujo, 1)
        except Exception:
            return None   # p. ej. no hay microfono
        did = dev.GetId()
        guardado = self.ep_cache.get(flujo)
        if guardado and guardado[0] == did:
            return guardado[1]
        iface = dev.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        ev = iface.QueryInterface(IAudioEndpointVolume)
        self.ep_cache[flujo] = (did, ev)
        return ev

    def _recoger_basura(self):
        """Limpia la memoria aqui, en el hilo de audio, y no en cualquier otro hilo al azar."""
        import gc
        gc.collect()

    def _probar(self):
        self._volumen(0).GetMasterVolumeLevelScalar()

    def _mic_get(self):
        ev = self._volumen(1)
        return None if ev is None else bool(ev.GetMute())

    def _mic_set(self, silenciar):
        from pycaw.pycaw import AudioUtilities
        self._volumen(1).SetMute(int(silenciar), None)

    def _foto(self):
        from pycaw.pycaw import AudioUtilities
        cfg = CFG["mezclador"]
        ocultar = {x.lower() for x in cfg.get("ocultar", [])}
        nombres = {**NOMBRES_APPS, **{k.lower(): v for k, v in cfg.get("nombres", {}).items()}}
        ev = self._volumen(0)
        canales = [{"id": self.MASTER, "nombre": "General",
                    "vol": round(ev.GetMasterVolumeLevelScalar(), 3), "mute": bool(ev.GetMute())}]
        apps, cache = {}, {}
        for s in AudioUtilities.GetAllSessions():
            try:
                if s.Process is None or getattr(s, "State", 1) == 2:
                    continue
                nombre = s.Process.name().lower()
            except Exception:
                continue
            if nombre in ocultar:
                continue
            cache.setdefault(nombre, []).append(s)
            if nombre not in apps:
                sv = s.SimpleAudioVolume
                apps[nombre] = {"id": nombre,
                                "nombre": nombres.get(nombre, nombre[:-4].capitalize() if nombre.endswith(".exe") else nombre),
                                "vol": round(sv.GetMasterVolume(), 3), "mute": bool(sv.GetMute())}
        self.cache = cache
        orden = [x.lower() for x in cfg.get("orden", [])]
        clave = lambda a: (orden.index(a["id"]) if a["id"] in orden else len(orden), a["nombre"].lower())
        canales += sorted(apps.values(), key=clave)
        return canales

    def _aplicar(self, cambios):
        from pycaw.pycaw import AudioUtilities
        for cid, (vol, mute) in cambios.items():
            if cid == self.MASTER:
                ev = self._volumen(0)
                if vol is not None:
                    ev.SetMasterVolumeLevelScalar(float(vol), None)
                if mute is not None:
                    ev.SetMute(int(mute), None)
                continue
            sesiones = self.cache.get(cid)
            if not sesiones:
                self._foto()
                sesiones = self.cache.get(cid, [])
            for s in sesiones:
                try:
                    sv = s.SimpleAudioVolume
                    if vol is not None:
                        sv.SetMasterVolume(float(vol), None)
                    if mute is not None:
                        sv.SetMute(int(mute), None)
                except Exception:
                    pass

    def _salidas(self):
        from pycaw.pycaw import AudioUtilities
        en = AudioUtilities.GetDeviceEnumerator()
        try:
            por_defecto = en.GetDefaultAudioEndpoint(0, 1).GetId()
        except Exception:
            por_defecto = None
        col = en.EnumAudioEndpoints(0, 1)   # salida, solo activas
        lista = []
        for i in range(col.GetCount()):
            d = col.Item(i)
            did = d.GetId()
            if did not in self.nombres:   # el nombre se lee una sola vez por dispositivo
                try:
                    self.nombres[did] = AudioUtilities.CreateDevice(d).FriendlyName or did
                except Exception:
                    self.nombres[did] = did
            lista.append((did, self.nombres[did]))
        return lista, por_defecto

    def _poner_salida(self, did):
        politica = _politica_audio()
        for rol in (0, 1, 2):   # consola, multimedia y comunicaciones
            politica.SetDefaultEndpoint(did, rol)

    # --- API asincrona
    async def salidas(self):
        cfg = CFG["salidas"]
        ocultar = [x.lower() for x in cfg.get("ocultar", [])]
        if DEMO:
            lista, defecto = self.demo_salidas, self.demo_salida
        elif not self.ok:
            return []
        else:
            try:
                lista, defecto = await self._en_hilo(self._salidas)
            except Exception as e:
                log.debug("salidas: %s", e)
                return []
        res = []
        for did, fn in lista:
            if any(o in fn.lower() for o in ocultar):
                continue
            nombre, sub = _nombre_salida(fn, cfg.get("nombres", {}))
            res.append({"id": did, "nombre": nombre, "sub": sub, "completo": fn,
                        "icono": _icono_salida(fn), "activa": did == defecto})
        return res

    async def poner_salida(self, did):
        if DEMO:
            self.demo_salida = did
            return
        await self._en_hilo(self._poner_salida, did)

    async def foto(self):
        self.vueltas = getattr(self, "vueltas", 0) + 1
        if not DEMO and self.ok and self.vueltas % 30 == 0:
            try:
                await self._en_hilo(self._recoger_basura)
            except Exception:
                pass
        if DEMO:
            nombres = {**NOMBRES_APPS, "cs2.exe": "Counter-Strike 2"}
            return [{"id": k, "nombre": "General" if k == self.MASTER else nombres.get(k, k),
                     "vol": v[0], "mute": v[1]} for k, v in self.demo.items()]
        if not self.ok:
            return []
        try:
            return await self._en_hilo(self._foto)
        except Exception as e:
            log.debug("mezclador: %s", e)
            return []

    async def cambiar(self, cid, vol=None, mute=None):
        if DEMO:
            if cid in self.demo:
                if vol is not None:
                    self.demo[cid][0] = round(float(vol), 3)
                if mute is not None:
                    self.demo[cid][1] = bool(mute)
            return
        if not self.ok:
            return
        v0, m0 = self.pendiente.get(cid, (None, None))
        self.pendiente[cid] = (vol if vol is not None else v0, mute if mute is not None else m0)
        if not self.vaciando:   # agrupa los movimientos rapidos del deslizador
            self.vaciando = True
            try:
                while self.pendiente:
                    lote, self.pendiente = self.pendiente, {}
                    await self._en_hilo(self._aplicar, lote)
            except Exception as e:
                log.debug("volumen: %s", e)
            finally:
                self.vaciando = False

    async def mic(self):
        if DEMO:
            return self.demo_mic
        if not self.mic_ok:
            return None
        try:
            return await self._en_hilo(self._mic_get)
        except Exception:
            return None

    async def alternar_mic(self):
        if DEMO:
            self.demo_mic = not self.demo_mic
            return
        actual = await self.mic()
        if actual is not None:
            await self._en_hilo(self._mic_set, not actual)


# ------------------------------------------------------------ rendimiento
class Rendimiento:
    def __init__(self):
        self.gpu = None
        self.nvsmi = None
        try:
            import psutil
            self.psutil = psutil
            psutil.cpu_percent(None)
        except ImportError:
            self.psutil = None
            log.warning("Rendimiento: falta psutil")
        if not DEMO:
            cands = [shutil.which("nvidia-smi"), r"C:\Windows\System32\nvidia-smi.exe",
                     r"C:\Program Files\NVIDIA Corporation\NVSMI\nvidia-smi.exe"]
            self.nvsmi = next((c for c in cands if c and Path(c).exists()), None)
            if self.nvsmi:
                threading.Thread(target=self._bucle_gpu, daemon=True).start()
                log.info("Rendimiento: GPU NVIDIA detectada")

    def _bucle_gpu(self):
        q = "utilization.gpu,temperature.gpu,memory.used,memory.total"
        while True:
            code, out = ejecutar([self.nvsmi, f"--query-gpu={q}", "--format=csv,noheader,nounits"])
            try:
                u, t, mu, mt = [float(x) for x in out.strip().splitlines()[0].split(",")]
                self.gpu = {"uso": u, "temp": t, "vram": mu / 1024, "vram_total": mt / 1024}
            except Exception:
                self.gpu = None
            time.sleep(2)

    def leer(self):
        d = {}
        if self.psutil:
            vm = self.psutil.virtual_memory()
            d.update(cpu=self.psutil.cpu_percent(None), ram=vm.percent,
                     ram_usada=round(vm.used / 2**30, 1), ram_total=round(vm.total / 2**30, 1))
        if DEMO:
            fase = time.time() / 9
            d["gpu"] = {"uso": round(55 + 30 * math.sin(fase) + random.uniform(-4, 4)),
                        "temp": round(63 + 6 * math.sin(fase / 2)), "vram": 6.3, "vram_total": 12.0}
        elif self.gpu:
            d["gpu"] = self.gpu
        return d


# ------------------------------------------------------ apps e iconos del PC
PS_ICONOS = r'''
$ErrorActionPreference = "Continue"
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public static class MiDeckIco {
  [StructLayout(LayoutKind.Sequential)] public struct SIZE { public int cx; public int cy; }
  [ComImport, Guid("bcc18b79-ba16-442f-80c4-8a59c30c463b"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
  public interface IShellItemImageFactory { [PreserveSig] int GetImage(SIZE size, int flags, out IntPtr phbm); }
  [DllImport("shell32.dll", CharSet = CharSet.Unicode, PreserveSig = false)]
  static extern void SHCreateItemFromParsingName(string path, IntPtr pbc, [MarshalAs(UnmanagedType.LPStruct)] Guid riid, [MarshalAs(UnmanagedType.Interface)] out IShellItemImageFactory ppv);
  [DllImport("gdi32.dll")] static extern bool DeleteObject(IntPtr h);
  public static void Save(string parsing, string outPng, int px) {
    IShellItemImageFactory f;
    SHCreateItemFromParsingName(parsing, IntPtr.Zero, typeof(IShellItemImageFactory).GUID, out f);
    SIZE s; s.cx = px; s.cy = px;
    IntPtr hb;
    int hr = f.GetImage(s, 0, out hb);
    if (hr != 0) throw new Exception("GetImage " + hr);
    try {
      using (Bitmap bmp = Image.FromHbitmap(hb)) {
        Rectangle r = new Rectangle(0, 0, bmp.Width, bmp.Height);
        BitmapData d = bmp.LockBits(r, ImageLockMode.ReadOnly, bmp.PixelFormat);
        try {
          bool alfa = false;
          if (Image.GetPixelFormatSize(bmp.PixelFormat) == 32) {
            byte[] fila = new byte[d.Width * 4];
            for (int y = 0; y < d.Height && !alfa; y++) {
              Marshal.Copy(new IntPtr(d.Scan0.ToInt64() + (long)y * d.Stride), fila, 0, fila.Length);
              for (int i = 3; i < fila.Length; i += 4) { if (fila[i] != 0) { alfa = true; break; } }
            }
          }
          if (alfa) {
            using (Bitmap argb = new Bitmap(d.Width, d.Height, d.Stride, PixelFormat.Format32bppArgb, d.Scan0)) {
              argb.Save(outPng, ImageFormat.Png);
            }
          } else {
            bmp.UnlockBits(d); d = null;
            bmp.Save(outPng, ImageFormat.Png);
          }
        } finally { if (d != null) bmp.UnlockBits(d); }
      }
    } finally { DeleteObject(hb); }
  }
}
"@
$dir = $env:MD_DIR
Get-Content -Encoding UTF8 -LiteralPath (Join-Path $dir "_lista.txt") | ForEach-Object {
  $p = $_ -split "`t", 2
  if ($p.Count -eq 2) {
    try { [MiDeckIco]::Save($p[1], (Join-Path $dir ($p[0] + ".png")), 64) } catch { }
  }
}
'''

RUIDO_APPS = ("uninstall", "desinstal", "readme", "léame", "leame", "release notes", "documentation")


class Iconos:
    """Lista de apps del menu Inicio (incluidas las de Microsoft Store) y sus iconos."""

    def __init__(self):
        self.dir = BASE / "iconos"
        self.apps = []
        self.listo = False

    def iniciar(self, avisar):
        threading.Thread(target=self._trabajo, args=(avisar,), daemon=True).start()

    def _trabajo(self, avisar):
        if DEMO:
            self.apps = [{"nombre": n, "id": n, "h": ""} for n in
                         ("Discord", "Google Chrome", "League of Legends", "OBS Studio", "Spotify",
                          "Steam", "WhatsApp", "Xbox")]
            self.listo = True
            avisar()
            return
        try:
            self.dir.mkdir(exist_ok=True)
            salida = self.dir / "_apps.json"
            env = {**os.environ, "MD_OUT": str(salida), "MD_DIR": str(self.dir)}
            ejecutar(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command",
                      "Get-StartApps | Select-Object Name,AppID | ConvertTo-Json -Compress | "
                      "Set-Content -Encoding UTF8 -LiteralPath $env:MD_OUT"], timeout=90, env=env)
            datos = json.loads(salida.read_text(encoding="utf-8-sig"))
            if isinstance(datos, dict):
                datos = [datos]
            apps, vistos = [], set()
            for a in datos:
                nombre, aid = (a.get("Name") or "").strip(), (a.get("AppID") or "").strip()
                if not nombre or not aid or aid in vistos:
                    continue
                bajo = aid.lower()
                if bajo.startswith("http") or bajo.endswith((".chm", ".txt", ".html", ".htm", ".url", ".pdf", ".rtf")):
                    continue
                if any(r in nombre.lower() for r in RUIDO_APPS):
                    continue
                vistos.add(aid)
                apps.append({"nombre": nombre, "id": aid, "h": hashlib.md5(aid.encode("utf-8")).hexdigest()[:12]})
            apps.sort(key=lambda a: a["nombre"].lower())
            self.apps, self.listo = apps, True
            log.info("Apps del PC: %d encontradas", len(apps))
            avisar()
            faltan = [a for a in apps if not (self.dir / f"{a['h']}.png").exists()]
            if faltan:
                ps1 = self.dir / "_extraer.ps1"
                ps1.write_text(PS_ICONOS, encoding="utf-8-sig")
                error = ""
                for i in range(0, len(faltan), 40):   # por tandas: un icono raro no tumba a los demas
                    tanda = faltan[i:i + 40]
                    (self.dir / "_lista.txt").write_text(
                        "\n".join(f"{a['h']}\tshell:AppsFolder\\{a['id']}" for a in tanda), encoding="utf-8")
                    code, out = ejecutar(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps1)],
                                         timeout=120, env=env)
                    if code != 0 and out.strip():
                        error = out.strip()[:300]
                    avisar()
                hechos = sum(1 for a in faltan if (self.dir / f"{a['h']}.png").exists())
                log.info("Iconos extraidos: %d de %d", hechos, len(faltan))
                if hechos < len(faltan) and error:
                    log.warning("Iconos: %s", error)
        except Exception as e:
            self.listo = True
            log.warning("No pude leer las apps del PC: %s", e)
            avisar()

    def buscar(self, spec):
        if not spec:
            return None
        s = str(spec).lower()
        for a in self.apps:
            if a["id"].lower() == s or a["nombre"].lower() == s:
                return a
        return None

    def url(self, spec):
        a = self.buscar(spec)
        if not a or not a["h"]:
            return None
        f = self.dir / f"{a['h']}.png"
        return f"/iconos/{a['h']}.png?v={int(f.stat().st_mtime)}" if f.exists() else None

    def lista(self):
        return [{"nombre": a["nombre"], "id": a["id"], "img": self.url(a["id"])} for a in self.apps]


# ------------------------------------------------------------- el tiempo
TIEMPO_WMO = {0: ("Despejado", "sun"), 1: ("Casi despejado", "sun"), 2: ("Algo nublado", "cloud-sun"),
              3: ("Nublado", "cloud"), 45: ("Niebla", "fog"), 48: ("Niebla", "fog"),
              51: ("Llovizna", "drizzle"), 53: ("Llovizna", "drizzle"), 55: ("Llovizna", "drizzle"),
              56: ("Llovizna helada", "drizzle"), 57: ("Llovizna helada", "drizzle"),
              61: ("Lluvia débil", "rain"), 63: ("Lluvia", "rain"), 65: ("Lluvia fuerte", "rain"),
              66: ("Lluvia helada", "rain"), 67: ("Lluvia helada", "rain"),
              71: ("Nieve débil", "snow"), 73: ("Nieve", "snow"), 75: ("Nieve fuerte", "snow"), 77: ("Nieve", "snow"),
              80: ("Chubascos", "rain"), 81: ("Chubascos", "rain"), 82: ("Chubascos fuertes", "rain"),
              85: ("Chubascos de nieve", "snow"), 86: ("Chubascos de nieve", "snow"),
              95: ("Tormenta", "storm"), 96: ("Tormenta con granizo", "storm"), 99: ("Tormenta con granizo", "storm")}


def leer_json(url, timeout=12):
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": f"MiDeck/{VERSION}"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


class Tiempo(threading.Thread):
    """El tiempo de tu ciudad con Open-Meteo (gratis, sin cuenta). Se actualiza cada 15 min."""

    def __init__(self, avisar):
        super().__init__(daemon=True)
        self.avisar = avisar
        self.datos = None
        self.lugar = None      # (ciudad, lat, lon)
        self.despertar = threading.Event()

    def run(self):
        while True:
            try:
                self.actualizar()
            except Exception as e:
                log.warning("El tiempo: no se pudo actualizar (%s)", e)
            self.despertar.wait(15 * 60)
            self.despertar.clear()

    def actualizar(self):
        import urllib.parse
        ciudad = (CFG["tiempo"].get("ciudad") or "").strip()
        if not ciudad:
            self.datos = None
            return
        if DEMO:
            self.datos = {"ciudad": ciudad, "temp": 14, "codigo": 2, "texto": "Algo nublado", "icono": "cloud-sun",
                          "dia": True, "max": 17, "min": 6, "lluvia": 10}
            self.avisar()
            return
        if not self.lugar or self.lugar[0] != ciudad:
            g = leer_json("https://geocoding-api.open-meteo.com/v1/search?count=1&language=es&name="
                          + urllib.parse.quote(ciudad))
            if not g.get("results"):
                log.warning("El tiempo: no encuentro la ciudad '%s'", ciudad)
                self.datos = None
                return
            r0 = g["results"][0]
            self.lugar = (ciudad, r0["latitude"], r0["longitude"])
            log.info("El tiempo: %s (%s)", r0.get("name"), r0.get("admin1", ""))
        _, lat, lon = self.lugar
        d = leer_json(f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
                      "&current=temperature_2m,weather_code,is_day"
                      "&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max"
                      "&timezone=auto&forecast_days=1")
        cod = int(d["current"]["weather_code"])
        texto, icono = TIEMPO_WMO.get(cod, ("", "cloud"))
        dia = bool(d["current"].get("is_day", 1))
        if not dia and icono == "sun":
            icono = "moon"
        elif not dia and icono == "cloud-sun":
            icono = "cloud-moon"
        self.datos = {"ciudad": ciudad, "temp": round(d["current"]["temperature_2m"]), "codigo": cod,
                      "texto": texto, "icono": icono, "dia": dia,
                      "max": round(d["daily"]["temperature_2m_max"][0]), "min": round(d["daily"]["temperature_2m_min"][0]),
                      "lluvia": (d["daily"].get("precipitation_probability_max") or [None])[0]}
        self.avisar()


# ------------------------------------------------------------- agenda (iCal)
_DIAS_ICS = {"MO": 0, "TU": 1, "WE": 2, "TH": 3, "FR": 4, "SA": 5, "SU": 6}


def _ics_fecha(params, valor):
    """Devuelve (datetime local sin zona, es_todo_el_dia)."""
    from datetime import datetime as dt_
    v = valor.strip()
    if params.get("VALUE") == "DATE" or len(v) == 8:
        return dt_(int(v[:4]), int(v[4:6]), int(v[6:8])), True
    d = dt_.strptime(v[:15], "%Y%m%dT%H%M%S")
    if v.endswith("Z"):
        return d.replace(tzinfo=timezone.utc).astimezone().replace(tzinfo=None), False
    if "TZID" in params:
        try:
            from zoneinfo import ZoneInfo
            return d.replace(tzinfo=ZoneInfo(params["TZID"])).astimezone().replace(tzinfo=None), False
        except Exception:
            pass   # sin base de zonas horarias: se toma como hora local
    return d, False


def _ics_eventos(texto):
    lineas = []
    for l in texto.replace("\r\n", "\n").split("\n"):
        if l[:1] in (" ", "\t") and lineas:
            lineas[-1] += l[1:]
        else:
            lineas.append(l)
    eventos, ev, dentro = [], None, 0
    for l in lineas:
        if l == "BEGIN:VEVENT":
            ev, dentro = {}, 0
        elif l == "END:VEVENT":
            if ev is not None:
                eventos.append(ev)
            ev = None
        elif ev is not None and l.startswith("BEGIN:"):
            dentro += 1
        elif ev is not None and l.startswith("END:"):
            dentro -= 1
        elif ev is not None and dentro == 0 and ":" in l:
            k, v = l.split(":", 1)
            nombre, *ps = k.split(";")
            params = dict(p.split("=", 1) for p in ps if "=" in p)
            ev.setdefault(nombre.upper(), []).append((params, v))
    return eventos


def _sumar_meses(d, meses):
    import calendar
    m = d.month - 1 + meses
    a, m = d.year + m // 12, m % 12 + 1
    if d.day > calendar.monthrange(a, m)[1]:
        return None
    return d.replace(year=a, month=m)


def _repeticiones(inicio, regla, desde, hasta):
    from datetime import timedelta
    r = dict(x.split("=", 1) for x in regla.split(";") if "=" in x)
    freq, intervalo = r.get("FREQ"), max(1, int(r.get("INTERVAL", "1")))
    cuenta = int(r["COUNT"]) if "COUNT" in r else None
    hasta_regla = _ics_fecha({}, r["UNTIL"])[0] if "UNTIL" in r else None
    if hasta_regla and len(r["UNTIL"]) == 8:
        hasta_regla = hasta_regla.replace(hour=23, minute=59, second=59)
    fin = min(hasta, hasta_regla) if hasta_regla else hasta
    salida, n = [], 0
    if freq == "WEEKLY" and r.get("BYDAY"):
        dias = sorted({_DIAS_ICS[x[-2:]] for x in r["BYDAY"].split(",") if x[-2:] in _DIAS_ICS})
        semana = inicio - timedelta(days=inicio.weekday())
        for k in range(0, 3000):
            base = semana + timedelta(weeks=k * intervalo)
            if base > fin:
                break
            for wd in dias:
                f = base + timedelta(days=wd)
                if f < inicio:
                    continue
                if f > fin:
                    return salida
                n += 1
                if cuenta and n > cuenta:
                    return salida
                if f >= desde:
                    salida.append(f)
        return salida
    for i in range(0, 20000):
        if freq == "DAILY":
            f = inicio + timedelta(days=i * intervalo)
        elif freq == "WEEKLY":
            f = inicio + timedelta(weeks=i * intervalo)
        elif freq == "MONTHLY":
            f = _sumar_meses(inicio, i * intervalo)
        elif freq == "YEARLY":
            f = _sumar_meses(inicio, 12 * i * intervalo)
        else:
            return [inicio] if desde <= inicio <= fin else []
        if f is None:
            continue
        if f > fin:
            break
        n += 1
        if cuenta and n > cuenta:
            break
        if f >= desde:
            salida.append(f)
    return salida


def agenda_desde_ics(textos, ahora, dias=2):
    """Eventos desde ahora hasta el final de 'dias' dias (hoy cuenta como 1)."""
    from datetime import timedelta
    desde = ahora.replace(hour=0, minute=0, second=0, microsecond=0)
    hasta = desde + timedelta(days=dias) - timedelta(seconds=1)
    ocurrencias, cambiados = [], {}
    todos = []
    for t in textos:
        todos += _ics_eventos(t)
    for ev in todos:   # instancias modificadas de eventos que se repiten
        if "RECURRENCE-ID" in ev and "UID" in ev:
            cambiados.setdefault(ev["UID"][0][1], set()).add(_ics_fecha(*ev["RECURRENCE-ID"][0])[0])
    for ev in todos:
        try:
            if "DTSTART" not in ev or (ev.get("STATUS", [({}, "")])[0][1].upper() == "CANCELLED"):
                continue
            ini, todo_dia = _ics_fecha(*ev["DTSTART"][0])
            if "DTEND" in ev:
                fin = _ics_fecha(*ev["DTEND"][0])[0]
            elif "DURATION" in ev:
                import re
                m = re.match(r"P(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", ev["DURATION"][0][1])
                w, d_, h, mi, s = [int(x or 0) for x in m.groups()] if m else (0, 0, 0, 0, 0)
                fin = ini + timedelta(weeks=w, days=d_, hours=h, minutes=mi, seconds=s)
            else:
                fin = ini + (timedelta(days=1) if todo_dia else timedelta(0))
            dur = fin - ini
            titulo = ev.get("SUMMARY", [({}, "(sin título)")])[0][1]
            titulo = titulo.replace(r"\,", ",").replace(r"\;", ";").replace(r"\n", " ").replace("\\\\", "\\")
            uid = ev.get("UID", [({}, "")])[0][1]
            if "RRULE" in ev and "RECURRENCE-ID" not in ev:
                excluir = set(cambiados.get(uid, set()))
                for p, v in ev.get("EXDATE", []):
                    for x in v.split(","):
                        try:
                            excluir.add(_ics_fecha(p, x)[0])
                        except Exception:
                            pass
                inicios = [f for f in _repeticiones(ini, ev["RRULE"][0][1], desde - dur, hasta) if f not in excluir]
            else:
                inicios = [ini]
            for f in inicios:
                if f + dur > ahora and f <= hasta and (f + dur > desde):
                    ocurrencias.append({"titulo": titulo, "inicio": f.isoformat(timespec="minutes"),
                                        "fin": (f + dur).isoformat(timespec="minutes"), "todo_dia": todo_dia})
        except Exception as e:
            log.debug("agenda: evento ignorado (%s)", e)
    ocurrencias.sort(key=lambda o: (o["inicio"][:10], not o["todo_dia"], o["inicio"]))
    return ocurrencias[:60]


class Agenda(threading.Thread):
    """Lee tus calendarios de Google por su dirección secreta iCal. Se actualiza cada 10 min."""

    def __init__(self, avisar):
        super().__init__(daemon=True)
        self.avisar = avisar
        self.eventos = []
        self.configurado = False
        self.despertar = threading.Event()
        self.ultimo_dia = None

    def run(self):
        while True:
            try:
                self.actualizar()
            except Exception as e:
                log.warning("Agenda: no se pudo leer el calendario (%s)", e)
            # cada 10 min, o al cambiar de dia
            for _ in range(60):
                if self.despertar.wait(10):
                    break
                if datetime.now().date() != self.ultimo_dia:
                    break
            self.despertar.clear()

    def actualizar(self):
        import urllib.request
        from datetime import datetime as dt_
        enlaces = [u.strip() for u in CFG["calendario"].get("ical", []) if u and u.strip()]
        self.configurado = bool(enlaces) or DEMO
        self.ultimo_dia = dt_.now().date()
        if DEMO and not enlaces:
            hoy = dt_.now().replace(second=0, microsecond=0)
            self.eventos = [
                {"titulo": "Reunión de equipo", "inicio": hoy.replace(hour=8, minute=0).isoformat(timespec="minutes"),
                 "fin": hoy.replace(hour=14, minute=0).isoformat(timespec="minutes"), "todo_dia": False},
                {"titulo": "Cena con amigos", "inicio": hoy.replace(hour=21, minute=30).isoformat(timespec="minutes"),
                 "fin": hoy.replace(hour=23, minute=0).isoformat(timespec="minutes"), "todo_dia": False}]
            self.avisar()
            return
        textos = []
        for u in enlaces:
            u = u.replace("webcal://", "https://")
            req = urllib.request.Request(u, headers={"User-Agent": f"MiDeck/{VERSION}"})
            with urllib.request.urlopen(req, timeout=20) as r:
                textos.append(r.read().decode("utf-8", "replace"))
        dias = int(CFG["calendario"].get("dias", 7) or 7)
        self.eventos = agenda_desde_ics(textos, dt_.now(), dias) if textos else []
        self.avisar()


# ------------------------------------------------------------- avisos de apps
NOMBRES_AVISO = {"whatsapp": "WhatsApp", "discord": "Discord", "telegram": "Telegram", "signal": "Signal",
                 "teams": "Teams", "outlook": "Outlook", "instagram": "Instagram", "messenger": "Messenger"}


class Avisos(threading.Thread):
    """Lee las notificaciones de Windows (la misma lista que ves en el centro de notificaciones)
    y pasa a la tablet las de las apps que elijas."""

    def __init__(self, avisar):
        super().__init__(daemon=True)
        self.avisar = avisar   # avisar(dict)
        self.recientes = []
        self.ultimo = None

    def run(self):
        if DEMO:
            return
        import sqlite3
        ruta = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "Windows" / "Notifications" / "wpndatabase.db"
        if not ruta.exists():
            log.warning("Avisos: no encuentro la lista de notificaciones de Windows")
            return
        uri = "file:" + str(ruta).replace("\\", "/") + "?mode=ro"
        avisado_error = False
        while True:
            try:
                con = sqlite3.connect(uri, uri=True, timeout=3)
                try:
                    if self.ultimo is None:
                        self.ultimo = con.execute("SELECT IFNULL(MAX(Id),0) FROM Notification").fetchone()[0]
                        log.info("Avisos: escuchando notificaciones de Windows")
                    filas = con.execute(
                        "SELECT n.Id, n.Payload, h.PrimaryId FROM Notification n "
                        "JOIN NotificationHandler h ON n.HandlerId = h.RecordId "
                        "WHERE n.Id > ? AND n.Type = 'toast' ORDER BY n.Id", (self.ultimo,)).fetchall()
                finally:
                    con.close()
                avisado_error = False
                for nid, carga, app_id in filas:
                    self.ultimo = max(self.ultimo, nid)
                    self.procesar(carga, app_id or "")
            except Exception as e:
                if not avisado_error:
                    log.warning("Avisos: no puedo leer las notificaciones (%s)", e)
                    avisado_error = True
            time.sleep(2)

    def procesar(self, carga, app_id):
        import xml.etree.ElementTree as ET
        cfg = CFG["avisos"]
        apps = [a.lower() for a in cfg.get("apps", [])]
        bajo = app_id.lower()
        clave = next((a for a in apps if a in bajo), None)
        if not clave:
            return
        if isinstance(carga, (bytes, bytearray)):
            carga = carga.decode("utf-8", "replace")
        textos = []
        try:
            raiz = ET.fromstring(carga)
            textos = [(t.text or "").strip() for t in raiz.iter("text") if (t.text or "").strip()]
        except Exception:
            pass
        if not textos:
            return
        aviso = {"t": "aviso_app", "app": NOMBRES_AVISO.get(clave, clave.capitalize()), "clave": clave,
                 "titulo": textos[0][:80],
                 "texto": (" · ".join(textos[1:])[:240] if cfg.get("mostrar_texto", True) else ""),
                 "hora": time.strftime("%H:%M")}
        self.recientes = (self.recientes + [aviso])[-5:]
        log.info("Aviso de %s", aviso["app"])
        self.avisar(aviso)


# ------------------------------------------------------------- YouTube del PC
PS_URL_YOUTUBE = r'''
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$A = [System.Windows.Automation.AutomationElement]
$cond = New-Object System.Windows.Automation.PropertyCondition($A::ControlTypeProperty, [System.Windows.Automation.ControlType]::Edit)
$procs = Get-Process chrome, msedge, brave, opera, vivaldi, firefox -ErrorAction SilentlyContinue |
  Where-Object { $_.MainWindowHandle -ne 0 -and $_.MainWindowTitle -like '*YouTube*' }
foreach ($p in $procs) {
  try {
    $win = $A::FromHandle($p.MainWindowHandle)
    $edits = $win.FindAll([System.Windows.Automation.TreeScope]::Descendants, $cond)
    foreach ($e in $edits) {
      try {
        $v = $e.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern).Current.Value
        if ($v -match 'youtube\.com/|youtu\.be/') { [Console]::Out.Write($v); exit 0 }
      } catch {}
    }
  } catch {}
}
exit 1
'''


def url_youtube_pc():
    """URL del vídeo de YouTube abierto en el navegador del PC (o None)."""
    import re
    if DEMO:
        return "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    code, out = ejecutar(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", PS_URL_YOUTUBE], timeout=15)
    m = re.search(r"(?:v=|youtu\.be/|/shorts/|/live/)([\w-]{11})", out or "")
    return f"https://www.youtube.com/watch?v={m.group(1)}" if m else None


# ------------------------------------------------------------- compartir
def carpeta_recibidos():
    c = (CFG["compartir"].get("carpeta") or "").strip()
    p = Path(c) if c else Path.home() / "Downloads" / "MiDeck"
    p.mkdir(parents=True, exist_ok=True)
    return p


PARA_TABLET = BASE / "para_tablet"


def nombre_seguro(nombre, carpeta):
    import re
    nombre = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", Path(nombre).name).strip(" .") or "archivo"
    base, ext = os.path.splitext(nombre)
    destino, i = carpeta / nombre, 1
    while destino.exists():
        destino = carpeta / f"{base} ({i}){ext}"
        i += 1
    return destino


def portapapeles_poner(texto):
    if DEMO:
        log.info("[demo] portapapeles: %s", texto[:60])
        return
    env = {**os.environ, "MD_TXT": texto}
    ejecutar(["powershell", "-NoProfile", "-Command", "Set-Clipboard -Value $env:MD_TXT"], timeout=10, env=env)


def portapapeles_leer():
    if DEMO:
        return "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    code, out = ejecutar(["powershell", "-NoProfile", "-Command",
                          "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Get-Clipboard -Raw"], timeout=10)
    return (out or "").strip()


def crear_enviar_a():
    """Añade 'MiDeck (tablet)' al menú 'Enviar a' del botón derecho de Windows."""
    if DEMO or not ES_WINDOWS:
        return
    try:
        lnk = Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "SendTo" / "MiDeck (tablet).lnk"
        if lnk.exists():
            return
        if CONGELADO:
            destino, argumentos = sys.executable, "--enviar"
        else:
            pyw = Path(sys.executable).with_name("pythonw.exe")
            destino = str(pyw if pyw.exists() else Path(sys.executable))
            argumentos = f'"{CODIGO / "servidor.py"}" --enviar'
        ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:MD_LNK);"
              "$s.TargetPath=$env:MD_PYW;$s.Arguments=$env:MD_ARGS;"
              "$s.WorkingDirectory=$env:MD_DIR;$s.IconLocation=$env:MD_ICO;$s.Save()")
        env = {**os.environ, "MD_LNK": str(lnk), "MD_PYW": str(destino), "MD_ARGS": argumentos, "MD_DIR": str(BASE),
               "MD_ICO": (sys.executable + ",0") if CONGELADO else "shell32.dll,43"}
        ejecutar(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps], timeout=20, env=env)
        log.info("Añadido 'MiDeck (tablet)' al menú 'Enviar a' de Windows")
    except Exception as e:
        log.debug("enviar a: %s", e)


def enviar_a_tablet(rutas):
    """Modo --enviar: copia los archivos elegidos con 'Enviar a > MiDeck (tablet)'."""
    PARA_TABLET.mkdir(exist_ok=True)
    for r in rutas:
        p = Path(r)
        if p.is_file():
            shutil.copy2(p, nombre_seguro(p.name, PARA_TABLET))


def lista_para_tablet():
    if not PARA_TABLET.exists():
        return []
    fs = sorted((f for f in PARA_TABLET.iterdir() if f.is_file()), key=lambda f: f.stat().st_mtime, reverse=True)
    import urllib.parse
    return [{"nombre": f.name, "tam": f.stat().st_size, "url": "/para_tablet/" + urllib.parse.quote(f.name)} for f in fs[:20]]


# ------------------------------------------------------------- tablet (adb)
class Tablet(threading.Thread):
    def __init__(self, puerto, hay_panel):
        super().__init__(daemon=True)
        self.puerto = puerto
        self.hay_panel = hay_panel
        self.adb = None
        self.conocidas = set()
        self.revisar = {}   # serie -> (cuando, intentos): comprobar que el panel conecta
        self.usuario_salio = False   # el panel avisa cuando el usuario cambia a otra app de la tablet
        self.brillo_guardado = None
        self.estado_adb = "buscando"
        self.estados = {}   # serie -> estado de adb ('device', 'unauthorized'...)
        self.latido = time.time()

    def serie(self):
        return next(iter(self.conocidas), None)

    def adb_tablet(self, *args, timeout=15):
        s_ = self.serie()
        if DEMO:
            log.info("[demo] tablet: %s", " ".join(args))
            return 0, ""
        if not s_ or not self.adb:
            raise ValueError("la tablet no está conectada")
        return ejecutar_adb([self.adb, "-s", s_] + list(args), timeout=timeout)

    def abrir_app(self, paquete):
        """Abre una app de la tablet; si no está instalada, abre su ficha en Play Store."""
        self.usuario_salio = True
        code, out = self.adb_tablet("shell", "monkey", "-p", paquete, "-c", "android.intent.category.LAUNCHER", "1")
        if "No activities found" in out or "monkey aborted" in out.lower():
            self.adb_tablet("shell", "am", "start", "-a", "android.intent.action.VIEW",
                            "-d", f"'market://details?id={paquete}'")
            raise ValueError("esa app no está instalada en la tablet: te abro la Play Store")

    def abrir_url(self, url, paquete=None):
        self.usuario_salio = True
        url = "'" + url.replace("'", "%27") + "'"   # entre comillas: la tablet no debe interpretar & ? ni espacios
        args = ["shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", url]
        if paquete:
            args += ["-p", paquete]
        code, out = self.adb_tablet(*args)
        if paquete and ("Error" in out or "unable to resolve" in out.lower()):
            self.adb_tablet("shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", url)

    def volver_panel(self):
        s_ = self.serie()
        if s_:
            self.usuario_salio = False
            self.abrir_panel(s_)

    def brillo(self, reposo):
        """En reposo baja el brillo de la tablet; al despertar lo deja como estaba."""
        nivel = CFG["tablet"].get("brillo_reposo")
        if nivel in (None, "", False) or not self.serie():
            return
        if reposo:
            if self.brillo_guardado is None:
                _, modo = self.adb_tablet("shell", "settings", "get", "system", "screen_brightness_mode")
                _, val = self.adb_tablet("shell", "settings", "get", "system", "screen_brightness")
                self.brillo_guardado = (modo.strip() or "1", val.strip() or "128")
            self.adb_tablet("shell", "settings", "put", "system", "screen_brightness_mode", "0")
            self.adb_tablet("shell", "settings", "put", "system", "screen_brightness", str(int(nivel)))
        elif self.brillo_guardado:
            modo, val = self.brillo_guardado
            self.brillo_guardado = None
            if val.isdigit():
                self.adb_tablet("shell", "settings", "put", "system", "screen_brightness", val)
            if modo.isdigit():
                self.adb_tablet("shell", "settings", "put", "system", "screen_brightness_mode", modo)

    def abrir_panel(self, serie):
        ejecutar_adb([self.adb, "-s", serie, "shell", "am", "start", "-a",
                      "android.intent.action.VIEW", "-d", f"http://localhost:{self.puerto}"])

    def buscar_adb(self):
        local = Path(os.environ.get("LOCALAPPDATA", ""))
        cands = [CFG["adb"], BASE / "adb.exe", BASE / "platform-tools" / "adb.exe",
                 shutil.which("adb"), Path("C:/MiPantalla/platform-tools/adb.exe"),
                 local / "Android" / "Sdk" / "platform-tools" / "adb.exe",
                 Path("C:/platform-tools/adb.exe"),
                 Path.home() / "platform-tools" / "adb.exe",
                 Path.home() / "Downloads" / "platform-tools" / "adb.exe",
                 Path.home() / "Descargas" / "platform-tools" / "adb.exe"]
        for c in cands:
            if c and Path(c).exists():
                return str(c)
        return None

    def descargar_adb(self):
        """Descarga adb directamente de Google (paquete oficial 'platform-tools') la primera vez."""
        import urllib.request
        url = "https://dl.google.com/android/repository/platform-tools-latest-windows.zip"
        self.estado_adb = "descargando"
        log.info("Descargando la herramienta USB de Android (adb) desde Google...")
        zip_tmp = BASE / "_platform-tools.zip"
        req = urllib.request.Request(url, headers={"User-Agent": f"MiDeck/{VERSION}"})
        with urllib.request.urlopen(req, timeout=60) as r, open(zip_tmp, "wb") as f:
            shutil.copyfileobj(r, f)
        with zipfile.ZipFile(zip_tmp) as z:
            for nombre in ("platform-tools/adb.exe", "platform-tools/AdbWinApi.dll",
                           "platform-tools/AdbWinUsbApi.dll", "platform-tools/NOTICE.txt"):
                if nombre in z.namelist():
                    z.extract(nombre, BASE)
        zip_tmp.unlink(missing_ok=True)
        log.info("adb descargado")

    def run(self):
        if DEMO:
            self.estado_adb = "ok"
            return
        self.adb = self.buscar_adb()
        while not self.adb and ES_WINDOWS:
            try:
                self.descargar_adb()
                self.adb = self.buscar_adb()
            except Exception as e:
                self.estado_adb = "error"
                log.warning("No he podido descargar adb (%s). Reintento en 1 minuto. "
                            "Comprueba la conexión a internet.", e)
                time.sleep(60)
        if not self.adb:
            self.estado_adb = "error"
            return
        self.estado_adb = "ok"
        log.info("adb: %s", self.adb)
        self.matar_adb()   # empezar siempre de cero: un adb viejo colgado es la causa tipica de fallos
        while True:
            try:
                self.bucle()
            except Exception as e:   # que un fallo raro nunca deje la tablet sin conexion
                log.warning("adb: error inesperado (%s). Reintentando...", e)
                time.sleep(5)

    def matar_adb(self):
        """Cierra cualquier adb.exe (tambien los que se han quedado colgados)."""
        self.latido = time.time()
        ejecutar_adb([self.adb, "kill-server"], timeout=8)
        if ES_WINDOWS:
            ejecutar_adb(["taskkill", "/f", "/im", "adb.exe"], timeout=8)
        self.conocidas.clear()
        self.revisar.clear()
        time.sleep(1)

    def bucle(self):
        adb = self.adb
        self.latido = time.time()
        code, out = ejecutar_adb([adb, "start-server"], timeout=30)
        if code != 0:
            log.warning("adb no arranca (%s). Lo cierro y reintento...", out.strip()[:120])
            self.matar_adb()
            time.sleep(3)
            return
        avisado, sin_tablet = set(), 0
        regla = f"tcp:{self.puerto}"
        vuelta_anterior = time.time()
        while True:
            # si entre dos vueltas han pasado mucho mas de 3 s, el PC ha estado en reposo:
            # tras el reposo, adb suele quedarse "medio muerto" con el USB, asi que se reinicia de cero
            ahora = time.time()
            if ahora - vuelta_anterior > 20:
                log.info("El PC ha vuelto del reposo: reinicio la conexion con la tablet")
                self.matar_adb()
                time.sleep(3)   # da tiempo a Windows a volver a ver los USB
                return
            vuelta_anterior = ahora
            self.latido = ahora
            code, out = ejecutar_adb([adb, "devices"], timeout=20)
            if code != 0 or "List of devices" not in out:
                log.warning("adb no responde (%s). Reinicio adb...", out.strip()[:120])
                self.matar_adb()
                time.sleep(2)
                return
            listas, otras = [], {}
            for linea in out.split("List of devices attached", 1)[1].splitlines():
                partes = linea.split()
                if len(partes) >= 2 and not linea.startswith("*"):
                    (listas.append(partes[0]) if partes[1] == "device" else otras.__setitem__(partes[0], partes[1]))
            self.estados = {**{x: "device" for x in listas}, **otras}
            for serie, estado in otras.items():
                if (serie, estado) not in avisado:
                    avisado.add((serie, estado))
                    if estado == "unauthorized":
                        log.warning("Tablet %s: acepta el aviso 'Permitir depuracion USB' en la pantalla de la tablet", serie)
                    else:
                        log.warning("Tablet %s en estado '%s'", serie, estado)
            sin_tablet = 0 if (listas or otras) else sin_tablet + 1
            if sin_tablet == 3:
                log.info("No veo ninguna tablet por USB. Revisa el cable y la depuracion USB.")
            for serie in listas:
                _, rev = ejecutar_adb([adb, "-s", serie, "reverse", "--list"])
                nueva = serie not in self.conocidas
                if regla not in rev:
                    code, out2 = ejecutar_adb([adb, "-s", serie, "reverse", regla, regla])
                    if code != 0:
                        log.warning("adb reverse fallo en %s: %s", serie, out2.strip())
                        continue
                    if not nueva:
                        log.info("Tunel USB con %s restablecido", serie)
                        self.revisar[serie] = (time.time() + 5, 0)
                if nueva:
                    self.usuario_salio = False
                    log.info("Tablet %s conectada por USB -> panel en http://localhost:%d", serie, self.puerto)
                    t = CFG["tablet"]
                    if t.get("pantalla_siempre_encendida"):
                        ejecutar_adb([adb, "-s", serie, "shell", "svc", "power", "stayon", "usb"])
                    if t.get("abrir_panel_al_conectar"):
                        self.abrir_panel(serie)
                    self.revisar[serie] = (time.time() + 10, 0)
                    self.conocidas.add(serie)
            # tablet enchufada, panel perdido sin que el usuario saliera de el: vigilar
            for serie in self.conocidas:
                if serie in listas and serie not in self.revisar and not self.hay_panel() and not self.usuario_salio:
                    self.revisar[serie] = (time.time() + 15, 0)
            # si la tablet esta conectada pero el panel no llega a conectar, se vuelve a abrir (max. 3 veces)
            for serie, (cuando, n) in list(self.revisar.items()):
                if serie not in listas or self.hay_panel():
                    self.revisar.pop(serie, None)
                elif time.time() >= cuando:
                    if n >= 3 or not CFG["tablet"].get("abrir_panel_al_conectar"):
                        self.revisar.pop(serie, None)
                        if n >= 3:
                            log.warning("El panel no conecta aunque la tablet esta enchufada. Abre MiDeck en la tablet a mano.")
                        continue
                    log.info("El panel de la tablet no ha conectado: lo vuelvo a abrir")
                    self.abrir_panel(serie)
                    self.revisar[serie] = (time.time() + 12, n + 1)
            for serie in list(self.conocidas):
                if serie not in listas:
                    log.info("Tablet %s desconectada", serie)
                    self.conocidas.discard(serie)
            vuelta_anterior = time.time()
            time.sleep(3)


# -------------------------------------------------------- servidor web + WS
GUID_WS = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"

# Si al abrir el panel el cable/tunel todavia no esta listo, Chrome mostraria "conexion rechazada"
# y se quedaria ahi para siempre. Con esto abre la ultima copia del panel, que reconecta sola.
SERVICE_WORKER = """
const CACHE = 'mideck-panel';
self.addEventListener('install', e => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => {
  const r = e.request;
  if (r.mode !== 'navigate') return;
  e.respondWith(
    fetch(r).then(res => {
      if (res.ok) { const copia = res.clone(); caches.open(CACHE).then(c => c.put('/', copia)); }
      return res;
    }).catch(() => caches.match('/').then(c => c || Response.error()))
  );
});
"""


class Cliente:
    def __init__(self, lector, escritor):
        self.r, self.w = lector, escritor
        self.cerrado = False
        self.lock = asyncio.Lock()

    async def enviar(self, obj):
        if self.cerrado:
            return
        datos = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode()
        n = len(datos)
        if n < 126:
            cab = bytes([0x81, n])
        elif n < 65536:
            cab = bytes([0x81, 126]) + struct.pack("!H", n)
        else:
            cab = bytes([0x81, 127]) + struct.pack("!Q", n)
        try:
            async with self.lock:
                self.w.write(cab + datos)
                await asyncio.wait_for(self.w.drain(), 5)
        except Exception:
            self.cerrado = True

    async def recibir(self):
        partes, op_ini = [], None
        while True:
            b1, b2 = await self.r.readexactly(2)
            fin, op = b1 & 0x80, b1 & 0x0F
            n = b2 & 0x7F
            if n == 126:
                n = struct.unpack("!H", await self.r.readexactly(2))[0]
            elif n == 127:
                n = struct.unpack("!Q", await self.r.readexactly(8))[0]
            if n > 1_000_000:
                raise ConnectionError("mensaje demasiado grande")
            mascara = await self.r.readexactly(4) if b2 & 0x80 else None
            datos = await self.r.readexactly(n)
            if mascara:
                datos = bytes(b ^ mascara[i & 3] for i, b in enumerate(datos))
            if op == 0x8:
                try:
                    self.w.write(b"\x88\x00")
                except Exception:
                    pass
                return None
            if op == 0x9:
                async with self.lock:
                    self.w.write(bytes([0x8A, len(datos)]) + datos)
                continue
            if op == 0xA:
                continue
            if op in (0x1, 0x2):
                op_ini, partes = op, [datos]
            elif op == 0x0:
                partes.append(datos)
            if fin and op_ini is not None:
                return b"".join(partes).decode("utf-8", "replace")


class App:
    def __init__(self):
        self.clientes = set()
        self.rep = Reproductor()
        self.mez = Mezclador()
        self.ren = Rendimiento()
        self.ico = Iconos()
        self.salidas = []
        self.tiempo = self.agenda = self.avisos = self.tablet = None
        self.apagado_en = None
        self.spotify_abierto = None
        self.para_tablet = []
        self.estado = {"dc_mute": False, "dc_deaf": False, "mic": None}
        self.ultimo = {}
        self.despertar_media = asyncio.Event()

    # ---- mensajes
    def msg_config(self):
        botones = [{"id": b["id"], "texto": b.get("texto", ""), "subtexto": b.get("subtexto", ""),
                    "icono": b.get("icono", ""), "imagen": b.get("imagen", ""), "color": b.get("color", ""),
                    "img": self.ico.url(b.get("imagen")), "accion": b.get("accion", {}),
                    "tipo": b.get("accion", {}).get("tipo", "")}
                   for b in CFG["botones"]]
        ajustes = {"ciudad": CFG["tiempo"].get("ciudad", ""), "ical": CFG["calendario"].get("ical", []),
                   "dias": CFG["calendario"].get("dias", 7),
                   "reposo_minutos": CFG["panel"].get("reposo_minutos", 5),
                   "brillo_reposo": CFG["tablet"].get("brillo_reposo", 12),
                   "spotify_en_tablet": CFG["tablet"].get("spotify_en_tablet", True),
                   "mostrar_texto": CFG["avisos"].get("mostrar_texto", True),
                   "avisos_apps": CFG["avisos"].get("apps", [])}
        return {"t": "config", "version": VERSION, "demo": DEMO, "botones": botones,
                "panel": CFG["panel"], "ajustes": ajustes,
                "caps": {"reproductor": self.rep.ok, "mezclador": self.mez.ok,
                         "mic": self.mez.mic_ok, "gpu": bool(self.ren.nvsmi) or DEMO}}

    async def difundir(self, obj, clave=None):
        if clave:
            s = json.dumps(obj, sort_keys=True)
            if self.ultimo.get(clave) == s:
                return
            self.ultimo[clave] = s
        for c in list(self.clientes):
            await c.enviar(obj)
            if c.cerrado and c in self.clientes:
                self.clientes.discard(c)
                log.info("Panel sin respuesta: lo doy por desconectado (%d abiertos)", len(self.clientes))

    # ---- bucles
    async def bucle_media(self):
        while True:
            info = await self.rep.leer()
            await self.difundir({"t": "media", "data": info}, "media")
            self.despertar_media.clear()
            try:
                await asyncio.wait_for(self.despertar_media.wait(), 1.0)
                await asyncio.sleep(0.25)   # deja que la app procese la orden
            except asyncio.TimeoutError:
                pass

    async def enviar_salidas(self):
        self.salidas = await self.mez.salidas()
        await self.difundir({"t": "salidas", "lista": self.salidas}, "salidas")

    async def bucle_mezclador(self):
        vuelta = 0
        while True:
            vuelta += 1
            if self.mez.ok:
                await self.difundir({"t": "mezclador", "canales": await self.mez.foto()}, "mez")
                if vuelta % 2 == 1:
                    await self.enviar_salidas()
            mic = await self.mez.mic()
            if mic != self.estado["mic"]:
                self.estado["mic"] = mic
                await self.difundir({"t": "estado", **self.estado_msg()})
            await asyncio.sleep(1.0)

    def _spotify_corre(self):
        if DEMO:
            return False
        try:
            import psutil
            return any((p.info.get("name") or "").lower() == "spotify.exe" for p in psutil.process_iter(["name"]))
        except Exception:
            return None

    async def bucle_rendimiento(self):
        loop = asyncio.get_running_loop()
        while True:
            await self.difundir({"t": "stats", **self.ren.leer()})
            # archivos enviados desde el PC ("Enviar a > MiDeck (tablet)")
            lista = await loop.run_in_executor(None, lista_para_tablet)
            nuevos = {f["nombre"] for f in lista} - {f["nombre"] for f in self.para_tablet}
            self.para_tablet = lista
            await self.difundir({"t": "para_tablet", "lista": lista, "nuevos": sorted(nuevos)}, "para_tablet")
            # Spotify: si se abre en el PC, se abre tambien en la tablet (Spotify Connect)
            corre = await loop.run_in_executor(None, self._spotify_corre)
            if corre is not None:
                if corre and self.spotify_abierto is False and CFG["tablet"].get("spotify_en_tablet") and self.tablet:
                    log.info("Spotify abierto en el PC: lo abro también en la tablet")
                    try:
                        await loop.run_in_executor(None, self.tablet.abrir_app, "com.spotify.music")
                    except Exception as e:
                        log.info("Spotify en la tablet: %s", e)
                if not corre and self.spotify_abierto and CFG["tablet"].get("spotify_en_tablet") and self.tablet \
                        and self.tablet.serie() and not self.clientes:
                    await loop.run_in_executor(None, self.tablet.volver_panel)   # Spotify cerrado: vuelve el panel
                self.spotify_abierto = corre
            # temporizador de apagado
            if self.apagado_en and time.time() > self.apagado_en + 120:
                self.apagado_en = None
                await self.difundir({"t": "estado", **self.estado_msg()})
            await asyncio.sleep(2.0)

    async def bucle_latido(self):
        import gc
        n = 0
        while True:
            self.latido = time.time()
            n += 1
            if n % 60 == 0 and not (self.mez.ok and ES_WINDOWS and not DEMO):
                gc.collect()   # si no hay hilo de audio, la limpieza se hace aqui
            await asyncio.sleep(1)

    async def bucle_config(self):
        while True:
            await asyncio.sleep(2.0)
            if CFG.cargar():
                await self.difundir(self.msg_config())

    # ---- acciones
    def estado_msg(self):
        return {**self.estado, "apagado": self.apagado_en}

    async def accion(self, cliente, bid, solo_estado=False):
        b = CFG.boton(bid)
        if not b:
            return
        a = b.get("accion", {})
        tipo = a.get("tipo", "")
        loop = asyncio.get_running_loop()
        e = self.estado
        try:
            if solo_estado:   # pulsacion larga: corrige el estado sin tocar Discord
                if tipo == "discord_silenciar":
                    e["dc_mute"] = not e["dc_mute"]
                elif tipo == "discord_ensordecer":
                    e["dc_deaf"] = not e["dc_deaf"]
            elif tipo == "abrir":
                await loop.run_in_executor(None, abrir, a["destino"], a.get("argumentos"))
            elif tipo == "teclas":
                await loop.run_in_executor(None, pulsar_teclas, a["teclas"])
            elif tipo == "multimedia":
                await self.rep.orden({"play_pausa": "toggle", "siguiente": "next",
                                      "anterior": "prev"}.get(a.get("orden"), a.get("orden")))
                self.despertar_media.set()
            elif tipo == "discord_silenciar":
                await loop.run_in_executor(None, pulsar_teclas, CFG["discord"]["silenciar"])
                if e["dc_deaf"]:
                    e["dc_deaf"] = e["dc_mute"] = False
                else:
                    e["dc_mute"] = not e["dc_mute"]
            elif tipo == "discord_ensordecer":
                await loop.run_in_executor(None, pulsar_teclas, CFG["discord"]["ensordecer"])
                e["dc_deaf"] = not e["dc_deaf"]
            elif tipo == "micro_sistema":
                await self.mez.alternar_mic()
                e["mic"] = await self.mez.mic()
            elif tipo == "salida_audio":
                await self.cambiar_salida(a.get("dispositivo", "siguiente"))
            elif tipo == "bloquear":
                if DEMO:
                    log.info("[demo] bloquear PC")
                else:
                    import ctypes
                    ctypes.windll.user32.LockWorkStation()
            elif tipo == "spotify":
                await loop.run_in_executor(None, abrir, "spotify:")
                if CFG["tablet"].get("spotify_en_tablet") and self.tablet:
                    self.spotify_abierto = True   # que el vigilante no lo abra dos veces
                    await loop.run_in_executor(None, self.tablet.abrir_app, "com.spotify.music")
            elif tipo == "tablet":
                if not self.tablet:
                    raise ValueError("la tablet no está conectada")
                if a.get("url"):
                    await loop.run_in_executor(None, self.tablet.abrir_url, a["url"], a.get("paquete"))
                else:
                    await loop.run_in_executor(None, self.tablet.abrir_app, a["paquete"])
            elif tipo == "comando":
                if DEMO:
                    log.info("[demo] comando: %s", a.get("comando"))
                else:
                    subprocess.Popen(a["comando"], shell=True, creationflags=SIN_VENTANA,
                                     cwd=str(Path.home()))
            else:
                raise ValueError(f"tipo de accion desconocido: '{tipo}'")
            log.info("Boton: %s", b.get("texto", bid))
        except Exception as ex:
            log.warning("Boton %s fallo: %s", b.get("texto", bid), ex)
            await cliente.enviar({"t": "aviso", "tipo": "error", "texto": f"{b.get('texto', '')}: {ex}"})
        await self.difundir({"t": "estado", **self.estado_msg()})

    async def mensaje_seguro(self, cliente, m):
        try:
            await self.mensaje(cliente, m)
        except Exception as ex:
            log.warning("Mensaje del panel con error: %s", ex)

    async def cambiar_salida(self, cual):
        lista = self.salidas or await self.mez.salidas()
        if not lista:
            raise ValueError("no encuentro salidas de audio")
        if cual in ("", "siguiente", None):
            i = next((k for k, x in enumerate(lista) if x["activa"]), -1)
            destino = lista[(i + 1) % len(lista)]
        else:
            c = str(cual).lower()
            destino = next((x for x in lista if x["id"] == cual or c in x["completo"].lower()
                            or c == x["nombre"].lower()), None)
            if not destino:
                raise ValueError(f"no encuentro la salida '{cual}'")
        await self.mez.poner_salida(destino["id"])
        log.info("Salida de audio: %s", destino["completo"])
        self.ultimo.pop("salidas", None)
        self.ultimo.pop("mez", None)
        await self.enviar_salidas()

    async def guardar_botones(self, cliente, lista):
        antes = {b["id"]: b for b in CFG["botones"]}
        nuevos = []
        for b in lista[:200]:
            if not isinstance(b, dict):
                continue
            acc = b.get("accion") if isinstance(b.get("accion"), dict) else {}
            bid = str(b.get("id") or f"b{int(time.time() * 1000)}_{len(nuevos)}")[:40]
            if acc.get("tipo") == "comando":   # los comandos solo se cambian a mano en config.json
                acc = antes.get(bid, {}).get("accion", {})
                if acc.get("tipo") != "comando":
                    continue
            limpio = {"id": bid, "texto": str(b.get("texto", ""))[:40]}
            for k in ("subtexto", "icono", "imagen", "color"):
                if b.get(k):
                    limpio[k] = str(b[k])[:300]
            limpio["accion"] = {k: v for k, v in acc.items() if isinstance(v, (str, int, float, bool, list))}
            nuevos.append(limpio)
        CFG.data["botones"] = nuevos
        CFG.guardar()
        log.info("Botones guardados desde la tablet (%d)", len(nuevos))
        await self.difundir(self.msg_config())
        await cliente.enviar({"t": "aviso", "texto": "Botones guardados"})

    async def youtube(self, cliente, donde):
        loop = asyncio.get_running_loop()
        if donde != "pc" and not (self.tablet and self.tablet.serie()):
            raise ValueError("la tablet no está conectada por USB")
        if donde == "pc":
            await loop.run_in_executor(None, abrir, "https://www.youtube.com")
        elif donde == "tablet":
            await loop.run_in_executor(None, self.tablet.abrir_url, "https://www.youtube.com", "com.google.android.youtube")
        elif donde == "pasar":
            url = await loop.run_in_executor(None, url_youtube_pc)
            info = self.rep.info or {}
            if not url:
                titulo = info.get("titulo") if (info.get("app") or "").lower() in ("chrome", "edge", "firefox", "opera", "brave", "youtube") else ""
                if not titulo:
                    raise ValueError("no veo ningún vídeo de YouTube abierto en el navegador del PC")
                import urllib.parse
                url = "https://www.youtube.com/results?search_query=" + urllib.parse.quote(titulo)
            else:
                pos = int(info.get("pos") or 0) if info.get("sonando") or info.get("pos") else 0
                if pos > 5:
                    url += f"&t={pos}s"
            if info.get("sonando"):
                try:
                    await self.rep.orden("toggle")   # pausa en el PC
                except Exception:
                    pass
            await loop.run_in_executor(None, self.tablet.abrir_url, url, "com.google.android.youtube")
            log.info("YouTube pasado a la tablet: %s", url)

    async def apagado(self, cliente, minutos):
        if minutos is None:
            if not DEMO:
                ejecutar(["shutdown", "/a"])
            self.apagado_en = None
            await cliente.enviar({"t": "aviso", "texto": "Apagado cancelado"})
        elif minutos == "suspender":
            log.info("Suspender el PC")
            if not DEMO:
                subprocess.Popen(["powershell", "-NoProfile", "-Command",
                                  "Add-Type -AssemblyName System.Windows.Forms;"
                                  "[System.Windows.Forms.Application]::SetSuspendState('Suspend',$false,$false)"],
                                 creationflags=SIN_VENTANA)
        else:
            seg = max(0, int(float(minutos) * 60))
            if not DEMO:
                ejecutar(["shutdown", "/a"])
                code, out = ejecutar(["shutdown", "/s", "/t", str(seg)])
                if code != 0:
                    raise ValueError(out.strip() or "Windows no ha aceptado el apagado")
            self.apagado_en = time.time() + seg
            log.info("Apagado programado en %d min", seg // 60)
        await self.difundir({"t": "estado", **self.estado_msg()})

    async def guardar_ajustes(self, cliente, a):
        if "ciudad" in a:
            CFG.data["tiempo"]["ciudad"] = str(a["ciudad"]).strip()[:80]
        if "ical" in a:
            CFG.data["calendario"]["ical"] = [str(u).strip() for u in (a["ical"] or []) if str(u).strip()][:10]
        if "dias" in a:
            CFG.data["calendario"]["dias"] = max(1, min(31, int(a["dias"])))
        if "reposo_minutos" in a:
            CFG.data["panel"]["reposo_minutos"] = max(0, min(120, int(a["reposo_minutos"])))
        if "brillo_reposo" in a:
            CFG.data["tablet"]["brillo_reposo"] = max(1, min(255, int(a["brillo_reposo"])))
        if "spotify_en_tablet" in a:
            CFG.data["tablet"]["spotify_en_tablet"] = bool(a["spotify_en_tablet"])
        if "mostrar_texto" in a:
            CFG.data["avisos"]["mostrar_texto"] = bool(a["mostrar_texto"])
        if "discord_silenciar" in a and str(a["discord_silenciar"]).strip():
            CFG.data["discord"]["silenciar"] = str(a["discord_silenciar"]).strip().lower()
        if "discord_ensordecer" in a and str(a["discord_ensordecer"]).strip():
            CFG.data["discord"]["ensordecer"] = str(a["discord_ensordecer"]).strip().lower()
        CFG.guardar()
        log.info("Ajustes guardados")
        for hilo in (self.tiempo, self.agenda):
            if hilo:
                hilo.despertar.set()
        await self.difundir(self.msg_config())
        if cliente:
            await cliente.enviar({"t": "aviso", "texto": "Ajustes guardados"})

    async def mensaje(self, cliente, m):
        t = m.get("t")
        loop = asyncio.get_running_loop()
        try:
            if t == "youtube":
                await self.youtube(cliente, m.get("donde"))
                return
            if t == "apagado":
                await self.apagado(cliente, m.get("min"))
                return
            if t == "texto_pc":
                txt = str(m.get("texto", "")).strip()
                if txt.startswith(("http://", "https://")) and " " not in txt:
                    await loop.run_in_executor(None, abrir, txt)
                    await cliente.enviar({"t": "aviso", "texto": "Enlace abierto en el PC"})
                elif txt:
                    await loop.run_in_executor(None, portapapeles_poner, txt)
                    await cliente.enviar({"t": "aviso", "texto": "Copiado en el portapapeles del PC"})
                return
            if t == "portapapeles":
                await cliente.enviar({"t": "portapapeles", "texto": await loop.run_in_executor(None, portapapeles_leer)})
                return
            if t == "vaciar_para_tablet":
                for f in PARA_TABLET.glob("*"):
                    if f.is_file():
                        f.unlink()
                return
            if t == "reposo":
                if self.tablet:
                    await loop.run_in_executor(None, self.tablet.brillo, bool(m.get("on")))
                return
            if t == "guardar_ajustes":
                await self.guardar_ajustes(cliente, m.get("ajustes") or {})
                return
            if t == "volver_panel":
                if self.tablet:
                    await loop.run_in_executor(None, self.tablet.volver_panel)
                return
        except Exception as ex:
            log.warning("%s: %s", t, ex)
            await cliente.enviar({"t": "aviso", "tipo": "error", "texto": str(ex)})
            return
        if t in ("oculto", "visible"):
            if getattr(self, "tablet", None):
                self.tablet.usuario_salio = (t == "oculto")
            return
        if t == "apps":
            await cliente.enviar({"t": "apps", "cargando": not self.ico.listo, "lista": self.ico.lista()})
            return
        if t == "guardar_botones":
            await self.guardar_botones(cliente, m.get("botones") or [])
            return
        if t == "salida":
            try:
                await self.cambiar_salida(m.get("id"))
            except Exception as ex:
                await cliente.enviar({"t": "aviso", "tipo": "error", "texto": f"Salida de audio: {ex}"})
            return
        if t == "boton":
            await self.accion(cliente, m.get("id"))
        elif t == "boton_sync":
            await self.accion(cliente, m.get("id"), solo_estado=True)
        elif t == "media":
            try:
                await self.rep.orden(m.get("cmd"), m.get("pos"))
            except Exception as ex:
                log.debug("orden media: %s", ex)
            self.despertar_media.set()
        elif t == "vol":
            await self.mez.cambiar(m.get("id"), vol=max(0.0, min(1.0, float(m.get("vol", 0)))))
            self.ultimo.pop("mez", None)
        elif t == "mute":
            await self.mez.cambiar(m.get("id"), mute=bool(m.get("mute")))
            self.ultimo.pop("mez", None)

    # ---- HTTP
    async def conexion(self, r, w):
        try:
            cab = await asyncio.wait_for(r.readuntil(b"\r\n\r\n"), 10)
            lineas = cab.decode("latin-1").split("\r\n")
            metodo, ruta, _ = lineas[0].split(" ", 2)
            hdr = {}
            for l in lineas[1:]:
                if ":" in l:
                    k, v = l.split(":", 1)
                    hdr[k.strip().lower()] = v.strip()
            camino = ruta.split("?")[0]
            if camino == "/ws" and hdr.get("upgrade", "").lower() == "websocket":
                await self.websocket(r, w, hdr)
                return
            if metodo == "POST" and camino == "/subir":
                await self.subir(r, w, hdr, ruta)
                return
            if metodo == "POST" and camino == "/ajustes":
                tam = min(int(hdr.get("content-length", "0") or 0), 100_000)
                datos = json.loads((await r.readexactly(tam)).decode("utf-8") or "{}") if tam else {}
                await self.guardar_ajustes(None, datos)
                w.write(b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: 2\r\nConnection: close\r\n\r\n{}")
                await w.drain()
                return
            await self.http(w, metodo, camino, ruta)
        except Exception:
            pass
        finally:
            try:
                w.close()
            except Exception:
                pass

    async def subir(self, r, w, hdr, ruta):
        """Recibe un archivo enviado desde la tablet y lo guarda en Descargas\\MiDeck."""
        import urllib.parse
        q = urllib.parse.parse_qs(ruta.split("?", 1)[1] if "?" in ruta else "")
        nombre = q.get("nombre", ["archivo"])[0]
        tam = int(hdr.get("content-length", "0") or 0)
        estado, cuerpo = "200 OK", b"{}"
        if tam <= 0 or tam > 2_000_000_000:
            estado, cuerpo = "413 Too Large", b'{"error":"tamano no valido"}'
        else:
            destino = nombre_seguro(nombre, carpeta_recibidos())
            restante = tam
            with open(destino, "wb") as f:
                while restante > 0:
                    trozo = await r.read(min(1 << 20, restante))
                    if not trozo:
                        break
                    f.write(trozo)
                    restante -= len(trozo)
            if restante > 0:
                destino.unlink(missing_ok=True)
                estado, cuerpo = "400 Incompleto", b'{"error":"incompleto"}'
            else:
                log.info("Recibido de la tablet: %s", destino.name)
                cuerpo = json.dumps({"ok": True, "nombre": destino.name, "carpeta": str(destino.parent)}).encode()
        w.write((f"HTTP/1.1 {estado}\r\nContent-Type: application/json\r\nContent-Length: {len(cuerpo)}\r\n"
                 "Connection: close\r\n\r\n").encode() + cuerpo)
        await w.drain()

    async def http(self, w, metodo, camino, ruta):
        estado, tipo, cuerpo, extra = "200 OK", "text/plain; charset=utf-8", b"", ""
        if camino in ("/", "/index.html"):
            try:
                cuerpo, tipo = PANEL_PATH.read_bytes(), "text/html; charset=utf-8"
            except OSError:
                estado, cuerpo = "500 Error", "Falta panel.html junto a servidor.py".encode()
        elif camino == "/manifest.webmanifest":
            tipo = "application/manifest+json"
            cuerpo = json.dumps({
                "name": "MiDeck", "short_name": "MiDeck", "start_url": "/", "scope": "/",
                "display": "fullscreen", "orientation": "any",
                "background_color": "#0b0c0e", "theme_color": "#0b0c0e",
                "icons": [{"src": "/icono.png?s=192", "sizes": "192x192", "type": "image/png"},
                          {"src": "/icono.png?s=512", "sizes": "512x512", "type": "image/png",
                           "purpose": "any maskable"}]}).encode()
        elif camino == "/icono.png":
            tam = 192 if "s=192" in ruta else 512
            cuerpo, tipo = icono_app(tam), "image/png"
            extra = "Cache-Control: max-age=86400\r\n"
        elif camino.startswith("/para_tablet/"):
            import urllib.parse
            f = PARA_TABLET / Path(urllib.parse.unquote(camino.split("/", 2)[2])).name
            if f.is_file():   # se manda a trozos: puede ser un video grande
                w.write((f"HTTP/1.1 200 OK\r\nContent-Type: application/octet-stream\r\n"
                         f"Content-Length: {f.stat().st_size}\r\n"
                         f"Content-Disposition: attachment; filename*=UTF-8''{urllib.parse.quote(f.name)}\r\n"
                         "Connection: close\r\n\r\n").encode())
                with open(f, "rb") as fh:
                    while metodo != "HEAD":
                        trozo = fh.read(1 << 20)
                        if not trozo:
                            break
                        w.write(trozo)
                        await w.drain()
                await w.drain()
                return
            estado = "404 Not Found"
        elif camino == "/bienvenida":
            try:
                cuerpo, tipo = BIENVENIDA_PATH.read_bytes(), "text/html; charset=utf-8"
            except OSError:
                estado, cuerpo = "404 Not Found", b"Falta bienvenida.html"
        elif camino == "/estado":
            t = self.tablet
            tipo = "application/json"
            cuerpo = json.dumps({
                "version": VERSION, "demo": DEMO,
                "adb": getattr(t, "estado_adb", "buscando") if t else "buscando",
                "tablets": (getattr(t, "estados", {}) if t and not DEMO else {"DEMO": "device"}),
                "paneles": len(self.clientes),
                "ciudad": CFG["tiempo"].get("ciudad", ""),
                "calendario": len(CFG["calendario"].get("ical", [])),
                "discord": CFG["discord"],
                "tiempo": bool(self.tiempo and self.tiempo.datos)}, ensure_ascii=False).encode()
        elif camino == "/salud":
            cuerpo = b"ok"
        elif camino == "/sw.js":
            tipo = "text/javascript"
            cuerpo = SERVICE_WORKER.encode()
        elif camino.startswith("/iconos/"):
            nombre = camino.rsplit("/", 1)[-1]
            f = self.ico.dir / nombre
            if len(nombre) == 16 and nombre.endswith(".png") and all(c in "0123456789abcdef" for c in nombre[:12]) and f.exists():
                cuerpo, tipo = f.read_bytes(), "image/png"
                extra = "Cache-Control: max-age=604800\r\n"
            else:
                estado = "404 Not Found"
        elif camino == "/caratula":
            if self.rep.caratula:
                cuerpo, tipo = self.rep.caratula
                extra = "Cache-Control: max-age=3600\r\n"
            else:
                estado = "404 Not Found"
        else:
            estado, cuerpo = "404 Not Found", b"No encontrado"
        if "max-age" not in extra:
            extra += "Cache-Control: no-store\r\n"
        w.write((f"HTTP/1.1 {estado}\r\nContent-Type: {tipo}\r\nContent-Length: {len(cuerpo)}\r\n"
                 f"{extra}Connection: close\r\n\r\n").encode() + (cuerpo if metodo != "HEAD" else b""))
        await w.drain()

    async def websocket(self, r, w, hdr):
        clave = hdr.get("sec-websocket-key", "")
        acepta = base64.b64encode(hashlib.sha1((clave + GUID_WS).encode()).digest()).decode()
        w.write(("HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                 f"Sec-WebSocket-Accept: {acepta}\r\n\r\n").encode())
        await w.drain()
        c = Cliente(r, w)
        self.clientes.add(c)
        log.info("Panel conectado (%d abiertos)", len(self.clientes))
        await c.enviar(self.msg_config())
        await c.enviar({"t": "estado", **self.estado_msg()})
        await c.enviar({"t": "media", "data": self.rep.info})
        if self.mez.ok:
            await c.enviar({"t": "mezclador", "canales": await self.mez.foto()})
            await c.enviar({"t": "salidas", "lista": self.salidas})
        await c.enviar({"t": "stats", **self.ren.leer()})
        if self.tiempo and self.tiempo.datos:
            await c.enviar({"t": "tiempo", "data": self.tiempo.datos})
        if self.agenda:
            await c.enviar({"t": "agenda", "eventos": self.agenda.eventos, "configurado": self.agenda.configurado})
        if self.avisos and self.avisos.recientes:
            await c.enviar({"t": "avisos", "lista": self.avisos.recientes})
        await c.enviar({"t": "para_tablet", "lista": self.para_tablet, "nuevos": []})
        try:
            while not c.cerrado:
                texto = await c.recibir()
                if texto is None:
                    break
                try:
                    m = json.loads(texto)
                except ValueError:
                    continue
                asyncio.create_task(self.mensaje_seguro(c, m))
        except (asyncio.IncompleteReadError, ConnectionError, OSError):
            pass
        finally:
            c.cerrado = True
            self.clientes.discard(c)
            log.info("Panel desconectado (%d abiertos)", len(self.clientes))


def reiniciar(motivo):
    """Cierra este proceso; el guardian lo vuelve a arrancar."""
    log.error("Reiniciando MiDeck: %s", motivo)
    logging.shutdown()
    os._exit(3)


def pid_guardian():
    for a in sys.argv:
        if a.startswith("--guardian="):
            try:
                return int(a.split("=", 1)[1])
            except ValueError:
                pass
    return None


def guardian_vivo(pid):
    if not pid:
        return True
    try:
        import psutil
        return psutil.pid_exists(pid)
    except Exception:
        return True


def salud(puerto):
    import urllib.request
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{puerto}/salud", timeout=6) as r:
            return r.status == 200
    except Exception:
        return False


def guardian():
    """Arranca MiDeck y lo vigila desde fuera: si se cae o se queda colgado, lo relanza."""
    puerto = int(CFG["puerto"])
    if salud(puerto):
        log.info("MiDeck ya esta abierto; abro la pagina de estado.")
        if ES_WINDOWS and not DEMO:
            os.startfile(f"http://localhost:{puerto}/bienvenida")
        return
    log.info("MiDeck %s en marcha", VERSION)
    args = comando_propio("--hijo", f"--guardian={os.getpid()}") + \
           [a for a in sys.argv[1:] if a in ("--demo", "--debug")]
    hijo = None
    try:
        while True:
            inicio = time.time()
            hijo = subprocess.Popen(args, cwd=str(BASE), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL, creationflags=SIN_VENTANA)
            malos = 0
            t_ant = time.time()
            while True:
                try:
                    hijo.wait(10)    # vuelve en cuanto el hijo se cierre
                    break
                except subprocess.TimeoutExpired:
                    pass
                if time.time() - inicio < 15:   # aun arrancando
                    t_ant = time.time()
                    continue
                ahora = time.time()
                if ahora - t_ant > 40:   # el PC estaba en reposo: no cuenta
                    malos = 0
                elif salud(puerto):
                    malos = 0
                else:
                    malos += 1
                    if malos >= 3:
                        log.error("MiDeck no responde desde hace ~30 s: lo reinicio")
                        hijo.kill()
                        break
                t_ant = time.time()
            codigo = hijo.wait()
            if codigo == 2:
                log.info("Ya habia otro MiDeck abierto; este se cierra.")
                return
            nombres = {3221225477: "fallo de memoria (0xC0000005)", 3221226505: "fallo interno (0xC0000409)",
                       3: "reinicio pedido por el propio MiDeck", 1: "error"}
            log.error("MiDeck se ha cerrado (%s). Lo vuelvo a abrir.", nombres.get(codigo, f"codigo {codigo}"))
            time.sleep(2 if time.time() - inicio > 60 else 8)
    finally:
        if hijo and hijo.poll() is None:
            hijo.kill()


def vigilante(app, hilo_principal, tablet):
    """Si el programa se queda bloqueado, apunta donde y se reinicia solo."""
    import traceback
    guardian = pid_guardian()
    while True:
        t0 = time.time()
        time.sleep(5)
        if time.time() - t0 > 15:   # el PC estaba en reposo: no cuenta como bloqueo
            app.latido = time.time()
            tablet.latido = time.time()
            continue
        if not guardian_vivo(guardian):
            log.info("El guardian se ha cerrado; cierro tambien.")
            logging.shutdown()
            os._exit(0)
        if tablet.is_alive() and tablet.adb and time.time() - tablet.latido > 90:
            marco = sys._current_frames().get(tablet.ident)
            pila = "".join(traceback.format_stack(marco)) if marco else "?"
            log.error("La conexion con la tablet lleva 90 s bloqueada. Estaba aqui:\n%s", pila)
            if ES_WINDOWS:
                ejecutar_adb(["taskkill", "/f", "/im", "adb.exe"], timeout=8)
            reiniciar("adb bloqueado")
        if time.time() - app.latido > 25:
            marco = sys._current_frames().get(hilo_principal)
            pila = "".join(traceback.format_stack(marco)) if marco else "?"
            log.error("El programa lleva 25 s bloqueado. Estaba aqui:\n%s", pila)
            reiniciar("bloqueo")


async def principal():
    puerto = int(CFG["puerto"])
    host = "0.0.0.0" if CFG["permitir_wifi"] else "127.0.0.1"
    if ES_WINDOWS and not DEMO:
        import gc
        gc.disable()   # la limpieza de memoria la hace el hilo de audio cada 30 s (ver Mezclador.foto)
    app = App()
    servidor = None
    for intento in range(8):   # tras un reinicio, la copia anterior tarda un instante en soltar el puerto
        try:
            servidor = await asyncio.start_server(app.conexion, host, puerto)
            break
        except OSError:
            await asyncio.sleep(1)
    if servidor is None:
        log.error("El puerto %d ya esta en uso. Seguramente MiDeck ya esta abierto.", puerto)
        logging.shutdown()
        os._exit(2)
    app.latido = time.time()
    log.info("MiDeck %s%s - escuchando en http://localhost:%d", VERSION, " (DEMO)" if DEMO else "", puerto)
    await app.rep.iniciar()
    await app.mez.iniciar()
    loop = asyncio.get_running_loop()

    def avisar():   # se llama desde el hilo de iconos
        async def _():
            await app.difundir(app.msg_config())
            await app.difundir({"t": "apps", "cargando": not app.ico.listo, "lista": app.ico.lista()})
        asyncio.run_coroutine_threadsafe(_(), loop)

    app.ico.iniciar(avisar)
    marca = BASE / ".primeros_pasos"
    if not marca.exists() and ES_WINDOWS and not DEMO and not os.environ.get("CI"):
        try:
            marca.write_text(VERSION)
            loop.call_later(2, lambda: os.startfile(f"http://localhost:{puerto}/bienvenida"))
        except Exception:
            pass

    def difundir_desde_hilo(obj):
        asyncio.run_coroutine_threadsafe(app.difundir(obj), loop)

    app.tiempo = Tiempo(lambda: difundir_desde_hilo({"t": "tiempo", "data": app.tiempo.datos}))
    app.agenda = Agenda(lambda: difundir_desde_hilo({"t": "agenda", "eventos": app.agenda.eventos,
                                                     "configurado": app.agenda.configurado}))
    app.avisos = Avisos(difundir_desde_hilo)
    for hilo in (app.tiempo, app.agenda, app.avisos):
        hilo.start()
    loop.run_in_executor(None, crear_enviar_a)
    tablet = Tablet(puerto, lambda: len(app.clientes) > 0)
    if DEMO:
        tablet.conocidas.add("DEMO")
    app.tablet = tablet
    tablet.start()
    threading.Thread(target=vigilante, args=(app, threading.get_ident(), tablet), daemon=True).start()
    async with servidor:
        await asyncio.gather(servidor.serve_forever(), app.bucle_media(), app.bucle_mezclador(),
                             app.bucle_rendimiento(), app.bucle_config(), app.bucle_latido())


def instalar_inicio():
    """Crea el acceso directo en Inicio de Windows y arranca MiDeck sin ventana."""
    pyw = Path(sys.executable).with_name("pythonw.exe")
    if not pyw.exists():
        pyw = Path(sys.executable)
    lnk = Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" / "MiDeck.lnk"
    ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:MD_LNK);"
          "$s.TargetPath=$env:MD_PYW;$s.Arguments='\"'+$env:MD_SRV+'\"';"
          "$s.WorkingDirectory=$env:MD_DIR;$s.Save()")
    env = {**os.environ, "MD_LNK": str(lnk), "MD_PYW": str(pyw),
           "MD_SRV": str(BASE / "servidor.py"), "MD_DIR": str(BASE)}
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
                   env=env, check=True, creationflags=SIN_VENTANA)
    subprocess.Popen([str(pyw), str(BASE / "servidor.py")], cwd=str(BASE),
                     creationflags=0x00000008 | 0x00000200)  # sin consola y separado
    print("Listo: MiDeck se abrira solo al encender el PC, sin ventana.")
    print("Ya esta funcionando. Para quitarlo del inicio: Win+R, shell:startup y borra MiDeck.")


if __name__ == "__main__":
    if "--enviar" in sys.argv:
        enviar_a_tablet([a for a in sys.argv[1:] if not a.startswith("--")])
        sys.exit(0)
    if "--instalar-inicio" in sys.argv:
        instalar_inicio()
        sys.exit(0)
    if not ES_HIJO:
        try:
            guardian()
        except KeyboardInterrupt:
            log.info("Cerrado.")
        sys.exit(0)
    try:
        asyncio.run(principal())
    except KeyboardInterrupt:
        pass
    except Exception:
        log.exception("MiDeck se ha caido")
        reiniciar("caida")
