import os
import re
import subprocess
import tempfile
from pathlib import Path

def _sub_common(line: str) -> str:
    line = line.rstrip("\r\n")
    stripped = line.strip()
    if not stripped:
        return ""
    if stripped.upper().startswith("REM") or stripped.startswith("::"):
        return ""

    # Windows'a ozgu sabit yollar
    line = line.replace("\\", "/")
    line = re.sub(r"(?<![\w$])/tmp\b", '"$TMPDIR"', line)
    line = re.sub(r"(?<![\w$])nul\b", "/dev/null", line, flags=re.IGNORECASE)
    line = re.sub(r"(?<![\w$])NUL\b", "/dev/null", line)
    line = re.sub(r"%~dp0", "$AVUA_BATCH_DIR/", line, flags=re.IGNORECASE)
    line = re.sub(r"%([A-Za-z_][A-Za-z0-9_]*)%", r"${\1}", line)

    mapping = [
        (r"^\s*@echo\s+off\s*$", ": # echo off"),
        (r"^\s*@?\s*echo\s+(.*)$", r"echo \1"),
        (r"^\s*cd\s+/d\s+", "cd "),
        (r"^\s*cd\s+", "cd "),
        (r"^\s*copy\s+", "cp "),
        (r"^\s*move\s+", "mv "),
        (r"^\s*del\s+", "rm -f "),
        (r"^\s*erase\s+", "rm -f "),
        (r"^\s*mkdir\s+", "mkdir -p "),
        (r"^\s*md\s+", "mkdir -p "),
        (r"^\s*rmdir\s+/s\s+/q\s+", "rm -rf "),
        (r"^\s*rmdir\s+", "rmdir "),
        (r"^\s*set\s+([A-Za-z_][A-Za-z0-9_]*)=(.*)$", r"export \1=\2"),
        (r"^\s*cls\s*$", "clear"),
        (r"^\s*pause\s*$", "read -r -p 'Devam...' _"),
        (r"^\s*exit\s*/b\s+(\d+)", r"exit \1"),
        (r"^\s*exit\s*$", "exit 0"),
        (r"^\s*type\s+", "cat "),
    ]
    for pat, repl in mapping:
        line = re.sub(pat, repl, line, flags=re.IGNORECASE)
    return line

def translate_batch(script_path: Path) -> str:
    text = Path(script_path).read_text(encoding="utf-8", errors="ignore")
    lines = [_sub_common(l) for l in text.splitlines()]
    body = "\n".join(l for l in lines if l)
    header = (
        "#!/data/data/com.termux/files/usr/bin/bash\n"
        f'export AVUA_BATCH_DIR="{Path(script_path).resolve().parent}"\n'
        'export TMPDIR="${TMPDIR:-/data/data/com.termux/files/usr/tmp}"\n'
        "set +e\n"
    )
    return header + body + "\n"

def run_batch(script_path: Path, args=None) -> int:
    sh = translate_batch(script_path)
    fd, tmp = tempfile.mkstemp(
        suffix=".sh", dir=os.environ.get("TMPDIR", "/data/data/com.termux/files/usr/tmp")
    )
    with os.fdopen(fd, "w") as f:
        f.write(sh)
    os.chmod(tmp, 0o755)
    print(f"[avua] batch cevrildi: {tmp}")
    return subprocess.run([tmp] + (args or [])).returncode
