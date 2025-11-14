import os
import sys
import shutil
import zipfile
import subprocess
from pathlib import Path

try:
    import requests
except ImportError:
    print("Instalando requests...")
    subprocess.run([sys.executable, "-m", "pip", "install", "requests"], check=True)
    import requests

FFMPEG_ZIP_URL = "https://github.com/GyanD/codexffmpeg/releases/download/6.0/ffmpeg-6.0-essentials_build.zip"
LOCAL_DIR = os.path.join(Path.home(), "AppData", "Local", "DarKlinca", "ffmpeg")


def is_in_path(exe_name):
    return shutil.which(exe_name) is not None


def add_local_dir_to_path(local_dir):
    os.environ["PATH"] = local_dir + os.pathsep + os.environ.get("PATH", "")


def download_and_extract_ffmpeg(zip_url=FFMPEG_ZIP_URL, target_dir=LOCAL_DIR):
    os.makedirs(target_dir, exist_ok=True)
    zip_path = os.path.join(target_dir, "ffmpeg.zip")
    print("Descargando ffmpeg (puede tardar)...")
    with requests.get(zip_url, stream=True) as r:
        r.raise_for_status()
        with open(zip_path, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
    print("Extrayendo...")
    with zipfile.ZipFile(zip_path, "r") as z:
        z.extractall(target_dir)
    # Mover ejecutables a target_dir
    for root, dirs, files in os.walk(target_dir):
        for fname in files:
            if fname.lower().endswith('.exe'):
                src = os.path.join(root, fname)
                dst = os.path.join(target_dir, fname)
                if src != dst:
                    try:
                        shutil.move(src, dst)
                    except Exception:
                        shutil.copy(src, dst)
    try:
        os.remove(zip_path)
    except Exception:
        pass
    print("ffmpeg extraído en:", target_dir)
    add_local_dir_to_path(target_dir)


def ensure_ffplay_available():
    # 1) Si ya está en PATH -> ok
    if is_in_path("ffplay"):
        print("ffplay ya disponible en PATH ->", shutil.which("ffplay"))
        return True
    # 2) Verificar carpeta local
    ffplay_local = os.path.join(LOCAL_DIR, "ffplay.exe")
    ffmpeg_local = os.path.join(LOCAL_DIR, "ffmpeg.exe")
    if os.path.exists(ffplay_local) or os.path.exists(ffmpeg_local):
        add_local_dir_to_path(LOCAL_DIR)
        if is_in_path("ffplay"):
            print("ffplay encontrado en carpeta local:", shutil.which("ffplay"))
            return True
    # 3) Intentar descargar y extraer
    try:
        download_and_extract_ffmpeg()
        if is_in_path("ffplay"):
            print("ffplay disponible tras instalación ->", shutil.which("ffplay"))
            return True
    except Exception as e:
        print("Error descargando/instalando ffmpeg:", e)
    return False


def play_mp3(file_path):
    if not os.path.exists(file_path):
        raise FileNotFoundError(file_path)
    if not ensure_ffplay_available():
        raise RuntimeError("No se encontró ffplay/ffmpeg en PATH ni se pudo instalar automáticamente.")
    ffplay = shutil.which("ffplay")
    cmd = [ffplay, "-nodisp", "-autoexit", "-loglevel", "quiet", file_path]
    startupinfo = None
    if os.name == "nt":
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        proc = subprocess.Popen(cmd, startupinfo=startupinfo)
    else:
        proc = subprocess.Popen(cmd)
    return proc


if __name__ == "__main__":
    if len(sys.argv) > 1:
        path = sys.argv[1]
        print("Reproduciendo:", path)
        p = play_mp3(path)
        p.wait()
    else:
        ok = ensure_ffplay_available()
        print("ffplay disponible:", ok)
        if not ok:
            print("Si quieres que lo instale automáticamente, ejecuta de nuevo con permisos y conexión a internet.")