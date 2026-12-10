# -*- mode: python ; coding: utf-8 -*-
import sys

is_windows = sys.platform == "win32"
is_macos = sys.platform == "darwin"


a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('languages/*.json', 'languages'),
        ('themes/*.qss', 'themes'),
        ('version.json', '.'),
        ('assets/icon_64.png', 'assets'),
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # Never reached by this program: it is a window, a web server and a tray
        # icon, with no test runner, no GUI toolkit other than Qt, and no REPL.
        'tkinter', 'turtle', 'turtledemo', 'idlelib', 'curses',
        'unittest', 'doctest', 'pydoc', 'pdb', 'bdb', 'profile', 'pstats',
        'xmlrpc', 'lib2to3', 'distutils', 'setuptools', 'pip', 'ensurepip',
        'test', 'sqlite3', 'dbm', 'mailbox', 'smtpd', 'smtplib',
    ],
    noarchive=False,
    optimize=0,
)
# Prune what the program never loads: Qt ships translations for every language
# and plugins for features this app does not use. The app carries its own
# English and Arabic strings, so no .qm file is ever read, and it has no
# database, no multimedia and no printing.
_DROP = (
    "/Qt/translations/",
    "/Qt/plugins/sqldrivers/",
    "/Qt/plugins/multimedia/",
    "/Qt/plugins/mediaservice/",
    "/Qt/plugins/printsupport/",
)


def _keep(entry):
    dest = str(entry[0]).replace("\\", "/")
    return not any(part in dest for part in _DROP)


a.datas = [d for d in a.datas if _keep(d)]
a.binaries = [b for b in a.binaries if _keep(b)]

pyz = PYZ(a.pure)

# One folder, not one file: a onefile build unpacks itself into a temporary
# directory on every launch, which makes the window slow to appear on a slow
# machine. The folder is shipped as a zip, and the installer copies it whole.
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='naqlink',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    # No UPX: it trips antivirus scanners and slows the first launch, which is
    # the opposite of what a folder build is for.
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='assets/icon_64.ico' if is_windows else None,
    version='file_version_info.txt' if is_windows else None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='naqlink',
)

if is_macos:
    # macOS needs a real bundle: without one there is no app to open, no icon in
    # the Dock, and no way for a person to get past the unsigned-app warning.
    app = BUNDLE(
        coll,
        name='naqlink.app',
        icon=None,
        bundle_identifier='com.ahmedthebest31.naqlink',
        version='1.0.0',
        info_plist={
            'CFBundleName': 'naqlink',
            'CFBundleDisplayName': 'naqlink',
            'CFBundleShortVersionString': '1.0.0',
            'CFBundleVersion': '1.0.0',
            'NSHighResolutionCapable': True,
            'LSMinimumSystemVersion': '12.0',
        },
    )
