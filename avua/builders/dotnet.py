import shutil
import subprocess
import tempfile
from pathlib import Path

TARGET_RID = "linux-bionic-arm64"

def _ensure_dotnet():
    if shutil.which("dotnet") is None:
        raise RuntimeError(
            "dotnet SDK bulunamadi. Kurmak icin: pkg install dotnet-sdk-8.0"
        )

def build_dotnet_project(src_dir: Path, out_dir: Path) -> Path:
    _ensure_dotnet()
    src_dir = Path(src_dir).resolve()
    out_dir = Path(out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    csprojs = list(src_dir.glob("*.csproj")) or list(src_dir.rglob("*.csproj"))
    if not csprojs:
        raise RuntimeError(f"csproj bulunamadi: {src_dir}")
    csproj = csprojs[0]

    print(f"[avua] dotnet publish -> {TARGET_RID}")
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
