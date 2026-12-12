import shutil
import subprocess
from pathlib import Path

def run_powershell(script: Path, args=None) -> int:
    if shutil.which("pwsh") is None:
        raise RuntimeError(
            "PowerShell Core (pwsh) bulunamadi. Termux'ta resmi destek yok.\n"
            "Bu paket manuel uyarlama gerektiriyor."
        )
    cmd = ["pwsh", "-File", str(Path(script).resolve())] + (args or [])
    return subprocess.run(cmd).returncode
