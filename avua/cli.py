import os
import shutil
import subprocess
import sys
from pathlib import Path

from .detector import detect_source_type


def _cmd_dotnet_hello():
    from .runtime_loader import load_runtime, get_runtime_path
    clr = load_runtime()
    rt = get_runtime_path()
    core = rt / "Avua.Core.dll"
    if not core.exists():
        raise RuntimeError(f"Avua.Core.dll yok: {core}")
    clr.AddReference(str(core))
    from Avua.Core import Hello
    print(Hello.Greet("Avua"))


def _find_exe(out_dir: Path, hint: str):
    apphost = dll = None
    for f in out_dir.iterdir():
        if not f.is_file():
            continue
        if f.name == hint:
            apphost = f
        if f.name == hint + ".dll":
            dll = f
    return apphost, dll


def _run_dotnet_output(out_dir: Path, hint: str, extra_args) -> int:
    apphost, dll = _find_exe(out_dir, hint)
    if apphost is not None:
        try:
            os.chmod(apphost, 0o755)
        except Exception:
            pass
        try:
            return subprocess.run([str(apphost)] + (extra_args or [])).returncode
        except (PermissionError, OSError):
            pass
    if dll is None:
        raise SystemExit(f"[avua] '{hint}' bulunamadi: {out_dir}")
    env = os.environ.copy()
    env["DOTNET_ROOT"] = str(out_dir)
    return subprocess.run(["dotnet", str(dll)] + (extra_args or []), env=env).returncode


def _resolve_target(target: str) -> Path:
    """Once dosya/dizin yolu, yoksa ~/.avua/installed/<ad>."""
    p = Path(target).expanduser().resolve()
    if p.exists():
        return p
    installed = Path.home() / ".avua" / "installed" / target
    if installed.exists():
        return installed
    raise SystemExit(f"[avua] bulunamadi: {target}")


def _cmd_run(target: str, extra_args=None):
    from .builders import build_dotnet_project, build_single_cs, find_best_csproj
    from .runners import run_script, run_powershell
    from .translators import run_batch

    p = _resolve_target(target)
    kind = detect_source_type(p)
    print(f"[avua] tur: {kind}")

    if kind in ("dotnet-project", "dotnet-solution"):
        csproj = find_best_csproj(p)
        if csproj is None:
            raise SystemExit(f"[avua] .csproj bulunamadi: {p}")
        name_hint = csproj.stem
        out = Path.home() / ".avua" / "builds" / name_hint
        build_dotnet_project(p, out)
        return _run_dotnet_output(out, name_hint, extra_args)
    if kind == "dotnet-single-cs":
        out = Path.home() / ".avua" / "builds" / (p.stem + "_single")
        build_single_cs(p, out)
        return _run_dotnet_output(out, "AvuaSingle", extra_args)
    if kind == "dotnet-assembly":
        return _run_dotnet_output(p.parent, p.stem, extra_args)
    if kind in ("python", "node", "ruby", "php", "perl"):
        return run_script(p, extra_args)
    if kind == "batch":
        return run_batch(p, extra_args)
    if kind == "powershell":
        return run_powershell(p, extra_args)
    raise SystemExit(f"[avua] '{kind}' icin calistirma yok.")


def _cmd_run_exec(name: str, extra_args=None) -> int:
    out = Path.home() / ".avua" / "builds" / name
    if not out.exists():
        raise SystemExit(f"[avua] derleme yok: {out}")
    return _run_dotnet_output(out, name, extra_args)


def _cmd_build(src: str, build_all: bool = False) -> int:
    from .builders import build_dotnet_project, find_best_csproj
    p = _resolve_target(src)

    if build_all:
        if not (p.is_file() and p.suffix.lower() == ".sln"):
            raise SystemExit("[avua] --all icin .sln verin")
        from .multi_build import build_all as _multi
        results = _multi(p)
        exes = [n for n, r in results.items() if r["exe"] and r["rc"] == 0]
        if exes:
            print("\n[avua] calistirilabilir projeler:")
            for e in exes:
                print(f"  avua run-exec {e}")
        return 0 if all(r["rc"] == 0 for r in results.values()) else 1

    csproj = find_best_csproj(p) if p.is_dir() else p
    if csproj is None:
        raise SystemExit(f"[avua] .csproj bulunamadi: {p}")
    out = Path.home() / ".avua" / "builds" / csproj.stem
    build_dotnet_project(p, out)
    print(f"[avua] cikti: {out}")
    return 0


def _cmd_pack(src: str, name: str | None = None,
              version: str = "1.0.0", mode: str = "default") -> int:
    from .packaging import build_deb, PackMode
    p = _resolve_target(src)
    try:
        mode_enum = PackMode(mode)
    except ValueError:
        raise SystemExit(
            f"[avua] gecersiz mod: {mode} (default|self-contained|launcher-only)"
        )
    pkg_name = name or f"avua-{p.name.lower()}"
    out_deb = Path.cwd() / f"{pkg_name}_{version}_aarch64.deb"
    print(f"[avua] mod: {mode}")
    build_deb(source_dir=p, out_deb=out_deb, name=pkg_name,
              version=version, mode=mode_enum)
    size_mb = out_deb.stat().st_size / (1024 * 1024)
    print(f"[avua] hazir: {out_deb} ({size_mb:.1f} MB)")
    print(f"[avua] kurmak icin: dpkg -i {out_deb.name}")
    return 0


def _cmd_install(url: str, name: str | None = None) -> int:
    from .installer import install_from_url
    return install_from_url(url, name)


def _cmd_installed() -> int:
    from .installer import list_installed
    return list_installed()


def _cmd_uninstall(name: str) -> int:
    from .installer import uninstall
    return uninstall(name)


def _cmd_shim(name: str) -> int:
    shims = Path(__file__).parent / "shims"
    target = shims / f"{name}.py"
    if target.exists():
        print(f"[avua] shim: {target}")
        print(f"[avua] kullanim: PYTHONPATH={shims} python <script.py>")
        return 0
    print(f"[avua] '{name}' yok. Mevcut:")
    for f in sorted(shims.glob("*.py")):
        if f.name != "__init__.py":
            print(f"  - {f.stem}")
    for d in sorted(shims.iterdir()):
        if d.is_dir() and (d / "__init__.py").exists():
            print(f"  - {d.name} (paket)")
    return 1


def _cmd_doctor() -> int:
    for c in ["dotnet", "python", "node", "ruby", "php", "perl", "pwsh",
              "dpkg-deb", "ar", "git"]:
        print(f"  {c:10s}: {'OK' if shutil.which(c) else 'YOK'}")
    from .runtime_loader import get_runtime_path
    rt = get_runtime_path()
    print(f"  runtime   : {rt} ({'OK' if rt.exists() else 'YOK'})")
    return 0


def _usage():
    print(
        "Kullanim:\n"
        "  avua                                 # .NET smoke test\n"
        "  avua run <yol|ad> [args]             # kaynak calistir (ad=kurulu paket)\n"
        "  avua run-exec <ad> [args]            # ~/.avua/builds/<ad>'i calistir\n"
        "  avua build <dizin>                   # tek proje derle\n"
        "  avua build --all <sln>               # .sln icindeki tumunu derle\n"
        "  avua pack <dizin> [ad] [ver]         # .deb (varsayilan)\n"
        "  avua pack <dizin> [ad] [ver] --self-contained\n"
        "  avua pack <dizin> [ad] [ver] --launcher-only\n"
        "  avua install <url> [ad]              # git/zip/tar.gz indir+kur\n"
        "  avua installed                       # kurulu listele\n"
        "  avua uninstall <ad>                  # kaldir\n"
        "  avua shim <ad>                       # Windows shim bilgisi\n"
        "  avua doctor                          # ortam kontrolu\n"
    )


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        return _cmd_dotnet_hello()
    cmd, *rest = args
    if cmd == "run":
        if not rest: _usage(); return 2
        return _cmd_run(rest[0], rest[1:])
    if cmd == "run-exec":
        if not rest: _usage(); return 2
        return _cmd_run_exec(rest[0], rest[1:])
    if cmd == "build":
        if not rest: _usage(); return 2
        all_flag = "--all" in rest
        target = next((r for r in rest if r != "--all"), None)
        if target is None: _usage(); return 2
        return _cmd_build(target, build_all=all_flag)
    if cmd == "pack":
        if not rest: _usage(); return 2
        args_pack = [a for a in rest if not a.startswith("--")]
        mode = "default"
        if "--self-contained" in rest: mode = "self-contained"
        elif "--launcher-only" in rest: mode = "launcher-only"
        src = args_pack[0]
        name = args_pack[1] if len(args_pack) > 1 else None
        ver = args_pack[2] if len(args_pack) > 2 else "1.0.0"
        return _cmd_pack(src, name, ver, mode)
    if cmd == "install":
        if not rest: _usage(); return 2
        url = rest[0]
        name = rest[1] if len(rest) > 1 else None
        return _cmd_install(url, name)
    if cmd == "installed":
        return _cmd_installed()
    if cmd == "uninstall":
        if not rest: _usage(); return 2
        return _cmd_uninstall(rest[0])
    if cmd == "shim":
        if not rest: _usage(); return 2
        return _cmd_shim(rest[0])
    if cmd == "doctor":
        return _cmd_doctor()
    if cmd in ("-h", "--help", "help"):
        _usage(); return 0
    return _cmd_dotnet_hello()
