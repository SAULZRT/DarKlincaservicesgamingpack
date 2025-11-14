#!/usr/bin/env python3
import requests
import json
import hashlib
import sys

def get_checksum():
    try:
        md5_hash = hashlib.md5()
        with open(sys.argv[0], "rb") as f:
            md5_hash.update(f.read())
        return md5_hash.hexdigest()
    except Exception as e:
        print(f"Checksum error: {e}")
        return ""

print("=" * 70)
print("Raw KeyAuth API Test - Debugging Server Response")
print("=" * 70)

app_name = "desktop app"
owner_id = "cStTk14L7V"
version = "1.0"
hash_to_check = get_checksum()

post_data = {
    "type": "init",
    "ver": version,
    "hash": hash_to_check,
    "name": app_name,
    "ownerid": owner_id
}

print(f"\nSending request to: https://keyauth.win/api/1.3/")
print(f"POST Data:")
for key, value in post_data.items():
    if key == "hash":
        print(f"  {key}: {value[:16]}...")
    else:
        print(f"  {key}: {value}")

try:
    response = requests.post(
        "https://keyauth.win/api/1.3/",
        data=post_data,
        timeout=10
    )
    
    print(f"\nResponse Status Code: {response.status_code}")
    print(f"\nResponse Headers:")
    for header, value in response.headers.items():
        if len(str(value)) > 80:
            print(f"  {header}: {str(value)[:80]}...")
        else:
            print(f"  {header}: {value}")
    
    print(f"\nResponse Body (first 500 chars):")
    print(f"  {response.text[:500]}")
    
    print(f"\nLooking for signature headers:")
    sig = response.headers.get("x-signature-ed25519")
    ts = response.headers.get("x-signature-timestamp")
    print(f"  x-signature-ed25519: {sig if sig else 'MISSING'}")
    print(f"  x-signature-timestamp: {ts if ts else 'MISSING'}")
    
    if response.status_code == 200:
        try:
            json_response = json.loads(response.text)
            print(f"\nParsed JSON Response:")
            print(json.dumps(json_response, indent=2))
        except:
            print(f"\nCould not parse response as JSON")
    
except requests.exceptions.Timeout:
    print("\nERROR: Request timed out (server not responding)")
except requests.exceptions.ConnectionError as e:
    print(f"\nERROR: Connection error - {e}")
except Exception as e:
    print(f"\nERROR: {e}")

print("\n" + "=" * 70)
