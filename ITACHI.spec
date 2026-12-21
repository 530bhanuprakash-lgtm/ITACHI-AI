# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_data_files, copy_metadata

datas = [('desktop/dist', 'desktop/dist'), ('packaging/itachi.ico', 'packaging')]
datas += collect_data_files('tzdata')
datas += copy_metadata('keyring')
a = Analysis(['itachi_launcher.py'], pathex=[], binaries=[], datas=datas,
    hiddenimports=['uvicorn.logging', 'uvicorn.loops.auto', 'uvicorn.protocols.http.auto',
        'uvicorn.protocols.websockets.auto', 'uvicorn.lifespan.on', 'keyring.backends.Windows'],
    excludes=['tkinter', 'pytest', 'PySide6.QtQml', 'PySide6.QtQuick'], optimize=1)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='ITACHI', debug=False,
    strip=False, upx=False, console=False, icon='packaging/itachi.ico',
    version='packaging/version_info.txt')
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name='Portable')
