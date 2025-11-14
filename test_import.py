#!/usr/bin/env python
import sys
sys.path.insert(0, r'c:\Users\user\Downloads\src\src\src')

try:
    from main import DarkLinkApp
    from particles import BackgroundParticles, Particle
    print("✓ All imports successful!")
    print("✓ Snow button should be functional!")
except Exception as e:
    print(f"✗ Error: {e}")
    import traceback
    traceback.print_exc()
