import re

_CMDS = [
    (r"^Write-Host\s+", "echo "),
    (r"^Write-Output\s+", "echo "),
    (r"^Get-Location\b", "pwd"),
    (r"^Set-Location\s+", "cd "),
    (r"^Get-ChildItem\b", "ls"),
    (r"^Get-Content\s+", "cat "),
    (r"^Set-Content\s+([^\s]+)\s+", r"echo > \1 "),
    (r"^Copy-Item\s+", "cp "),
    (r"^Move-Item\s+", "mv "),
    (r"^Remove-Item\s+", "rm -f "),
    (r"^New-Item\s+-ItemType\s+Directory\s+", "mkdir -p "),
    (r"^New-Item\s+", "touch "),
    (r"^Clear-Host\b", "clear"),
    (r"^Start-Sleep\s+-Seconds\s+(\d+)", r"sleep \1"),
    (r"^Start-Sleep\s+-Milliseconds\s+(\d+)", r"sleep 0.00\1"),
    (r"^Test-Path\s+", "test -e "),
    (r"^Exit\s+(\d+)", r"exit \1"),
    (r"^Exit\b", "exit 0"),
]


def translate_ps1(text: str) -> str:
    out = []
    for raw in text.splitlines():
        line = raw.rstrip()
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            out.append("")
            continue

        # 1) Basit atama:  $name = "deger"  ->  name="deger"
        m = re.match(r'^\s*\$([A-Za-z_]\w*)\s*=\s*(.+?)\s*$', line)
        if m and not re.search(r'\-(eq|ne|gt|lt|ge|le)\b', line):
            var, val = m.group(1), m.group(2)
            if not (val.startswith('"') and val.endswith('"')) and \
               not (val.startswith("'") and val.endswith("'")):
                val = f'"{val}"'
            out.append(f'{var}={val}')
            continue

        # 2) Kalan $var -> ${var} (echo icinde genisletilsin)
        line = re.sub(r"\$([A-Za-z_]\w*)", r"${\1}", line)

        # 3) Komut eslemeleri
        for pat, repl in _CMDS:
            line = re.sub(pat, repl, line, flags=re.IGNORECASE)

        # 4) PowerShell'e ozgu parametreleri sil
        line = re.sub(
            r"\s+-(Path|Force|Recurse|Verbose|ErrorAction|Encoding)\b(\s+\S+)?",
            "", line,
        )
        out.append(line)
    return "#!/data/data/com.termux/files/usr/bin/bash\nset +e\n" + "\n".join(out) + "\n"
