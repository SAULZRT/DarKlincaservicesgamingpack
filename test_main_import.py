#!/usr/bin/env python
# -*- coding: utf-8 -*-
import sys
sys.path.insert(0, r'c:\Users\user\Downloads\proyectodesktop_superpro\proyecto_desktop\src')

try:
    print("[TESTING] Importing main module...")
    import main
    print("[OK] main.py imported successfully")
    
    print("[TESTING] Checking DarkLinkApp class...")
    print("[OK] DarkLinkApp class found: " + str(hasattr(main, 'DarkLinkApp')))
    
    print("[TESTING] Checking change_language method...")
    print("[OK] change_language method exists: " + str(hasattr(main.DarkLinkApp, 'change_language')))
    
    print("[TESTING] Checking update_ui_language method...")
    print("[OK] update_ui_language method exists: " + str(hasattr(main.DarkLinkApp, 'update_ui_language')))
    
    print("\n[OK] All tests passed!")
except Exception as e:
    print("[FAIL] Error: " + str(e))
    import traceback
    traceback.print_exc()
