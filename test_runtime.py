#!/usr/bin/env python3

import sys
from runtime_protection import (
    protect_func,
    RuntimeProtectionManager,
    StringObfuscator,
    MemoryProtector,
    DynamicObfuscator,
    CodePatching,
    PolyFunction
)

print("=" * 70)
print("🔐 TEST SUITE: RUNTIME PROTECTION SYSTEM")
print("=" * 70)

def test_1_basic_function_protection():
    print("\n[TEST 1] Protección Básica de Funciones")
    print("-" * 70)
    
    @protect_func(encrypt=True)
    def add(a, b):
        return a + b
    
    result = add(5, 3)
    assert result == 8, f"Expected 8, got {result}"
    print("✓ Función protegida ejecutada correctamente")
    print(f"  Resultado: 5 + 3 = {result}")


def test_2_obfuscation():
    print("\n[TEST 2] Ofuscación de Funciones")
    print("-" * 70)
    
    @protect_func(obfuscate=True)
    def multiply(a, b):
        return a * b
    
    result = multiply(4, 6)
    assert result == 24, f"Expected 24, got {result}"
    print("✓ Función ofuscada ejecutada correctamente")
    print(f"  Resultado: 4 * 6 = {result}")


def test_3_polymorphic_function():
    print("\n[TEST 3] Funciones Polimórficas")
    print("-" * 70)
    
    @protect_func(polymorphic=True)
    def validate(value):
        return value > 0
    
    results = []
    for i in range(5):
        result = validate(42)
        results.append(result)
        print(f"  Llamada {i+1}: validate(42) = {result}")
    
    assert all(results), "All results should be True"
    print("✓ Función polimorfica funcionando (cambio de implementación)")


def test_4_combined_protection():
    print("\n[TEST 4] Protección Combinada")
    print("-" * 70)
    
    @protect_func(encrypt=True, obfuscate=True, polymorphic=True)
    def sensitive_operation(secret):
        return f"Processed: {secret}"
    
    result = sensitive_operation("classified_data")
    assert "Processed" in result, "Operation failed"
    print("✓ Protección combinada (encrypt + obfuscate + polymorphic)")
    print(f"  Resultado: {result}")


def test_5_string_obfuscation():
    print("\n[TEST 5] Ofuscación de Strings")
    print("-" * 70)
    
    strings = {
        'username': 'admin',
        'password': 'super_secret_123',
        'api_key': 'sk_live_abc123xyz',
        'token': 'token_xyz789'
    }
    
    obfuscated = StringObfuscator.obfuscate_string_pool(strings)
    
    print("  Strings ofuscados:")
    for key, value in obfuscated.items():
        print(f"    {key}: {value[:30]}...")
    
    username = StringObfuscator.get_string(obfuscated, 'username')
    assert username == 'admin', f"Expected 'admin', got {username}"
    
    api_key = StringObfuscator.get_string(obfuscated, 'api_key')
    assert api_key == 'sk_live_abc123xyz', f"Expected 'sk_live_abc123xyz', got {api_key}"
    
    print("✓ Desofuscación correcta:")
    print(f"  username = {username}")
    print(f"  api_key = {api_key}")


def test_6_memory_protection():
    print("\n[TEST 6] Protección de Datos Sensibles")
    print("-" * 70)
    
    sensitive = "credit_card_number_1234567890"
    password = "encryption_key_12345"
    
    encrypted = MemoryProtector.protect_sensitive_data(sensitive, password)
    print(f"  Original:  {sensitive}")
    print(f"  Encrypted: {encrypted[:40]}...")
    
    decrypted = MemoryProtector.unprotect_sensitive_data(encrypted, password)
    assert decrypted == sensitive, f"Decryption failed"
    print(f"  Decrypted: {decrypted}")
    print("✓ Encriptación/Desencriptación exitosa")


def test_7_function_name_obfuscation():
    print("\n[TEST 7] Ofuscación de Nombres de Función")
    print("-" * 70)
    
    def original_function():
        return "secret"
    
    obfuscated = DynamicObfuscator.obfuscate_function_name(original_function)
    
    print(f"  Nombre original: {original_function.__name__}")
    print(f"  Nombre ofuscado: {obfuscated.__name__}")
    
    result = obfuscated()
    assert result == "secret", "Function execution failed"
    print(f"  Resultado: {result}")
    print("✓ Nombres de función ofuscados correctamente")


def test_8_patch_hooks():
    print("\n[TEST 8] Patches de Seguridad")
    print("-" * 70)
    
    print("  Aplicando parches...")
    CodePatching.patch_import_hook()
    CodePatching.patch_frame_access()
    print("✓ Parches aplicados:")
    print("  - Import hook protegido")
    print("  - Frame access restringido")


def test_9_runtime_manager():
    print("\n[TEST 9] Runtime Protection Manager")
    print("-" * 70)
    
    RuntimeProtectionManager.initialize()
    
    @RuntimeProtectionManager.protect_function(
        encrypt=True,
        obfuscate=True,
        polymorphic=True
    )
    def critical_function(value):
        return value * 2
    
    result = critical_function(21)
    assert result == 42, f"Expected 42, got {result}"
    print("✓ Runtime Protection Manager funcionando")
    print(f"  Función protegida ejecutada: {result}")


def test_10_integration():
    print("\n[TEST 10] Integración Completa")
    print("-" * 70)
    
    class SecureService:
        STRINGS = {
            'service_name': 'SecureService',
            'version': '1.0.0'
        }
        
        obfuscated = StringObfuscator.obfuscate_string_pool(STRINGS)
        
        @protect_func(encrypt=True, obfuscate=True, polymorphic=True)
        def authenticate(username, password):
            return username and password
        
        @protect_func(encrypt=True, obfuscate=True)
        def process_data(data):
            encrypted = MemoryProtector.protect_sensitive_data(
                data,
                "process_key"
            )
            return encrypted
        
        @staticmethod
        def get_service_info():
            name = StringObfuscator.get_string(
                SecureService.obfuscated,
                'service_name'
            )
            version = StringObfuscator.get_string(
                SecureService.obfuscated,
                'version'
            )
            return f"{name} v{version}"
    
    print("  Servicios disponibles:")
    
    auth_result = SecureService.authenticate("user123", "pass456")
    print(f"  - authenticate(): {auth_result}")
    
    encrypted = SecureService.process_data("my_secret")
    print(f"  - process_data(): OK (encrypted)")
    
    service_info = SecureService.get_service_info()
    print(f"  - service_info(): {service_info}")
    
    print("✓ Integración completa exitosa")


def run_all_tests():
    tests = [
        test_1_basic_function_protection,
        test_2_obfuscation,
        test_3_polymorphic_function,
        test_4_combined_protection,
        test_5_string_obfuscation,
        test_6_memory_protection,
        test_7_function_name_obfuscation,
        test_8_patch_hooks,
        test_9_runtime_manager,
        test_10_integration,
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            test()
            passed += 1
        except Exception as e:
            failed += 1
            print(f"\n❌ ERROR: {test.__name__}")
            print(f"   {str(e)}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "=" * 70)
    print("📊 RESULTADOS")
    print("=" * 70)
    print(f"✓ Passed:  {passed}/10")
    print(f"❌ Failed: {failed}/10")
    print("=" * 70)
    
    if failed == 0:
        print("🎉 ¡TODOS LOS TESTS PASARON!")
        print("\n✅ El sistema de protección en tiempo real está funcionando")
        print("   correctamente y listo para usar.\n")
        return True
    else:
        print(f"\n⚠️  {failed} test(s) fallaron. Revisar logs.")
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
