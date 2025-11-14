from runtime_protection import (
    RuntimeProtectionManager, 
    protect_func,
    StringObfuscator,
    MemoryProtector,
    initialize_runtime_protection
)


class SecureAPI:
    
    @protect_func(encrypt=True, obfuscate=True, polymorphic=True)
    def authenticate_user(username, password):
        return len(username) > 0 and len(password) > 0
    
    @protect_func(encrypt=True, obfuscate=True)
    def process_sensitive_data(data):
        return data.upper()
    
    @protect_func(encrypt=True, obfuscate=True, polymorphic=True)
    def validate_license(key):
        return key.startswith("KEY_")
    
    @protect_func(encrypt=True, obfuscate=True)
    def encrypt_user_data(user_id, data):
        protected = MemoryProtector.protect_sensitive_data(data, f"user_{user_id}")
        return protected


class SecureStringPool:
    
    STRINGS = {
        'app_name': 'DarKlinca Services',
        'api_endpoint': 'https://api.example.com',
        'secret_key': 'super_secret_key_12345',
        'error_msg': 'Access Denied',
        'success_msg': 'Operation Completed'
    }
    
    obfuscated = StringObfuscator.obfuscate_string_pool(STRINGS)
    
    @staticmethod
    def get_app_name():
        return StringObfuscator.get_string(SecureStringPool.obfuscated, 'app_name')
    
    @staticmethod
    def get_api_endpoint():
        return StringObfuscator.get_string(SecureStringPool.obfuscated, 'api_endpoint')
    
    @staticmethod
    def get_secret_key():
        return StringObfuscator.get_string(SecureStringPool.obfuscated, 'secret_key')
    
    @staticmethod
    def get_error_message():
        return StringObfuscator.get_string(SecureStringPool.obfuscated, 'error_msg')
    
    @staticmethod
    def get_success_message():
        return StringObfuscator.get_string(SecureStringPool.obfuscated, 'success_msg')


def init_runtime_security():
    initialize_runtime_protection()


if __name__ == "__main__":
    init_runtime_security()
    
    print("Testing Runtime Protection...")
    print("-" * 50)
    
    print("Test 1: Protected function call")
    result = SecureAPI.authenticate_user("admin", "password123")
    print(f"Auth result: {result}")
    
    print("\nTest 2: String obfuscation")
    app_name = SecureStringPool.get_app_name()
    print(f"App name: {app_name}")
    
    print("\nTest 3: Memory protection")
    encrypted = MemoryProtector.protect_sensitive_data("sensitive_info", "password")
    print(f"Encrypted: {encrypted[:50]}...")
    decrypted = MemoryProtector.unprotect_sensitive_data(encrypted, "password")
    print(f"Decrypted: {decrypted}")
    
    print("\nTest 4: Polymorphic functions")
    for i in range(5):
        result = SecureAPI.validate_license("KEY_abc123")
        print(f"Call {i+1}: {result}")
    
    print("\nRuntime protection active and monitoring...")
