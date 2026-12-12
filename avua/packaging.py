import os
import shutil
import subprocess
import tempfile
from pathlib import Path

def _write_control(debian_dir: Path, name: str, version: str,
                   description: str, depends: str):
    ctrl = (
        f"Package: {name}\n"
        f"Version: {version}\n"
        f"Architecture: aarch64\n"
        f"Maintainer: avua <avua@localhost>\n"
    )
    if depends:
        ctrl += f"Depends: {depends}\n"
    ctrl += (
        f"Section: misc\n"
        f"Priority: optional\n"
        f"Description: {description}\n"
    )
    (debian_dir / "control").write_text(ctrl)
    os.chmod(debian_dir / "control", 0o644)

def _write_launcher(dest_bin: Path, name: str, dotnet_dir: str, entry_dll: str):
    content = (
        "#!/data/data/com.termux/files/usr/bin/bash\n"
        f'DOTNET_ROOT="{dotnet_dir}"\n'
        "export DOTNET_ROOT\n"
        f'exec dotnet "{dotnet_dir}/{entry_dll}" "$@"\n'
    )
    dest_bin.write_text(content)
    os.chmod(dest_bin, 0o755)

def _build_with_dpkg(staging: Path, out_deb: Path):
    if shutil.which("dpkg-deb") is None:
        raise RuntimeError("dpkg-deb bulunamadi. Kurmak icin: pkg install dpkg")
    if out_deb.exists():
        out_deb.unlink()
    subprocess.run(
        ["dpkg-deb", "--build", "--root-owner-group",
         str(staging), str(out_deb)],
        check=True,
    )

def build_deb(
    source_dir: Path,
    out_deb: Path,
    name: str,
    version: str = "1.0.0",
    entry_dll: str | None = None,
    description: str = "avua paketi",
    depends: str = "",
) -> Path:
    source_dir = Path(source_dir).resolve()
    if not source_dir.is_dir():
        raise FileNotFoundError(source_dir)

    if entry_dll is None:
        candidate = source_dir / (source_dir.name + ".dll")
        if candidate.exists():
            entry_dll = candidate.name
        else:
            dlls = sorted(source_dir.glob("*.dll"))
            if not dlls:
                raise RuntimeError(f"Kaynakta DLL yok: {source_dir}")
            entry_dll = dlls[0].name

    staging = Path(tempfile.mkdtemp(prefix="avua_pack_"))
    try:
        # dpkg-deb: DEBIAN ve staging kokunun izinleri 0755-0775 araliginda olmali
        os.chmod(staging, 0o755)

        debian_dir = staging / "DEBIAN"
        debian_dir.mkdir()
        os.chmod(debian_dir, 0o755)
        _write_control(debian_dir, name, version, description, depends)

        prefix = staging / "data" / "data" / "com.termux" / "files" / "usr"
        bin_dir = prefix / "bin"
        lib_dir = prefix / "lib" / "avua" / name
        bin_dir.mkdir(parents=True)
        lib_dir.mkdir(parents=True)
        # dizin izinleri: dpkg bunlari oldugu gibi kurar
        for d in [staging / "data",
                  staging / "data" / "data",
                  staging / "data" / "data" / "com.termux",
                  staging / "data" / "data" / "com.termux" / "files",
                  prefix, bin_dir, lib_dir]:
            os.chmod(d, 0o755)

        for f in source_dir.iterdir():
            if f.is_file():
                shutil.copy2(f, lib_dir / f.name)
            else:
                shutil.copytree(f, lib_dir / f.name)

        installed_lib = f"/data/data/com.termux/files/usr/lib/avua/{name}"
        _write_launcher(bin_dir / name, name, installed_lib, entry_dll)

        out_deb = Path(out_deb).resolve()
        out_deb.parent.mkdir(parents=True, exist_ok=True)
        _build_with_dpkg(staging, out_deb)
    finally:
        shutil.rmtree(staging, ignore_errors=True)

    return out_deb
