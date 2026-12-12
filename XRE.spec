
# -*- mode: python ; coding: utf-8 -*-

import sys
from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules

PROJECT_DIR = Path(SPECPATH).resolve()
SRC_DIR = PROJECT_DIR / "src"

# Make the source package discoverable during analysis
sys.path.insert(0, str(SRC_DIR))

# Support either existing asset folder spelling
ICON_FILE = PROJECT_DIR / "assests" / "XRE.ico"
if not ICON_FILE.exists():
    ICON_FILE = PROJECT_DIR / ".assests" / "XRE.ico"

a = Analysis(
    [str(SRC_DIR / "xre" / "gui.py")],
    pathex=[str(SRC_DIR)],
    binaries=[],
    datas=[],
    hiddenimports=collect_submodules("xre"),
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
    [],
    exclude_binaries=True,
    name="XRE",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ICON_FILE) if ICON_FILE.exists() else None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="XRE",
)
