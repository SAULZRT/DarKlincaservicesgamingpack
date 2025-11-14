import sys
import os
import traceback
import ctypes
import hashlib
import base64
import json
import datetime
import logging
from functools import wraps
import inspect
import threading
import time
import subprocess
import re


class AuditLogger:
    def __init__(self, log_file="security_audit.log"):
        self.log_file = log_file
        self.logger = logging.getLogger("SecurityAudit")
        self.logger.setLevel(logging.INFO)
        
        handler = logging.FileHandler(log_file)
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)
    
    def log_action(self, action, details=None):
        message = f"ACTION: {action}"
        if details:
            message += f" | {details}"
        self.logger.info(message)
    
    def log_security_event(self, event_type, severity, details=None):
        message = f"SECURITY_EVENT: {event_type} [SEVERITY: {severity}]"
        if details:
            message += f" | {details}"
        self.logger.warning(message)
    
    def log_access(self, user, resource, access_type, success=True):
        status = "SUCCESS" if success else "FAILED"
        self.logger.info(f"ACCESS: {user} - {access_type} - {resource} [{status}]")


class EncryptionManager:
    ITERATIONS = 100000
    KEY_LENGTH = 32
    
    @staticmethod
    def derive_key(password, salt=None):
        if salt is None:
            salt = os.urandom(16)
        key = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, EncryptionManager.ITERATIONS, dklen=EncryptionManager.KEY_LENGTH)
        return key, salt
    
    @staticmethod
    def encrypt_data(data, password):
        try:
            if isinstance(data, str):
                data = data.encode()
            
            password_hash = hashlib.sha256(password.encode()).digest()
            encoded = base64.b64encode(data).decode()
            encrypted = base64.b64encode(password_hash.encode('latin-1') + encoded.encode()).decode()
            return encrypted
        except Exception as e:
            raise Exception(f"Encryption failed: {str(e)}")
    
    @staticmethod
    def decrypt_data(encrypted_data, password):
        try:
            encrypted_bytes = base64.b64decode(encrypted_data)
            password_hash = hashlib.sha256(password.encode()).digest()
            
            protected_data = encrypted_bytes[len(password_hash):]
            decoded = base64.b64decode(protected_data.decode())
            return decoded.decode()
        except Exception as e:
            raise Exception(f"Decryption failed: {str(e)}")
    
    @staticmethod
    def encrypt_file(file_path, password):
        try:
            with open(file_path, 'rb') as f:
                data = f.read()
            
            password_hash = hashlib.sha256(password.encode()).digest()
            encoded = base64.b64encode(data)
            
            encrypted_file = file_path + '.encrypted'
            with open(encrypted_file, 'wb') as f:
                f.write(password_hash + encoded)
            
            os.remove(file_path)
            return encrypted_file
        except Exception as e:
            raise Exception(f"File encryption failed: {str(e)}")
    
    @staticmethod
    def decrypt_file(encrypted_file, password, output_path=None):
        try:
            with open(encrypted_file, 'rb') as f:
                encrypted_bytes = f.read()
            
            password_hash = hashlib.sha256(password.encode()).digest()
            protected_data = encrypted_bytes[len(password_hash):]
            decrypted = base64.b64decode(protected_data)
            
            if output_path is None:
                output_path = encrypted_file.replace('.encrypted', '')
            
            with open(output_path, 'wb') as f:
                f.write(decrypted)
            
            return output_path
        except Exception as e:
            raise Exception(f"File decryption failed: {str(e)}")


class IntegrityChecker:
    @staticmethod
    def calculate_hash(file_path, algorithm='sha256'):
        hash_func = hashlib.new(algorithm)
        try:
            with open(file_path, 'rb') as f:
                for chunk in iter(lambda: f.read(4096), b''):
                    hash_func.update(chunk)
            return hash_func.hexdigest()
        except Exception as e:
            raise Exception(f"Hash calculation failed: {str(e)}")
    
    @staticmethod
    def verify_file_integrity(file_path, expected_hash, algorithm='sha256'):
        calculated_hash = IntegrityChecker.calculate_hash(file_path, algorithm)
        return calculated_hash == expected_hash
    
    @staticmethod
    def create_integrity_manifest(directory, algorithm='sha256'):
        manifest = {}
        try:
            for root, dirs, files in os.walk(directory):
                for file in files:
                    if file.endswith('.integrity'):
                        continue
                    file_path = os.path.join(root, file)
                    relative_path = os.path.relpath(file_path, directory)
                    manifest[relative_path] = IntegrityChecker.calculate_hash(file_path, algorithm)
            
            manifest_file = os.path.join(directory, '.integrity_manifest')
            with open(manifest_file, 'w') as f:
                json.dump(manifest, f, indent=2)
            
            return manifest_file
        except Exception as e:
            raise Exception(f"Manifest creation failed: {str(e)}")
    
    @staticmethod
    def verify_directory_integrity(directory, algorithm='sha256'):
        manifest_file = os.path.join(directory, '.integrity_manifest')
        
        if not os.path.exists(manifest_file):
            return False, "Manifest not found"
        
        try:
            with open(manifest_file, 'r') as f:
                manifest = json.load(f)
            
            modified_files = []
            missing_files = []
            
            for relative_path, expected_hash in manifest.items():
                file_path = os.path.join(directory, relative_path)
                
                if not os.path.exists(file_path):
                    missing_files.append(relative_path)
                else:
                    calculated_hash = IntegrityChecker.calculate_hash(file_path, algorithm)
                    if calculated_hash != expected_hash:
                        modified_files.append(relative_path)
            
            if modified_files or missing_files:
                return False, {
                    'modified': modified_files,
                    'missing': missing_files
                }
            
            return True, "All files verified"
        except Exception as e:
            return False, str(e)


class ProcessMonitor:
    SUSPICIOUS_PROCESSES = {
        'ollydbg', 'ida', 'radare2', 'gdb', 'lldb', 'windbg', 'x64dbg',
        'procmon', 'procexp', 'apimonitor', 'wireshark', 'fiddler',
        'cheat engine', 'httpdebugger', 'burp suite', 'frida', 'ghidra',
        'ida64', 'ida pro', 'disassembler', 'debugger', 'decompiler',
        'process hacker', 'autoruns', 'regshot', 'apitrace', 'strace',
        'ltrace', 'valgrind', 'perf', 'sysinternals'
    }
    
    @staticmethod
    def get_running_processes():
        try:
            if sys.platform == 'win32':
                import wmi
                c = wmi.WMI()
                processes = set()
                for process in c.Win32_Process():
                    if process.Name:
                        processes.add(process.Name.lower())
                return processes
        except:
            try:
                result = subprocess.run(['tasklist'], capture_output=True, text=True)
                processes = set()
                for line in result.stdout.split('\n'):
                    proc_name = line.split()[0].lower() if line.split() else ''
                    processes.add(proc_name)
                return processes
            except:
                pass
        return set()
    
    @staticmethod
    def detect_suspicious_processes():
        processes = ProcessMonitor.get_running_processes()
        detected = [p for p in processes if any(suspect in p for suspect in ProcessMonitor.SUSPICIOUS_PROCESSES)]
        
        if detected:
            SecurityManager.audit_logger.log_security_event(
                "Suspicious Processes Detected",
                "CRITICAL",
                f"Processes: {', '.join(detected[:5])}"
            )
            return True
        return False


class AdvancedAntiDebug:
    
    @staticmethod
    def detect_hardware_breakpoints():
        try:
            import ctypes
            if sys.platform == 'win32':
                kernel32 = ctypes.windll.kernel32
                return kernel32.GetLastError() != 0
        except:
            pass
        return False
    
    @staticmethod
    def detect_parent_process():
        try:
            if sys.platform == 'win32':
                import ctypes
                kernel32 = ctypes.windll.kernel32
                GetCurrentProcessId = kernel32.GetCurrentProcessId
                GetCurrentProcessId.restype = ctypes.c_ulong
                
                current_pid = GetCurrentProcessId()
                
                result = subprocess.run(
                    f'wmic process where processid={current_pid} get parentprocessid',
                    capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW
                )
                
                for line in result.stdout.split('\n'):
                    try:
                        ppid = int(line.strip())
                        parent_result = subprocess.run(
                            f'wmic process where processid={ppid} get name',
                            capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW
                        )
                        parent_name = parent_result.stdout.lower()
                        
                        debuggers = ['cmd', 'powershell', 'explorer', 'python']
                        for debugger in debuggers:
                            if debugger in parent_name:
                                return True
                    except:
                        pass
        except:
            pass
        return False
    
    @staticmethod
    def detect_ptrace():
        if sys.platform != 'win32':
            try:
                result = subprocess.run(['ps', '-o', 'stat=', '-p', str(os.getpid())],
                                      capture_output=True, text=True)
                if 'T' in result.stdout:
                    return True
            except:
                pass
        return False
    
    @staticmethod
    def detect_exception_handlers():
        try:
            raise Exception()
        except:
            import sys
            exc_type, exc_value, exc_tb = sys.exc_info()
            frame_count = 0
            f = exc_tb.tb_frame
            while f is not None:
                frame_count += 1
                f = f.f_back
            
            if frame_count > 15:
                return True
        return False
    
    @staticmethod
    def timing_analysis():
        start = time.time()
        a = 2 ** 100
        elapsed = time.time() - start
        
        if elapsed > 0.1:
            return True
        return False
    
    @staticmethod
    def check_null_references():
        try:
            obj = None
            _ = obj.method()
        except AttributeError:
            import sys
            if sys.exc_info()[2].tb_frame.f_code.co_name == 'check_null_references':
                return False
        except:
            return True
        return False


class CodeObfuscator:
    
    @staticmethod
    def obfuscate_variable_names(code):
        import random
        import string
        
        var_mapping = {}
        pattern = r'\b[a-zA-Z_][a-zA-Z0-9_]*\b'
        
        def replace_var(match):
            var = match.group()
            if var not in var_mapping and not var.isupper():
                var_mapping[var] = '_' + ''.join(random.choices(string.ascii_letters + string.digits, k=12))
            return var_mapping.get(var, var)
        
        obfuscated = re.sub(pattern, replace_var, code)
        return obfuscated, var_mapping
    
    @staticmethod
    def obfuscate_strings(code):
        string_pattern = r'["\']([^"\']*)["\']'
        
        def encode_string(match):
            original = match.group(1)
            encoded = base64.b64encode(original.encode()).decode()
            return f'__decode_str__("{encoded}")'
        
        return re.sub(string_pattern, encode_string, code)
    
    @staticmethod
    def add_junk_code(code, lines=5):
        junk = [
            '_ = 2 ** 100\n',
            'for _ in range(0): pass\n',
            'x = [i for i in range(0)]\n',
            '__import__("sys").exit if False else None\n',
            'def __dummy(): pass\n'
        ]
        
        lines_list = code.split('\n')
        import random
        
        for _ in range(min(lines, len(junk))):
            insert_pos = random.randint(0, len(lines_list))
            lines_list.insert(insert_pos, random.choice(junk).strip())
        
        return '\n'.join(lines_list)
    
    @staticmethod
    def hide_imports(code):
        import_pattern = r'^from\s+(\S+)\s+import\s+(.+)$|^import\s+(\S+)$'
        
        def hide_import(match):
            if match.group(1):
                module, items = match.group(1), match.group(2)
                return f'__import__("{module}") as _mod; {items} = getattr(_mod, "{items.split(",")[0].strip()}")'
            else:
                module = match.group(3)
                return f'{module} = __import__("{module}")'
        
        return re.sub(import_pattern, hide_import, code, flags=re.MULTILINE)


class SecurityManager:
    DEBUGGERS = {'pdb', 'ipdb', 'pudb', 'PyCharm', 'pydev', 'flake8', 'pytest'}
    audit_logger = AuditLogger()
    
    @staticmethod
    def detect_debugger():
        if hasattr(sys, 'gettrace') and sys.gettrace() is not None:
            SecurityManager.audit_logger.log_security_event(
                "Debugger Detected",
                "CRITICAL",
                "sys.gettrace() active"
            )
            return True
        
        for debugger in SecurityManager.DEBUGGERS:
            if debugger.lower() in sys.modules:
                SecurityManager.audit_logger.log_security_event(
                    "Debugger Detected",
                    "CRITICAL",
                    f"Module: {debugger}"
                )
                return True
        
        try:
            if 'pydevd' in sys.modules:
                SecurityManager.audit_logger.log_security_event(
                    "Debugger Detected",
                    "CRITICAL",
                    "PyCharm debugger detected"
                )
                return True
        except:
            pass
        
        return False
    
    @staticmethod
    def detect_decompiler():
        dangerous_modules = ['uncompyle6', 'decompyle3', 'pycdc', 'pycdas']
        for module in dangerous_modules:
            if module in sys.modules:
                SecurityManager.audit_logger.log_security_event(
                    "Decompiler Detected",
                    "CRITICAL",
                    f"Module: {module}"
                )
                return True
        return False
    
    @staticmethod
    def check_integrity():
        try:
            if hasattr(sys, 'modules') and len(sys.modules) > 1000:
                suspicious_modules = [m for m in sys.modules.keys() 
                                    if any(x in m.lower() for x in ['hook', 'inject', 'patch', 'dump'])]
                if suspicious_modules:
                    SecurityManager.audit_logger.log_security_event(
                        "Suspicious Modules Detected",
                        "HIGH",
                        f"Modules: {', '.join(suspicious_modules[:5])}"
                    )
                    return False
        except:
            pass
        return True
    
    @staticmethod
    def obfuscate_string(s):
        try:
            key = "DarKlinca_Security_Key_2024"
            encrypted = EncryptionManager.encrypt_data(s, key)
            return encrypted
        except:
            return base64.b64encode(s.encode()).decode()
    
    @staticmethod
    def deobfuscate_string(obf_s):
        try:
            key = "DarKlinca_Security_Key_2024"
            decrypted = EncryptionManager.decrypt_data(obf_s, key)
            return decrypted
        except:
            try:
                return base64.b64decode(obf_s).decode()
            except:
                return obf_s
    
    @staticmethod
    def init_protection():
        SecurityManager.audit_logger.log_action("System Initialization", "Security protection activated")
        
        if SecurityManager.detect_debugger():
            SecurityManager.audit_logger.log_security_event(
                "Application Termination",
                "CRITICAL",
                "Debugger detected during initialization"
            )
            print("DEBUG MODE DETECTADO - FINALIZANDO")
            sys.exit(1)
        
        if SecurityManager.detect_decompiler():
            SecurityManager.audit_logger.log_security_event(
                "Application Termination",
                "CRITICAL",
                "Decompiler detected during initialization"
            )
            print("DECOMPILADOR DETECTADO - FINALIZANDO")
            sys.exit(1)
        
        if not SecurityManager.check_integrity():
            SecurityManager.audit_logger.log_security_event(
                "Application Termination",
                "CRITICAL",
                "System integrity check failed"
            )
            print("MODIFICACIÓN DEL SISTEMA DETECTADA - FINALIZANDO")
            sys.exit(1)
        
        if ProcessMonitor.detect_suspicious_processes():
            SecurityManager.audit_logger.log_security_event(
                "Application Termination",
                "CRITICAL",
                "Suspicious processes detected during initialization"
            )
            print("HERRAMIENTAS DE ANÁLISIS DETECTADAS - FINALIZANDO")
            sys.exit(1)
        
        if AdvancedAntiDebug.detect_hardware_breakpoints():
            SecurityManager.audit_logger.log_security_event(
                "Application Termination",
                "CRITICAL",
                "Hardware breakpoints detected"
            )
            sys.exit(1)
        
        if AdvancedAntiDebug.detect_parent_process():
            SecurityManager.audit_logger.log_security_event(
                "Application Termination",
                "CRITICAL",
                "Suspicious parent process detected"
            )
            sys.exit(1)
        
        if AdvancedAntiDebug.timing_analysis():
            SecurityManager.audit_logger.log_security_event(
                "Application Termination",
                "CRITICAL",
                "Timing analysis attack detected"
            )
            sys.exit(1)
        
        SecurityManager.start_continuous_monitoring()
    
    @staticmethod
    def start_continuous_monitoring():
        monitor_thread = threading.Thread(target=SecurityManager._monitor_loop, daemon=True)
        monitor_thread.start()
    
    @staticmethod
    def _monitor_loop():
        while True:
            try:
                if SecurityManager.detect_debugger():
                    print("ATAQUE DETECTADO - FINALIZANDO")
                    sys.exit(1)
                
                if ProcessMonitor.detect_suspicious_processes():
                    print("HERRAMIENTA DETECTADA - FINALIZANDO")
                    sys.exit(1)
                
                if AdvancedAntiDebug.detect_parent_process():
                    sys.exit(1)
                
                time.sleep(2)
            except:
                pass
    
    @staticmethod
    def protect_function(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            func_name = func.__name__
            SecurityManager.audit_logger.log_action(f"Function Call", f"Function: {func_name}")
            
            if SecurityManager.detect_debugger():
                SecurityManager.audit_logger.log_security_event(
                    "Unauthorized Access Attempt",
                    "HIGH",
                    f"Debugger detected during function execution: {func_name}"
                )
                raise Exception("Operación no permitida")
            
            if ProcessMonitor.detect_suspicious_processes():
                SecurityManager.audit_logger.log_security_event(
                    "Unauthorized Access Attempt",
                    "HIGH",
                    f"Suspicious processes during function: {func_name}"
                )
                raise Exception("Operación no permitida")
            
            if AdvancedAntiDebug.detect_hardware_breakpoints():
                raise Exception("Operación no permitida")
            
            try:
                result = func(*args, **kwargs)
                SecurityManager.audit_logger.log_action(f"Function Completed", f"Function: {func_name}")
                return result
            except Exception as e:
                if 'traceback' in str(e).lower():
                    SecurityManager.audit_logger.log_security_event(
                        "Suspicious Operation",
                        "MEDIUM",
                        f"Traceback access attempted in: {func_name}"
                    )
                    raise Exception("Acceso denegado")
                raise
        return wrapper


def secure_string(s):
    return SecurityManager.obfuscate_string(s)


def unsecure_string(s):
    return SecurityManager.deobfuscate_string(s)


class AntiDump:
    
    @staticmethod
    def protect_all():
        try:
            if sys.platform == 'win32':
                try:
                    kernel32 = ctypes.windll.kernel32
                    kernel32.SetProcessMitigationPolicy(0, 1, 8)
                except:
                    pass
        except:
            pass
    
    @staticmethod
    def check_frame_access():
        frame = inspect.currentframe()
        caller_frame = frame.f_back
        
        suspicious_patterns = ['dump', 'extract', 'decompile', 'marshal', 'pickle']
        
        try:
            caller_code = caller_frame.f_code
            if any(pattern in caller_code.co_name.lower() for pattern in suspicious_patterns):
                SecurityManager.audit_logger.log_security_event(
                    "Frame Access Attempt",
                    "MEDIUM",
                    f"Suspicious frame access pattern detected"
                )
                return False
        except:
            pass
        
        return True
