# ========== Imports ==========
import os
import zipfile

# ========== Unpack assets ==========
here = os.path.dirname(os.path.abspath(__file__))
with zipfile.ZipFile(os.path.join(here, "assets.zip")) as z:
    z.extractall(here)
print("Done: assets folder ready ->", os.path.join(here, "assets"), len(os.listdir(os.path.join(here, "assets"))), "files")
