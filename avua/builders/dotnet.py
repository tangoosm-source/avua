import re
import shutil
import subprocess
from pathlib import Path

TARGET_RID = "linux-bionic-arm64"

def _ensure_dotnet():
    if shutil.which("dotnet") is None:
        raise RuntimeError("dotnet SDK yok. pkg install dotnet-sdk-8.0")

def find_best_csproj(root: Path) -> Path | None:
    """Once <root>.csproj, sonra Exe, sonra ilk csproj."""
    csprojs = list(root.glob("*.csproj")) or list(root.rglob("*.csproj"))
    if not csprojs:
        return None
    for c in csprojs:
        if c.stem.lower() == root.name.lower():
            return c
    for c in csprojs:
        try:
            t = c.read_text(errors="ignore")
        except Exception:
            continue
        if re.search(r"<OutputType>\s*Exe\s*</OutputType>", t, re.IGNORECASE):
            return c
    return csprojs[0]

def build_dotnet_project(src_dir: Path, out_dir: Path) -> Path:
    _ensure_dotnet()
    src_dir = Path(src_dir).resolve()
    out_dir = Path(out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    csproj = find_best_csproj(src_dir)
    if csproj is None:
        raise RuntimeError(f"csproj bulunamadi: {src_dir}")
    print(f"[avua] dotnet publish -> {TARGET_RID} ({csproj.name})")
    subprocess.run(
        [
            "dotnet", "publish", str(csproj),
            "-c", "Release",
            "-r", TARGET_RID,
            "--self-contained", "true",
            "-p:PublishSingleFile=false",
            "-o", str(out_dir),
        ],
        check=True,
    )
    return out_dir

def build_single_cs(cs_file: Path, out_dir: Path) -> Path:
    _ensure_dotnet()
    cs_file = Path(cs_file).resolve()
    out_dir = Path(out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    proj = out_dir / "_avua_single"
    proj.mkdir(exist_ok=True)
    (proj / "Single.csproj").write_text(
        "<Project Sdk=\"Microsoft.NET.Sdk\">\n"
        "  <PropertyGroup>\n"
        "    <OutputType>Exe</OutputType>\n"
        "    <TargetFramework>net8.0</TargetFramework>\n"
        "    <Nullable>enable</Nullable>\n"
        "    <ImplicitUsings>enable</ImplicitUsings>\n"
        "    <AssemblyName>AvuaSingle</AssemblyName>\n"
        "  </PropertyGroup>\n"
        "</Project>\n"
    )
    shutil.copy(cs_file, proj / "Program.cs")
    return build_dotnet_project(proj, out_dir)
