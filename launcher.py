import json
import subprocess
from pathlib import Path
from datetime import datetime
from typing import List, Dict
from difflib import SequenceMatcher
import os


class GameLauncher:
    def __init__(self):
        self.games = []
        self.config_file = Path("games_config.json")
        self.load_games()

    def load_games(self):
        if self.config_file.exists():
            with open(self.config_file, 'r') as f:
                self.games = json.load(f)

    def save_games(self):
        with open(self.config_file, 'w') as f:
            json.dump(self.games, f, indent=2)

    def add_game(self, name: str, path: str, icon: str = ""):
        game = {
            "name": name,
            "path": path,
            "icon": icon,
            "playtime": 0,
            "last_played": None
        }
        self.games.append(game)
        self.save_games()

    def launch_game(self, index: int):
        if 0 <= index < len(self.games):
            game = self.games[index]
            try:
                subprocess.Popen(game["path"])
                game["last_played"] = datetime.now().isoformat()
                game["playtime"] += 1
                self.save_games()
                return True
            except Exception as e:
                return False
        return False

    def get_games(self) -> List[Dict]:
        return self.games

    def delete_game(self, index: int):
        if 0 <= index < len(self.games):
            self.games.pop(index)
            self.save_games()
    
    def similarity(self, a: str, b: str) -> float:
        a = a.lower().replace(".exe", "").replace("_", " ").replace("-", " ")
        b = b.lower().replace(".exe", "").replace("_", " ").replace("-", " ")
        return SequenceMatcher(None, a, b).ratio()
    
    def search_exe_files(self, game_name: str) -> List[tuple]:
        import time
        search_paths = [
            Path.home() / "Desktop",
            Path.home() / "Documents",
            Path.home() / "Downloads",
        ]
        
        found_games = []
        max_files_scanned = 200
        max_time_seconds = 10
        files_scanned = 0
        start_time = time.time()
        
        def should_continue():
            return (files_scanned < max_files_scanned and 
                   len(found_games) < 10 and
                   time.time() - start_time < max_time_seconds)
        
        for search_path in search_paths:
            if not should_continue():
                break
                
            if not search_path.exists():
                continue
            
            try:
                # Buscar en el directorio raíz primero
                try:
                    exe_files = list(search_path.glob("*.exe"))
                    for exe_file in exe_files[:50]:  # Limitar archivos en raíz
                        if not should_continue():
                            break
                            
                        files_scanned += 1
                        try:
                            filename = exe_file.stem
                            similarity_score = self.similarity(game_name, filename)
                            
                            if similarity_score > 0.4:  # Bajar umbral para más resultados
                                found_games.append((str(exe_file), filename, similarity_score))
                        except (OSError, ValueError, AttributeError):
                            continue
                except (PermissionError, OSError):
                    pass
                
                # Buscar en subdirectorios (limitado)
                if not should_continue():
                    break
                    
                try:
                    subdirs = [d for d in search_path.iterdir() if d.is_dir()][:10]  # Máximo 10 subdirectorios
                    for subdir in subdirs:
                        if not should_continue():
                            break
                            
                        try:
                            exe_files = list(subdir.glob("*.exe"))[:20]  # Máximo 20 por subdirectorio
                            for exe_file in exe_files:
                                if not should_continue():
                                    break
                                    
                                files_scanned += 1
                                try:
                                    filename = exe_file.stem
                                    similarity_score = self.similarity(game_name, filename)
                                    
                                    if similarity_score > 0.4:
                                        found_games.append((str(exe_file), filename, similarity_score))
                                except (OSError, ValueError, AttributeError):
                                    continue
                        except (PermissionError, OSError, TimeoutError):
                            continue
                except (PermissionError, OSError):
                    continue
                    
            except (PermissionError, OSError, TimeoutError, Exception):
                continue
            
            if len(found_games) >= 10:
                break
        
        found_games.sort(key=lambda x: x[2], reverse=True)
        return found_games[:5]
