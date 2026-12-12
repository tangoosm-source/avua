import os
import shutil
import subprocess
import tempfile
from pathlib import Path


def run_powershell(script: Path, args=None) -> int:
    script = Path(script).resolve()
    if shutil.which("pwsh"):
        return subprocess.run(
            ["pwsh", "-File", str(script)] + (args or [])
        ).returncode

    from ..translators.ps1_to_bash import translate_ps1
    text = script.read_text(encoding="utf-8", errors="ignore")
    bash = translate_ps1(text)

    fd, tmp = tempfile.mkstemp(
        suffix=".sh",
        dir=os.environ.get("TMPDIR", "/data/data/com.termux/files/usr/tmp"),
    )
    with os.fdopen(fd, "w") as f:
        f.write(bash)
    os.chmod(tmp, 0o755)
    print(f"[avua] ps1 -> bash: {tmp}")
    return subprocess.run([tmp] + (args or [])).returncode
