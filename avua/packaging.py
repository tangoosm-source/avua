import os
import shutil
import subprocess
import tempfile
from enum import Enum
from pathlib import Path

TARGET_RID = "linux-bionic-arm64"
FW_VERSION = "8.0.34"


class PackMode(str, Enum):
    DEFAULT = "default"
    SELF_CONTAINED = "self-contained"
    LAUNCHER_ONLY = "launcher-only"


def _control(name, version, description, depends):
    lines = [
        f"Package: {name}",
        f"Version: {version}",
        "Architecture: aarch64",
        "Maintainer: avua <avua@users.noreply.github.com>",
    ]
    if depends:
        lines.append(f"Depends: {depends}")
    lines += [
        "Section: misc",
        "Priority: optional",
        f"Description: {description}",
    ]
    return "\n".join(lines) + "\n"


def _mk_755(p: Path):
    p.mkdir(parents=True, exist_ok=True)
    os.chmod(p, 0o755)


def _norm_perms(root: Path):
    """Paketlenecek dosyalarin izinlerini standartlastir."""
    for f in root.rglob("*"):
        if f.is_dir():
            os.chmod(f, 0o755)
        elif f.is_file():
            name = f.name
            if name.endswith(".so") or name.endswith(".dll") or \
               name.endswith(".json") or name.endswith(".pdb") or \
               os.access(f, os.X_OK):
                os.chmod(f, 0o755)
            else:
                os.chmod(f, 0o644)


def _launcher_self_contained(name, lib):
    return (
        "#!/data/data/com.termux/files/usr/bin/bash\n"
        f'LIB="{lib}"\n'
        f'[ -x "$LIB/{name}" ] || chmod +x "$LIB/{name}" 2>/dev/null\n'
        f'exec "$LIB/{name}" "$@"\n'
    )


def _launcher_default(name, lib):
    return (
        "#!/data/data/com.termux/files/usr/bin/bash\n"
        f'LIB="{lib}"\n'
        f'exec dotnet "$LIB/{name}.dll" "$@"\n'
    )


def _launcher_only(name):
    return (
        "#!/data/data/com.termux/files/usr/bin/bash\n"
        f'BUILD="$HOME/.avua/builds/{name}"\n'
        'if [ ! -d "$BUILD" ]; then\n'
        f'  echo "HATA: $BUILD yok. Once: avua build <proje>" >&2\n'
        "  exit 1\n"
        "fi\n"
        f'[ -x "$BUILD/{name}" ] || chmod +x "$BUILD/{name}" 2>/dev/null\n'
        f'exec "$BUILD/{name}" "$@"\n'
    )


def _dpkg_build(staging: Path, out_deb: Path):
    if shutil.which("dpkg-deb") is None:
        raise RuntimeError("dpkg-deb yok. pkg install dpkg")
    if out_deb.exists():
        out_deb.unlink()
    subprocess.run(
        ["dpkg-deb", "--build", "--root-owner-group", str(staging), str(out_deb)],
        check=True,
    )


def _publish(source_dir: Path, out_dir: Path, self_contained: bool):
    if shutil.which("dotnet") is None:
        raise RuntimeError("dotnet yok. pkg install dotnet-sdk-8.0")
    subprocess.run(
        [
            "dotnet", "publish", str(source_dir),
            "-c", "Release",
            "-r", TARGET_RID,
            "--self-contained", "true" if self_contained else "false",
            "-p:PublishSingleFile=false",
            "-o", str(out_dir),
        ],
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
    mode: PackMode = PackMode.DEFAULT,
) -> Path:
    source_dir = Path(source_dir).resolve()
    if mode != PackMode.LAUNCHER_ONLY and not source_dir.is_dir():
        raise FileNotFoundError(source_dir)

    staging = Path(tempfile.mkdtemp(prefix="avua_pack_"))
    build_tmp = None
    try:
        os.chmod(staging, 0o755)
        debian = staging / "DEBIAN"
        _mk_755(debian)

        prefix = staging / "data" / "data" / "com.termux" / "files" / "usr"
        bin_dir = prefix / "bin"
        lib_dir = prefix / "lib" / "avua" / name
        for d in [
            staging / "data",
            staging / "data" / "data",
            staging / "data" / "data" / "com.termux",
            staging / "data" / "data" / "com.termux" / "files",
            prefix, bin_dir, lib_dir,
        ]:
            _mk_755(d)

        if mode == PackMode.LAUNCHER_ONLY:
            (bin_dir / name).write_text(_launcher_only(name))
            os.chmod(bin_dir / name, 0o755)
            final_depends = ""
        else:
            self_contained = (mode == PackMode.SELF_CONTAINED)
            build_tmp = Path(tempfile.mkdtemp(prefix="avua_build_"))
            _publish(source_dir, build_tmp, self_contained)

            entry = entry_dll[:-4] if entry_dll and entry_dll.endswith(".dll") else (entry_dll or source_dir.name)

            for f in build_tmp.iterdir():
                if f.is_file():
                    shutil.copy2(f, lib_dir / f.name)
                else:
                    shutil.copytree(f, lib_dir / f.name)

            # IZINLERI NORMALLESTIR
            _norm_perms(lib_dir)

            installed_lib = f"/data/data/com.termux/files/usr/lib/avua/{name}"
            if self_contained:
                (bin_dir / name).write_text(_launcher_self_contained(entry, installed_lib))
                final_depends = ""
            else:
                (bin_dir / name).write_text(_launcher_default(entry, installed_lib))
                final_depends = depends or "dotnet-sdk-8.0"
            os.chmod(bin_dir / name, 0o755)

        (debian / "control").write_text(
            _control(name, version, description, final_depends)
        )
        os.chmod(debian / "control", 0o644)

        out_deb = Path(out_deb).resolve()
        out_deb.parent.mkdir(parents=True, exist_ok=True)
        _dpkg_build(staging, out_deb)
    finally:
        shutil.rmtree(staging, ignore_errors=True)
        if build_tmp:
            shutil.rmtree(build_tmp, ignore_errors=True)

    return out_deb
