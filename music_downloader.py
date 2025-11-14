import os
import shutil
from PyQt6.QtCore import QThread, pyqtSignal
import yt_dlp
from pathlib import Path
import requests # Importar la librería requests
import zipfile # Para descomprimir archivos ZIP
import io # Para trabajar con streams de bytes

class MusicDownloadThread(QThread):
    progress_updated = pyqtSignal(str)
    download_finished = pyqtSignal(str, bool)

    def __init__(self, url, save_path):
        super().__init__()
        self.url = url
        self.save_path = save_path

    def run(self):
        try:
            os.makedirs(self.save_path, exist_ok=True)
            
            ydl_opts = {
                'format': 'bestaudio/best',
                'noplaylist': True,
                'ignoreerrors': True,
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }],
                'outtmpl': os.path.join(self.save_path, '%(title)s'),
                'progress_hooks': [self.progress_hook],
                'quiet': True,
                'no_warnings': True,
                'ffmpeg_location': self.get_ffmpeg_path(),
                'postprocessor_args': {
                    'ffmpeg': ['-loglevel', 'error']
                }
            }
            
            ffmpeg_path_result = self.get_ffmpeg_path()
            if not ffmpeg_path_result:
                self.progress_updated.emit("ERROR: FFmpeg no encontrado. La conversión a MP3 fallará. Asegúrate de que FFmpeg esté instalado y accesible en tu PATH o en AppData/Local/DarKlinca/ffmpeg.")
            else:
                self.progress_updated.emit(f"FFmpeg encontrado en: {ffmpeg_path_result}")

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(self.url, download=True)
                self.process_downloaded_file(info)

        except Exception as e:
            error_message = f"Error inesperado durante la descarga: {str(e)}"
            self.progress_updated.emit(error_message)
            self.download_finished.emit("", False)
    
    def process_downloaded_file(self, info, playlist_title=None):
        if 'title' not in info:
            self.progress_updated.emit("Error: No se encontró el título del archivo.")
            self.download_finished.emit("", False)
            return

        sanitized_title = self.sanitize_filename(info['title'])
        mp3_file_path = os.path.join(self.save_path, sanitized_title + ".mp3")
        
        if os.path.exists(mp3_file_path):
            self.download_finished.emit(mp3_file_path, True)
            self.progress_updated.emit(f"Archivo encontrado: {mp3_file_path}")
        else:
            self.progress_updated.emit(f"Buscando archivo: {mp3_file_path}")
            found = False
            
            for ext in [".mp3", ".webm.mp3", ".m4a.mp3", ".ogg.mp3", ".mp4.mp3"]:
                potential_path = os.path.join(self.save_path, sanitized_title + ext)
                if os.path.exists(potential_path):
                    self.download_finished.emit(potential_path, True)
                    self.progress_updated.emit(f"Archivo encontrado con extensión: {potential_path}")
                    found = True
                    break
            
            if not found:
                self.progress_updated.emit(f"Error: No se encontró el archivo MP3 convertido.")
                self.download_finished.emit("", False)

    def sanitize_filename(self, filename):
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            filename = filename.replace(char, '_')
        return filename

    def download_and_extract_ffmpeg(self):
        self.progress_updated.emit("Descargando FFmpeg, esto puede tardar un momento...")
        ffmpeg_url = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-full.zip" # Enlace a una versión ZIP de FFmpeg
        target_dir = os.path.join(Path.home(), "AppData", "Local", "DarKlinca", "ffmpeg")
        os.makedirs(target_dir, exist_ok=True)

        try:
            response = requests.get(ffmpeg_url, stream=True)
            response.raise_for_status() # Lanza una excepción para errores HTTP

            total_size = int(response.headers.get('content-length', 0))
            bytes_downloaded = 0
            
            temp_zip_path = os.path.join(target_dir, "ffmpeg_temp.zip")
            with open(temp_zip_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
                    bytes_downloaded += len(chunk)
                    progress = (bytes_downloaded / total_size) * 100 if total_size else 0
                    self.progress_updated.emit(f"Descargando FFmpeg: {progress:.1f}%")

            self.progress_updated.emit("Extrayendo FFmpeg...")
            with zipfile.ZipFile(temp_zip_path, 'r') as zip_ref:
                for member in zip_ref.namelist():
                    if member.endswith(('ffmpeg.exe', 'ffplay.exe', 'ffprobe.exe')):
                        filename = os.path.basename(member)
                        source = zip_ref.open(member)
                        target = open(os.path.join(target_dir, filename), "wb")
                        with source, target:
                            shutil.copyfileobj(source, target)
                
            os.remove(temp_zip_path) # Eliminar el archivo ZIP temporal

            self.progress_updated.emit("FFmpeg descargado y configurado exitosamente.")
            return True
        except Exception as e:
            self.progress_updated.emit(f"Error al descargar o extraer FFmpeg: {str(e)}")
            return False

    def get_ffmpeg_path(self):
        local_dir = os.path.join(Path.home(), "AppData", "Local", "DarKlinca", "ffmpeg")
        ffmpeg_local = os.path.join(local_dir, "ffmpeg.exe")
        
        if os.path.exists(ffmpeg_local):
            return local_dir
        
        ffmpeg_path = shutil.which('ffmpeg')
        if ffmpeg_path:
            return os.path.dirname(ffmpeg_path)

        # Si no se encuentra en PATH ni en AppData, intentar descargarlo
        self.progress_updated.emit("FFmpeg no encontrado. Intentando descargar...")
        if self.download_and_extract_ffmpeg():
            # Después de la descarga, intentar obtener la ruta de nuevo
            ffmpeg_local_after_download = os.path.join(local_dir, "ffmpeg.exe")
            if os.path.exists(ffmpeg_local_after_download):
                return local_dir # Retorna el directorio local donde se descargó

        return None

    def progress_hook(self, d):
        status = d.get('status')
        # Evitar múltiples eventos no informativos
        if status == 'downloading':
            downloaded = d.get('downloaded_bytes') or 0
            total = d.get('total_bytes') or d.get('total_bytes_estimate') or 0
            
            # Añadir información sobre el video actual si es parte de una playlist
            video_idx = d.get('__progress_hooks_count', 0) # Índice del video actual (1-basado)
            total_videos = d.get('_total_videos', 0) # Total de videos en la playlist
            
            playlist_info = f" (Video {video_idx}/{total_videos})" if total_videos > 1 else ""

            if total > 0:
                percent = (downloaded / total) * 100
                self.progress_updated.emit(f"Descargando: {percent:.1f}%{playlist_info}")
            else:
                # mostrar velocidad o tamaño si está disponible
                speed = d.get('speed')
                if speed:
                    self.progress_updated.emit(f"Descargando: {speed/1024:.1f} KB/s")
                else:
                    self.progress_updated.emit("Descargando...")

        elif status == 'finished':
            # descarga terminada, comenzando conversión
            self.progress_updated.emit("Convirtiendo a MP3...")
        elif status == 'error':
            self.progress_updated.emit("Error durante la descarga")