import re
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

TARGET_RID = "linux-bionic-arm64"

def list_solution_projects(sln_path: Path) -> list[Path]:
    result = subprocess.run(
        ["dotnet", "sln", str(sln_path), "list"],
        capture_output=True, text=True, check=True
    )
    base = sln_path.parent
    projects = []
    for line in result.stdout.splitlines():
        line = line.strip()
        if line.endswith(".csproj"):
            p = (base / line).resolve()
            if p.exists():
                projects.append(p)
    return projects

def _is_exe(csproj: Path) -> bool:
    txt = csproj.read_text(errors="ignore")
    return re.search(r"<OutputType>\s*Exe\s*</OutputType>", txt, re.IGNORECASE) is not None

def _publish_one(csproj: Path, out_root: Path) -> tuple[str, int, str]:
    name = csproj.stem
    out = out_root / name
    out.mkdir(parents=True, exist_ok=True)
    cmd = [
        "dotnet", "publish", str(csproj),
        "-c", "Release",
        "-r", TARGET_RID,
        "--self-contained", "true",
        "-p:PublishSingleFile=false",
        "-o", str(out),
    ]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True)
        err = (r.stderr[-500:] if r.stderr else "")
        return (name, r.returncode, err if r.returncode else "")
    except Exception as e:
        return (name, -1, str(e))

def build_all(sln_path: Path, out_root: Path | None = None) -> dict:
    sln_path = Path(sln_path).resolve()
    if not sln_path.exists():
        raise FileNotFoundError(sln_path)
    if out_root is None:
        out_root = Path.home() / ".avua" / "builds"
    out_root.mkdir(parents=True, exist_ok=True)

    projects = list_solution_projects(sln_path)
    if not projects:
        raise RuntimeError(f".sln icinde csproj bulunamadi: {sln_path}")

    print(f"[avua] {len(projects)} proje bulundu, paralel derleniyor...")

    results = {}
    with ThreadPoolExecutor(max_workers=min(4, len(projects))) as pool:
        futures = {pool.submit(_publish_one, p, out_root): p for p in projects}
        for fut in as_completed(futures):
            csproj = futures[fut]
            name, rc, err = fut.result()
            is_exe = _is_exe(csproj)
            kind = "EXE" if is_exe else "LIB"
            status = "OK" if rc == 0 else f"HATA({rc})"
            print(f"  [{kind}] {name}: {status}")
            if err:
                print(f"    {err}")
            results[name] = {"rc": rc, "exe": is_exe, "out": out_root / name}

    return results
