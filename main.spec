# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all
import os

spec_dir = os.path.dirname(os.path.abspath(SPEC))

datas = [
    ('DarKlinca_services.png', '.'),
    ('DarKlinca.gif', '.'),
    ('darklinca_services_2.gif', '.'),
    ('youtube.ico', '.'),
    ('discord.ico', '.'),
    ('chrome.gif', '.'),
    ('games_config.json', '.'),
    ('DarKlinca_services.ico', '.'),
]

binaries = []
hiddenimports = [
    'PyQt6',
    'PyQt6.QtCore',
    'PyQt6.QtGui',
    'PyQt6.QtWidgets',
    'PyQt6.QtNetwork',
    'PyQt6.QtWebEngineWidgets',
    'yt_dlp',
    'selenium',
    'bs4',
    'wmi',
    'requests',
    'lxml',
    'pydub',
    'pydub.AudioSegment',
]

tmp_ret = collect_all('PyQt6')
datas += tmp_ret[0]
binaries += tmp_ret[1]
hiddenimports += tmp_ret[2]

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='main',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='DarKlinca_services.ico',
)
