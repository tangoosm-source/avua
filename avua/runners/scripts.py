import os
import shutil
import subprocess
import sys
from pathlib import Path

RUNNERS = {
    "python": ("python",      [".py"],  "python"),
    "node":   ("node",        [".js"],  "nodejs"),
    "ruby":   ("ruby",        [".rb"],  "ruby"),
    "php":    ("php",         [".php"], "php"),
    "perl":   ("perl",        [".pl"],  "perl"),
}

def _ensure(interp: str, pkg: str):
    if shutil.which(interp) is None:
        print(f"[avua] {interp} yok, kuruluyor: pkg install {pkg}")
        subprocess.run(["pkg", "install", pkg, "-y"], check=True)

def _shim_env() -> dict:
    env = os.environ.copy()
    shims = str(Path(__file__).parent.parent / "shims")
    old = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = shims + (":" + old if old else "")
    return env

def run_script(script: Path, args=None):
    ext = Path(script).suffix.lower()
    for name, (interp, exts, pkg) in RUNNERS.items():
        if ext in exts:
            _ensure(interp, pkg)
            env = _shim_env() if name == "python" else None
            cmd = [interp, str(Path(script).resolve())] + (args or [])
            print(f"[avua] calistiriliyor: {' '.join(cmd)}")
            return subprocess.run(cmd, env=env).returncode
    raise RuntimeError(f"Bilinmeyen betik turu: {ext}")
