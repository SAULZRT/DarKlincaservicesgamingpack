#!/usr/bin/env python
# -*- coding: utf-8 -*-
import sys
sys.path.insert(0, r'c:\Users\user\Downloads\proyectodesktop_superpro\proyecto_desktop\src')

from translations import LANGUAGE_NAMES, get_text

print("[OK] Traducciones cargadas")
print("[OK] Total de idiomas: " + str(len(LANGUAGE_NAMES)))

for lang in LANGUAGE_NAMES.keys():
    text = get_text('ai_tab', lang)
    print("[OK] Idioma: " + lang)

print("\n[OK] Todo funciona correctamente!")
