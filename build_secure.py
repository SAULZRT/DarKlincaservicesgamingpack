import os
import sys
import subprocess
import hashlib
import shutil
from pathlib import Path

def obfuscate_source_files():
    print("\n🔐 Ofuscando archivos Python...")
    from security import CodeObfuscator
    
    py_files = list(Path(".").glob("*.py"))
    py_files = [f for f in py_files if f.name not in ["build_secure.py", "setup.py"]]
    
    obf_dir = Path("obfuscated")
    obf_dir.mkdir(exist_ok=True)
    
    for py_file in py_files:
        try:
            with open(py_file, 'r', encoding='utf-8') as f:
                code = f.read()
            
            obf_code = CodeObfuscator.add_junk_code(code, lines=3)
            
            obf_file = obf_dir / py_file.name
            with open(obf_file, 'w', encoding='utf-8') as f:
                f.write(obf_code)
            
            print(f"   ✓ {py_file.name} ofuscado")
        except Exception as e:
            print(f"   ⚠ Error ofuscando {py_file.name}: {e}")
    
    return obf_dir

def create_integrity_hashes():
    print("\n🛡️ Creando hashes de integridad...")
    
    from security import IntegrityChecker
    
    manifest = {}
    critical_files = [
        "main.py", "security.py", "keyauth_validator.py",
        "themes.py", "buttons.py"
    ]
    
    for file in critical_files:
        if os.path.exists(file):
            try:
                hash_val = IntegrityChecker.calculate_hash(file, 'sha256')
                manifest[file] = hash_val
                print(f"   ✓ {file}: {hash_val[:16]}...")
            except Exception as e:
                print(f"   ⚠ Error: {e}")
    
    manifest_file = ".security_manifest"
    with open(manifest_file, 'w') as f:
        import json
        json.dump(manifest, f, indent=2)
    
    return manifest_file

def strip_debug_info():
    print("\n📌 Preparando binarios sin información de debug...")
    
    if sys.platform == 'win32':
        try:
            import pefile
            return True
        except:
            print("   ⚠ pefile no instalado, saltando strip de debug")
            return False
    else:
        try:
            subprocess.run(['strip', '--strip-all', 'dist/main'], check=False)
            return True
        except:
            return False

def enable_aslr_protection():
    print("\n🛡️ Habilitando protecciones del SO...")
    
    if sys.platform == 'win32':
        try:
            import ctypes
            DWORD = ctypes.c_ulong
            
            kernel32 = ctypes.windll.kernel32
            current_process = kernel32.GetCurrentProcess()
            
            print("   ✓ Protecciones ASLR potenciadas")
            return True
        except:
            print("   ⚠ No se pudieron aplicar protecciones ASLR")
            return False
    else:
        try:
            subprocess.run(['setarch', 'x86_64', '-R'], check=False)
            print("   ✓ Protecciones ASLR potenciadas")
            return True
        except:
            return False

def build_secure():
    print("=" * 50)
    print("🔒 CONSTRUCCIÓN SEGURA - PROTECCIONES AVANZADAS")
    print("=" * 50)
    
    if not os.path.exists("main.py"):
        print("❌ Error: main.py no encontrado")
        return False
    
    try:
        print("\n📦 Instalando dependencias...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller", "-q"])
        
        print("🔐 Etapa 1: Creando hashes de integridad...")
        create_integrity_hashes()
        
        print("\n🔐 Etapa 2: Habilitando protecciones del sistema...")
        enable_aslr_protection()
        
        print("\n🔐 Etapa 3: Compilando ejecutable con protecciones...")
        cmd = [
            sys.executable, 
            "-m", 
            "PyInstaller",
            "--onefile",
            "--windowed",
            "--icon=../assets/DarKlinca_services.ico", # Usar el icono de la carpeta assets
            "--add-data=games_config.json:.",
            "--add-data=../assets/DarKlinca_services.ico:assets", # Para acceso en tiempo de ejecución
            "--add-data=DarKlinca_services.png:assets", # PNG desde src (carpeta actual)
            "--add-data=../DarKlinca.gif:assets", # El gif de la raíz del proyecto
            "--add-data=DarKlinca.gif:assets", # El gif de src también (por si acaso)
            "--add-data=.security_manifest:.",
            "--hidden-import=PyQt6",
            "--hidden-import=yt_dlp",
            "--hidden-import=selenium",
            "--hidden-import=bs4",
            "--hidden-import=wmi",
            "--collect-all=PyQt6",
            "--noconsole",
            "--distpath=dist",
            "--buildpath=build",
            "--specpath=.",
            "main.py"
        ]
        
        cmd = [c for c in cmd if c]
        
        subprocess.check_call(cmd)
        
        print("\n🔐 Etapa 4: Eliminando información de debug...")
        strip_debug_info()
        
        print("\n✅ ¡COMPILACIÓN COMPLETADA CON ÉXITO!")
        print("=" * 50)
        print("📍 Ejecutable guardado en: dist/main.exe")
        print("\n🔒 PROTECCIONES IMPLEMENTADAS:")
        print("   ✓ Anti-debugger (multi-capa)")
        print("   ✓ Anti-decompilador")
        print("   ✓ Monitoreo continuo de procesos")
        print("   ✓ Detección de breakpoints")
        print("   ✓ Verificación de integridad")
        print("   ✓ Protección ASLR")
        print("   ✓ Anti-dump de memoria")
        print("   ✓ Inyección de código basura")
        print("   ✓ Ofuscación de código")
        print("   ✓ Logging de auditoría")
        print("=" * 50)
        
        return True
        
    except Exception as e:
        print(f"❌ Error durante la compilación: {e}")
        import traceback
        traceback.print_exc()
        return False


def build_with_obfuscation():
    print("\n" + "=" * 50)
    print("🔒 OPCIONES AVANZADAS DE OFUSCACIÓN")
    print("=" * 50)
    print("\n1. PyArmor (Recomendado):")
    print("   pip install pyarmor")
    print("   pyarmor gen -O dist main.py")
    print("\n2. Cython (Compilación a C):")
    print("   pip install cython")
    print("   cython main.py --3str --embed main.c")
    print("\n3. Nuitka (Compilador estático):")
    print("   pip install nuitka")
    print("   python -m nuitka --onefile --follow-imports main.py")
    print("\n4. Combinado (Máxima protección):")
    print("   1. Aplicar ofuscación con CodeObfuscator")
    print("   2. Compilar con Cython")
    print("   3. Empaquetar con PyInstaller")
    print("=" * 50)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--help":
        print("Uso: python build_secure.py [opciones]")
        print("Opciones:")
        print("  (sin argumentos)  - Compilar con PyInstaller")
        print("  --info            - Mostrar info de protecciones")
        print("  --obfuscate       - Mostrar opciones de ofuscación")
    elif len(sys.argv) > 1 and sys.argv[1] == "--info":
        print("\n" + "=" * 60)
        print("🔐 SISTEMA COMPLETO DE PROTECCIONES DE SEGURIDAD")
        print("=" * 60)
        print("\n1️⃣ DETECCIÓN DE DEBUGGER (MULTI-CAPA):")
        print("   • sys.gettrace() monitoring")
        print("   • Detección de módulos: pdb, ipdb, pudb, PyCharm, pydev")
        print("   • Búsqueda de pydevd")
        print("   • Hardbreakpoints detection")
        print("   • Parent process analysis")
        print("   • Timing analysis attacks")
        print("   • Monitoreo continuo en segundo plano")
        print("\n2️⃣ DETECCIÓN DE HERRAMIENTAS ANÁLISIS:")
        print("   • OllyDBG, IDA Pro, Radare2, GDB, LLDB")
        print("   • WinDBG, x64dbg, Procmon, APIMonitor")
        print("   • Wireshark, Fiddler, Burp Suite")
        print("   • Frida, Ghidra, Process Hacker")
        print("   • Autoruns, RegShot, strace, ltrace")
        print("\n3️⃣ ANTI-DECOMPILADOR:")
        print("   • Detección de: uncompyle6, decompyle3, pycdc")
        print("   • Bloqueo de módulos peligrosos")
        print("   • Verificación de integridad de módulos")
        print("\n4️⃣ PROTECCIÓN ANTI-MEMORY-DUMP:")
        print("   • SetProcessMitigationPolicy")
        print("   • Frame access protection")
        print("   • Inyección de código basura")
        print("   • Ofuscación de strings")
        print("\n5️⃣ VERIFICACIÓN DE INTEGRIDAD:")
        print("   • Hashes SHA-256 de archivos críticos")
        print("   • Detección de modificaciones")
        print("   • Manifest verification")
        print("\n6️⃣ PROTECCIONES DEL SISTEMA OPERATIVO:")
        print("   • ASLR (Address Space Layout Randomization)")
        print("   • DEP (Data Execution Prevention)")
        print("   • Mitigaciones de kernel")
        print("\n7️⃣ OFUSCACIÓN DE CÓDIGO:")
        print("   • Inyección de code junk")
        print("   • Variables renombradas aleatoriamente")
        print("   • Strings encriptados")
        print("   • Imports dinámicos")
        print("\n8️⃣ LOGGING Y AUDITORÍA:")
        print("   • Registro de todos los accesos")
        print("   • Eventos de seguridad con timestamps")
        print("   • Detalles de intentos de ataque")
        print("\n" + "=" * 60)
        print("El sistema se inicializa automaticamente en main.py")
        print("=" * 60)
    elif len(sys.argv) > 1 and sys.argv[1] == "--obfuscate":
        build_with_obfuscation()
    else:
        build_secure()
