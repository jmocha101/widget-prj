# -*- mode: python ; coding: utf-8 -*-
# PyInstaller 스펙 파일. 인터넷이 되는 Windows PC에서 저장소 루트를 기준으로 빌드한다.
#   python -m PyInstaller packaging\widget.spec --distpath dist --workpath build --noconfirm
#
# 표준 라이브러리(tkinter/urllib/threading)만 쓰므로 hiddenimports·datas는 비워둔다.
# 새로 외부 리소스(아이콘 등)를 추가하면 datas에 등록한다.

block_cipher = None

a = Analysis(
    ['..\\run.py'],
    pathex=['..'],
    binaries=[],
    datas=[],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    cipher=block_cipher,
)
pyz = PYZ(a.pure, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='DocSummaryWidget',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)
