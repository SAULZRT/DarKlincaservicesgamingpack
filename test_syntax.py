#!/usr/bin/env python3
# -*- coding: utf-8 -*-
try:
    import ai_chatbot
    print("[OK] Sintaxis correcta")
except SyntaxError as e:
    print(f"[ERROR] Error de sintaxis: {e}")
except ImportError as e:
    print(f"[WARNING] Error de importacion (pero sintaxis OK): {e}")
except Exception as e:
    print(f"[WARNING] Error: {e}")
