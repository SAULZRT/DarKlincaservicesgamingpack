# 🔐 Sistema de Protección en Tiempo Real (Runtime Protection)

Un módulo avanzado que protege tu código Python en tiempo de ejecución con ofuscación dinámica, encriptación de bytecode y monitoreo continuo.

## 📋 Características

### 1. **Encriptación de Bytecode en Tiempo Real**
```python
from runtime_protection import protect_func

@protect_func(encrypt=True)
def sensitive_function():
    return "secret_data"
```
- Encripta el código máquina Python (bytecode)
- Se desencripta solo cuando se ejecuta
- No se puede analizar estáticamente

### 2. **Ofuscación Dinámica**
```python
@protect_func(obfuscate=True)
def my_function():
    pass
```
- Cambia nombres de funciones aleatoriamente
- Previene inspección de código
- Bloquea acceso a frames

### 3. **Funciones Polimórficas**
```python
@protect_func(polymorphic=True)
def validate_license(key):
    return key.startswith("KEY_")
```
- Cada llamada cambia la implementación interna
- Imposible patching de funciones
- Difícil crear hooks

### 4. **Protección de Strings**
```python
from runtime_protection import StringObfuscator

strings = {
    'api_key': 'secret_key_12345',
    'endpoint': 'https://api.example.com'
}

obfuscated = StringObfuscator.obfuscate_string_pool(strings)
api_key = StringObfuscator.get_string(obfuscated, 'api_key')
```
- Encripta strings sensibles
- Se desencriptan bajo demanda
- No visible en análisis de memoria

### 5. **Protección de Datos Sensibles en Memoria**
```python
from runtime_protection import MemoryProtector

password = "my_password"
encrypted = MemoryProtector.protect_sensitive_data(password, "secret")
decrypted = MemoryProtector.unprotect_sensitive_data(encrypted, "secret")
```
- Encriptación AES-256
- Datos protegidos en memoria
- Zeroing automático disponible

### 6. **Monitoreo Continuo**
```python
@protect_func(encrypt=True, obfuscate=True)
def protected_function():
    pass
```
- Monitoreo de debuggers activo
- Detección de procesos sospechosos
- Verificación de integridad
- Ejecuta en threads daemon

## 🚀 Uso Completo

### Inicialización Automática
El módulo se inicializa automáticamente en `main.py`:

```python
from runtime_protection import initialize_runtime_protection

initialize_runtime_protection()
```

### Proteger Funciones Individuales
```python
from runtime_protection import protect_func

@protect_func(encrypt=True, obfuscate=True, polymorphic=True)
def authenticate(username, password):
    return verify_credentials(username, password)
```

### Proteger Módulos Completos
```python
from runtime_protection import RuntimeProtectionManager
import my_module

RuntimeProtectionManager.protect_module(my_module)
```

### Combo Completo (Máxima Protección)
```python
@protect_func(encrypt=True, obfuscate=True, polymorphic=True)
def critical_operation(data):
    protected_data = MemoryProtector.protect_sensitive_data(
        data, 
        "operation_key"
    )
    return process_secure(protected_data)
```

## 🔒 Niveles de Protección

### Nivel 1: Encriptación Básica
```python
@protect_func(encrypt=True)
def function1():
    pass
```
- Ofuscación del bytecode
- Desencriptación en runtime
- Performance: Normal

### Nivel 2: Obfuscación
```python
@protect_func(encrypt=True, obfuscate=True)
def function2():
    pass
```
- + Inspección bloqueada
- + Acceso a frames restringido
- Performance: Muy bueno

### Nivel 3: Polimorfismo
```python
@protect_func(encrypt=True, obfuscate=True, polymorphic=True)
def function3():
    pass
```
- + Cambio dinámico de implementación
- + Anti-patching
- Performance: Bueno
- Código crítico: RECOMENDADO

## 🛡️ Monitoreo en Tiempo Real

El sistema monitorea constantemente:

1. **Debuggers** - pdb, gdb, lldb, WinDBG, PyCharm
2. **Herramientas Análisis** - IDA, Radare2, Wireshark, Frida
3. **Acceso a Bytecode** - marshal, dis, inspect
4. **Modificaciones de Código** - Nuevos módulos sospechosos
5. **Procesos Sospechosos** - Tasklist monitoreo

En caso de detección: **TERMINA INMEDIATAMENTE**

## 📊 Ejemplo de Integración

```python
from runtime_example import SecureAPI, SecureStringPool, init_runtime_security

init_runtime_security()

username = input("Usuario: ")
password = input("Contraseña: ")

if SecureAPI.authenticate_user(username, password):
    app_name = SecureStringPool.get_app_name()
    print(f"Bienvenido a {app_name}")
    
    encrypted = SecureAPI.encrypt_user_data(
        username, 
        "sensitive_data"
    )
    
    if SecureAPI.validate_license("KEY_12345"):
        print(SecureStringPool.get_success_message())
    else:
        print(SecureStringPool.get_error_message())
else:
    print("Autenticación fallida")
```

## ⚡ Performance vs Seguridad

| Nivel | Seguridad | Overhead | Recomendado |
|-------|-----------|----------|-------------|
| Básico | Media | 5-10% | General |
| Obfuscación | Alta | 10-15% | Funciones importantes |
| Polimorfismo | Muy Alta | 15-20% | Funciones críticas |

## 🔐 Protecciones Específicas

### Anti-Inspection
```python
@protect_func(obfuscate=True)
def sensitive():
    pass
```
- Bloquea `inspect.getsource()`
- Bloquea `inspect.getframeinfo()`
- Bloquea acceso a `__code__`

### Anti-Patching
```python
@protect_func(polymorphic=True)
def validate():
    pass
```
- No se puede reemplazar la función
- No se puede mockear
- No se puede hook

### Anti-Dump
```python
encrypted = MemoryProtector.protect_sensitive_data(
    "secret",
    "password"
)
```
- No visible en memory dumps
- Encriptación AES-256-CBC
- Descifrado solo en memoria

## 🎯 Casos de Uso

### 1. Validación de Licencias
```python
@protect_func(encrypt=True, obfuscate=True, polymorphic=True)
def validate_license_key(key):
    return key.startswith("KEY_") and len(key) > 10
```

### 2. APIs Sensibles
```python
@protect_func(encrypt=True, obfuscate=True)
def call_payment_api(card, amount):
    encrypted_card = MemoryProtector.protect_sensitive_data(
        card, 
        "payment_secret"
    )
    return process_payment(encrypted_card, amount)
```

### 3. Autenticación
```python
@protect_func(encrypt=True, obfuscate=True, polymorphic=True)
def verify_password(user, pwd):
    return hash_password(pwd) == stored_hash[user]
```

### 4. Constantes Críticas
```python
secrets = {
    'db_password': 'super_secret',
    'api_key': 'key_12345',
    'webhook_secret': 'webhook_secret_xyz'
}

obfuscated = StringObfuscator.obfuscate_string_pool(secrets)

db_pwd = StringObfuscator.get_string(obfuscated, 'db_password')
```

## ⚠️ Limitaciones

- No protege contra reverse engineering avanzado + debugger kernel
- No protege código si el atacante tiene acceso root/admin
- Overhead de CPU mínimo pero existente
- No se puede usar con algunos frameworks de debugging

## 🔧 Configuración Avanzada

### Custom Password
```python
RuntimeProtectionManager.protect_function(
    func,
    encrypt=True,
    password="custom_key_12345"
)
```

### Multi-Monitor
```python
InlineMonitor.monitor_with_heartbeat(
    func,
    check_interval=1.0
)
```

## 📝 Notas de Seguridad

1. Las contraseñas de encriptación NO se almacenan en código
2. El sistema asume que el código está compilado (pyinstaller)
3. Combina con las protecciones estáticas de `security.py`
4. Para máxima seguridad: usar junto con PyArmor o Cython

## 🔄 Actualización Dinámica

El código se re-ofusca cada vez que se ejecuta:
- Los hashes son diferentes cada ejecución
- Los nombres cambian dinámicamente
- Las rutas de ejecución varían
- Imposible crear signatures estáticas

---

**Para máxima seguridad, combina este módulo con:**
- `security.py` - Protecciones estáticas
- `build_secure.py` - Compilación segura
- PyInstaller - Empaquetado
- PyArmor - Obfuscación externa (opcional)
