import os
import yt_dlp
from PyQt6.QtCore import QThread, pyqtSignal
from pathlib import Path


class YouTubeDownloadThread(QThread):
    progress_updated = pyqtSignal(str)
    download_finished = pyqtSignal(str, bool)
    
    def __init__(self, url, output_path):
        super().__init__()
        self.url = url
        self.output_path = output_path
        self.video_file = None
    
    def run(self):
        try:
            self.progress_updated.emit("📥 Iniciando descarga...")
            
            os.makedirs(self.output_path, exist_ok=True)
            
            ydl_opts = {
                'format': 'best[ext=mp4]/best',
                'outtmpl': os.path.join(self.output_path, '%(title)s.%(ext)s'),
                'quiet': False,
                'no_warnings': False,
                'progress_hooks': [self.progress_hook],
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(self.url, download=True)
                self.video_file = ydl.prepare_filename(info)
                self.progress_updated.emit(f"✓ Descarga completada: {info['title']}")
                self.download_finished.emit(self.video_file, True)
        
        except Exception as e:
            error_msg = f"❌ Error: {str(e)}"
            self.progress_updated.emit(error_msg)
            self.download_finished.emit("", False)
    
    def progress_hook(self, d):
        if d['status'] == 'downloading':
            percent = d.get('_percent_str', 'N/A')
            speed = d.get('_speed_str', 'N/A')
            self.progress_updated.emit(f"⬇️ {percent} - Velocidad: {speed}")
        elif d['status'] == 'finished':
            self.progress_updated.emit("📦 Finalizando descarga...")
