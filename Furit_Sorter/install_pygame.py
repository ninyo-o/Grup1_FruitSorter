# ========== Imports ==========
import os
import subprocess
import sys

# ========== Install ==========
here = os.path.dirname(os.path.abspath(__file__))
libs = os.path.join(here, "libs")
print("Python:", sys.version)
print("Install folder:", libs)

ok = False
r = subprocess.run([sys.executable, "-m", "pip", "install", "--target", libs, "pygame-ce"])
if r.returncode == 0:
    ok = True
else:
    print("pip --target failed, trying a virtual environment (venv)...")
    import venv
    vdir = os.path.join(here, ".venv")
    try:
        venv.create(vdir, with_pip=True)
        vpy = os.path.join(vdir, "Scripts", "python.exe")
        ok = subprocess.run([vpy, "-m", "pip", "install", "pygame-ce"]).returncode == 0
    except Exception as e:
        print("venv error:", e)

# ========== Check ==========
if ok:
    sys.path.insert(0, libs)
    sys.path.insert(0, os.path.join(here, ".venv", "Lib", "site-packages"))
    try:
        import pygame
        print("OK! pygame version:", pygame.version.ver)
    except Exception as e:
        print("Installed but could not be imported:", e)
else:
    print("ERROR: pygame could not be installed. See the error message above.")
