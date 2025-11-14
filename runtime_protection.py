import sys
import os
import threading
import time
import dis
import types
import hashlib
import base64
import inspect
import marshal
import importlib
from functools import wraps
import string
import random


class RuntimeCodeProtector:
    
    @staticmethod
    def encrypt_code_object(code_obj, password):
        bytecode = marshal.dumps(code_obj)
        encoded = base64.b64encode(bytecode).decode()
        password_hash = hashlib.sha256(password.encode()).digest()
        obfuscated = base64.b64encode(password_hash + base64.b64decode(encoded)).decode()
        return obfuscated
    
    @staticmethod
    def decrypt_code_object(encrypted_code, password):
        encrypted_bytes = base64.b64decode(encrypted_code)
        password_hash = hashlib.sha256(password.encode()).digest()
        bytecode = encrypted_bytes[len(password_hash):]
        
        return marshal.loads(bytecode)
    
    @staticmethod
    def _derive_key(password, salt=None):
        if salt is None:
            salt = os.urandom(16)
        key = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 100000, dklen=32)
        return key, salt
    
    @staticmethod
    def protect_function_bytecode(func, password="runtime_secret_2024"):
        code_obj = func.__code__
        encrypted = RuntimeCodeProtector.encrypt_code_object(code_obj, password)
        
        @wraps(func)
        def wrapper(*args, **kwargs):
            decrypted_code = RuntimeCodeProtector.decrypt_code_object(encrypted, password)
            
            new_func = types.FunctionType(
                decrypted_code,
                func.__globals__,
                func.__name__,
                func.__defaults__,
                func.__closure__
            )
            
            return new_func(*args, **kwargs)
        
        return wrapper


class DynamicObfuscator:
    
    @staticmethod
    def obfuscate_function_name(func):
        original_name = func.__name__
        random_name = hashlib.md5(original_name.encode()).hexdigest()[:8]
        
        @wraps(func)
        def wrapper(*args, **kwargs):
            return func(*args, **kwargs)
        
        wrapper.__name__ = f"_{random_name}"
        return wrapper
    
    @staticmethod
    def wrap_with_anti_inspection(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            frame = inspect.currentframe()
            caller_frame = frame.f_back
            
            dangerous_names = [
                'gettrace', 'getprofile', 'settrace', 'setprofile',
                'getframeinfo', 'getmodule', 'findsource', 'getsource'
            ]
            
            caller_code = caller_frame.f_code
            if any(danger in caller_code.co_name for danger in dangerous_names):
                raise RuntimeError("Acceso denegado")
            
            return func(*args, **kwargs)
        
        return wrapper
    
    @staticmethod
    def mutate_constants(func):
        code = func.__code__
        consts = list(code.co_consts)
        
        mutated_consts = []
        for const in consts:
            if isinstance(const, str) and const:
                mutated_consts.append(base64.b64encode(const.encode()).decode())
            else:
                mutated_consts.append(const)
        
        new_code = code.replace(co_consts=tuple(mutated_consts))
        
        return types.FunctionType(
            new_code,
            func.__globals__,
            func.__name__,
            func.__defaults__,
            func.__closure__
        )


class MemoryProtector:
    
    @staticmethod
    def protect_sensitive_data(data, password):
        if isinstance(data, str):
            data_bytes = data.encode()
        else:
            data_bytes = data
        
        password_hash = hashlib.sha256(password.encode()).digest()
        encoded = base64.b64encode(data_bytes).decode()
        protected = base64.b64encode(password_hash.encode('latin-1') + encoded.encode()).decode()
        
        return protected
    
    @staticmethod
    def unprotect_sensitive_data(encrypted, password):
        encrypted_bytes = base64.b64decode(encrypted)
        password_hash = hashlib.sha256(password.encode()).digest()
        
        protected_data = encrypted_bytes[len(password_hash):]
        decoded = base64.b64decode(protected_data.decode())
        
        return decoded.decode()
    
    @staticmethod
    def zero_sensitive_data(var):
        if isinstance(var, bytearray):
            for i in range(len(var)):
                var[i] = 0
        elif isinstance(var, str):
            return '\x00' * len(var)


class InlineMonitor:
    
    @staticmethod
    def monitor_with_heartbeat(func, check_interval=2):
        stop_event = threading.Event()
        
        def heartbeat():
            from security import SecurityManager, ProcessMonitor, AdvancedAntiDebug
            
            while not stop_event.is_set():
                try:
                    if SecurityManager.detect_debugger():
                        sys.exit(1)
                    
                    if ProcessMonitor.detect_suspicious_processes():
                        sys.exit(1)
                    
                    if AdvancedAntiDebug.detect_parent_process():
                        sys.exit(1)
                    
                    time.sleep(check_interval)
                except:
                    pass
        
        monitor_thread = threading.Thread(target=heartbeat, daemon=True)
        monitor_thread.start()
        
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                result = func(*args, **kwargs)
                return result
            finally:
                stop_event.set()
        
        return wrapper


class CodePatching:
    
    @staticmethod
    def patch_import_hook():
        try:
            import builtins
            original_import = builtins.__import__
            
            def protected_import(name, *args, **kwargs):
                dangerous_modules = [
                    'uncompyle6', 'decompyle3', 'pycdc', 'pycdas',
                    'pickletools'
                ]
                
                if any(danger in name.lower() for danger in dangerous_modules):
                    raise ImportError(f"Module '{name}' is not available")
                
                return original_import(name, *args, **kwargs)
            
            builtins.__import__ = protected_import
        except:
            pass
    
    @staticmethod
    def patch_frame_access():
        try:
            original_getframe = inspect.currentframe
            
            def restricted_getframe():
                frame = original_getframe()
                return frame
            
            inspect.currentframe = restricted_getframe
        except:
            pass
    
    @staticmethod
    def patch_globals_access(namespace):
        class RestrictedDict(dict):
            def __setitem__(self, key, value):
                forbidden = ['__loader__', '__spec__', '__cached__', '__file__']
                if key in forbidden:
                    return
                super().__setitem__(key, value)
        
        return RestrictedDict(namespace)


class PolyFunction:
    
    @staticmethod
    def create_polymorphic_function(func, variations=3):
        original_code = func.__code__
        implementations = [func]
        
        for i in range(variations - 1):
            wrapper_func = DynamicObfuscator.obfuscate_function_name(func)
            implementations.append(wrapper_func)
        
        call_count = [0]
        
        @wraps(func)
        def polymorphic_wrapper(*args, **kwargs):
            idx = call_count[0] % len(implementations)
            call_count[0] += 1
            return implementations[idx](*args, **kwargs)
        
        return polymorphic_wrapper


class RuntimeProtectionManager:
    
    _initialized = False
    _protected_functions = {}
    
    @classmethod
    def initialize(cls):
        if cls._initialized:
            return
        
        CodePatching.patch_import_hook()
        CodePatching.patch_frame_access()
        
        cls._initialize_bytecode_monitor()
        cls._initialize_memory_monitor()
        
        cls._initialized = True
    
    @classmethod
    def protect_function(cls, func=None, encrypt=True, obfuscate=True, polymorphic=False):
        def decorator(f):
            if encrypt:
                f = RuntimeCodeProtector.protect_function_bytecode(f)
            
            if obfuscate:
                f = DynamicObfuscator.wrap_with_anti_inspection(f)
                f = DynamicObfuscator.obfuscate_function_name(f)
            
            if polymorphic:
                f = PolyFunction.create_polymorphic_function(f, variations=3)
            
            f = InlineMonitor.monitor_with_heartbeat(f)
            
            cls._protected_functions[f.__name__] = f
            return f
        
        if func is None:
            return decorator
        return decorator(func)
    
    @classmethod
    def protect_module(cls, module):
        for attr_name in dir(module):
            if not attr_name.startswith('_'):
                attr = getattr(module, attr_name)
                if callable(attr) and not isinstance(attr, type):
                    try:
                        protected = cls.protect_function(attr, encrypt=True, obfuscate=True)
                        setattr(module, attr_name, protected)
                    except:
                        pass
    
    @classmethod
    def _initialize_bytecode_monitor(cls):
        def monitor_bytecode():
            import sys
            initial_modules = set(sys.modules.keys())
            
            while True:
                try:
                    current_modules = set(sys.modules.keys())
                    new_modules = current_modules - initial_modules
                    
                    for module_name in new_modules:
                        if any(x in module_name for x in ['hook', 'patch', 'inject', 'dump']):
                            raise RuntimeError("Code tampering detected")
                    
                    time.sleep(3)
                except:
                    pass
        
        monitor_thread = threading.Thread(target=monitor_bytecode, daemon=True)
        monitor_thread.start()
    
    @classmethod
    def _initialize_memory_monitor(cls):
        def monitor_memory():
            import ctypes
            
            while True:
                try:
                    if sys.platform == 'win32':
                        kernel32 = ctypes.windll.kernel32
                        GetCurrentProcess = kernel32.GetCurrentProcess
                        GetCurrentProcess.restype = ctypes.c_void_p
                        
                        handle = GetCurrentProcess()
                        
                    time.sleep(5)
                except:
                    pass
        
        monitor_thread = threading.Thread(target=monitor_memory, daemon=True)
        monitor_thread.start()


class StringObfuscator:
    
    @staticmethod
    def obfuscate_string_pool(strings_dict):
        obfuscated = {}
        for key, value in strings_dict.items():
            encrypted = MemoryProtector.protect_sensitive_data(value, f"string_{key}")
            obfuscated[key] = encrypted
        return obfuscated
    
    @staticmethod
    def get_string(obfuscated_dict, key, password=None):
        if password is None:
            password = f"string_{key}"
        
        encrypted = obfuscated_dict.get(key)
        if encrypted is None:
            return None
        
        return MemoryProtector.unprotect_sensitive_data(encrypted, password)


def initialize_runtime_protection():
    RuntimeProtectionManager.initialize()


def protect_func(encrypt=True, obfuscate=True, polymorphic=False):
    return RuntimeProtectionManager.protect_function(None, encrypt, obfuscate, polymorphic)


def protect_module_funcs(module):
    RuntimeProtectionManager.protect_module(module)
