#!/usr/bin/env python3
import sys
import hashlib

def get_checksum():
    try:
        md5_hash = hashlib.md5()
        with open(sys.argv[0], "rb") as f:
            md5_hash.update(f.read())
        return md5_hash.hexdigest()
    except Exception as e:
        print(f"Checksum error: {e}")
        return ""

print("=" * 60)
print("Testing KeyAuth Connection")
print("=" * 60)

try:
    from keyauth import api
    
    print("\n1. Importing KeyAuth API... OK")
    
    app_name = "aplicación de escritorio"
    owner_id = "cStTk14L7V"
    version = "1.0"
    hash_to_check = get_checksum()
    
    print(f"\n2. Configuration:")
    print(f"   App Name: {app_name}")
    print(f"   Owner ID: {owner_id}")
    print(f"   Version: {version}")
    print(f"   Hash: {hash_to_check[:16]}...")
    
    print(f"\n3. Initializing KeyAuth API...")
    
    keyauthapp = api(
        name=app_name,
        ownerid=owner_id,
        version=version,
        hash_to_check=hash_to_check
    )
    
    print("   Initialization SUCCESS!")
    print(f"   Session ID: {keyauthapp.sessionid[:20]}...")
    
    print("\n4. Fetching statistics...")
    keyauthapp.fetchStats()
    print("   Statistics fetched successfully!")
    
    print("\n" + "=" * 60)
    print("KeyAuth Connection: WORKING ✓")
    print("=" * 60)
    
except Exception as e:
    print(f"\n   ERROR: {e}")
    print("\n" + "=" * 60)
    print("KeyAuth Connection: FAILED ✗")
    print("=" * 60)
    print("\nTroubleshooting:")
    print("1. Check your internet connection")
    print("2. Verify Owner ID is correct: cStTk14L7V")
    print("3. Verify App Name matches: aplicación de escritorio")
    print("4. Check if KeyAuth server is online: https://keyauth.win")
    print("5. Make sure the app exists in your KeyAuth dashboard")
    sys.exit(1)
