import sys
import time
import hashlib
import os
from PyQt6.QtCore import QThread, pyqtSignal


class KeyAuthValidator(QThread):
    status_changed = pyqtSignal(bool, str, str, str)
    license_expired_signal = pyqtSignal()  # Nueva señal para expiración de licencia
    
    def __init__(self, app_name, owner_id, version):
        super().__init__()
        self.app_name = app_name
        self.owner_id = owner_id
        self.version = version
        self.keyauth_api = None
        self.running = True
        self.is_valid = False
        self.username = ""
        self.user_data = None
    
    def get_checksum(self):
        try:
            md5_hash = hashlib.md5()
            with open(sys.argv[0], "rb") as f:
                md5_hash.update(f.read())
            return md5_hash.hexdigest()
        except Exception as e:
            print(f"Checksum error: {e}")
            return ""
    
    def ensure_initialized(self):
        if self.keyauth_api is None:
            try:
                from keyauth import api
                hash_to_check = self.get_checksum()
                self.keyauth_api = api(
                    name=self.app_name,
                    ownerid=self.owner_id,
                    version=self.version,
                    hash_to_check=hash_to_check
                )
                return True
            except SystemExit as e:
                print(f"KeyAuth SystemExit: {e}")
                return False
            except Exception as e:
                error_str = str(e).lower()
                print(f"KeyAuth initialization error: {e}")
                if "connection" in error_str or "timeout" in error_str:
                    print("Connection issue - check internet or server status")
                elif "invalid" in error_str and "owner" in error_str:
                    print("Invalid credentials - check ownerid and app name in main.py")
                elif "doesn't exist" in error_str:
                    print("App doesn't exist in KeyAuth - check configuration")
                return False
        return True
    
    def run(self):
        while self.running:
            try:
                if self.username and self.keyauth_api:
                    try:
                        is_valid = self.keyauth_api.check()
                        
                        if is_valid:
                            self.is_valid = True
                            self.user_data = self.keyauth_api.user_data
                            expires = getattr(self.user_data, 'expires', '')
                            self.status_changed.emit(True, self.username, "✓ Pro", expires)
                        else:
                            # Si la licencia ya no es válida y antes sí lo era, cerrar sesión
                            if self.is_valid:
                                self.logout()  # Forzar cierre de sesión si la licencia caduca
                                self.license_expired_signal.emit() # Emitir señal de expiración
                            self.is_valid = False
                            self.status_changed.emit(False, self.username, "❌ Licencia inválida", "")
                    except Exception as check_error:
                        print(f"KeyAuth check error: {check_error}")
                        # Si hay un error de conexión y la licencia estaba activa, cerrar sesión
                        if self.is_valid:
                            self.logout() # Forzar cierre de sesión por error de conexión si estaba logueado
                            self.license_expired_signal.emit() # Emitir señal de expiración
                        self.is_valid = False
                        self.status_changed.emit(False, self.username, "⚠️ Error de conexión")
                
                time.sleep(20)  # Verificar cada 20 segundos
                
            except Exception as e:
                print(f"Thread error: {e}")
                time.sleep(20)
    
    def login(self, username, password, code=""):
        try:
            if not self.ensure_initialized():
                return False, "Error al conectar con KeyAuth - verifica tu conexión de internet"
            
            try:
                self.keyauth_api.login(username, password, code)
                self.username = username
                self.user_data = self.keyauth_api.user_data
                self.is_valid = True
                expires = getattr(self.user_data, 'expires', '')
                self.status_changed.emit(True, username, "✓ Pro", expires)
                return True, "Sesión iniciada correctamente"
            except SystemExit as se:
                print(f"SystemExit during login: {se}")
                return False, "Credenciales inválidas o error del servidor"
        except Exception as e:
            error_msg = str(e)
            print(f"Login exception: {error_msg}")
            if "connection" in error_msg.lower():
                return False, "Error de conexión - verifica tu internet"
            elif "invalid" in error_msg.lower() or "tampered" in error_msg.lower():
                return False, "Credenciales inválidas"
            return False, error_msg
    
    def register(self, username, password, license_key):
        try:
            if not self.ensure_initialized():
                return False, "Error al conectar con KeyAuth - verifica tu conexión de internet"
            
            try:
                self.keyauth_api.register(username, password, license_key)
                self.username = username
                self.user_data = self.keyauth_api.user_data
                self.is_valid = True
                expires = getattr(self.user_data, 'expires', '')
                self.status_changed.emit(True, username, "✓ Pro", expires)
                return True, "Registro completado correctamente"
            except SystemExit as se:
                print(f"SystemExit during register: {se}")
                return False, "Datos de registro inválidos o licencia ya usada"
        except Exception as e:
            error_msg = str(e)
            print(f"Register exception: {error_msg}")
            if "connection" in error_msg.lower():
                return False, "Error de conexión - verifica tu internet"
            elif "already" in error_msg.lower() or "used" in error_msg.lower():
                return False, "Licencia ya ha sido usada"
            return False, error_msg
    
    def license_only(self, license_key, code=""):
        try:
            if not self.ensure_initialized():
                return False, "Error al conectar con KeyAuth - verifica tu conexión de internet"
            
            try:
                self.keyauth_api.license(license_key, code)
                self.username = self.keyauth_api.user_data.username
                self.user_data = self.keyauth_api.user_data
                self.is_valid = True
                expires = getattr(self.user_data, 'expires', '')
                self.status_changed.emit(True, self.username, "✓ Pro", expires)
                return True, "Licencia activada correctamente"
            except SystemExit as se:
                print(f"SystemExit during license: {se}")
                return False, "Licencia inválida, expirada o ya usada"
        except Exception as e:
            error_msg = str(e)
            print(f"License exception: {error_msg}")
            if "connection" in error_msg.lower():
                return False, "Error de conexión - verifica tu internet"
            elif "invalid" in error_msg.lower() or "expired" in error_msg.lower():
                return False, "Licencia inválida o expirada"
            return False, error_msg
    
    def license_validate(self, license_key, code=""):
        return self.license_only(license_key, code)
    
    def logout(self):
        self.is_valid = False
        self.username = ""
        self.user_data = None
        self.status_changed.emit(False, "", "👤 Inicia sesión", "")
    
    def stop(self):
        self.running = False
