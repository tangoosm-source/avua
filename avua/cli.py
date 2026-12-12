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
    core_dll = rt / "Avua.Core.dll"
    if not core_dll.exists():
        raise RuntimeError(f"Avua.Core.dll bulunamadi: {core_dll}")
    clr.AddReference(str(core_dll))
    from Avua.Core import Hello
    print(Hello.Greet("Avua"))

def _find_exe(out_dir: Path, name_hint: str) -> tuple[Path | None, Path | None]:
    apphost = None
    dll = None
    for f in out_dir.iterdir():
        if not f.is_file():
            continue
        if f.name == name_hint:
            apphost = f
        if f.name == name_hint + ".dll":
            dll = f
    hint = name_hint.lower()
    if apphost is None:
        for f in out_dir.iterdir():
            if f.is_file() and f.suffix == "" and f.name.lower() == hint:
                apphost = f; break
    if dll is None:
        for f in out_dir.iterdir():
            if f.is_file() and f.name.lower() == hint + ".dll":
                dll = f; break
    return apphost, dll

def _run_dotnet_output(out_dir: Path, name_hint: str, extra_args) -> int:
    apphost, dll = _find_exe(out_dir, name_hint)

    if apphost is not None:
        try:
            os.chmod(apphost, 0o755)
        except Exception:
            pass
        try:
            print(f"[avua] calistiriliyor (apphost): {apphost}")
            return subprocess.run([str(apphost)] + (extra_args or [])).returncode
        except (PermissionError, OSError) as e:
            print(f"[avua] apphost calistirilamadi ({e}); dotnet fallback")

    if dll is None:
        raise SystemExit(
            f"[avua] '{name_hint}(.dll)?' cikti dizininde bulunamadi: {out_dir}"
        )

    if shutil.which("dotnet") is None:
        raise SystemExit("[avua] apphost calismadi ve dotnet yok.")

    env = os.environ.copy()
    env["DOTNET_ROOT"] = str(out_dir)
    print(f"[avua] calistiriliyor (dotnet): {dll}")
    return subprocess.run(["dotnet", str(dll)] + (extra_args or []), env=env).returncode

def _cmd_run(target: str, extra_args=None):
    from .builders import build_dotnet_project, build_single_cs
    from .runners import run_script, run_powershell
    from .translators import run_batch

    p = Path(target).resolve()
    if not p.exists():
        raise SystemExit(f"[avua] bulunamadi: {p}")

    kind = detect_source_type(p)
    print(f"[avua] tur: {kind}")

    if kind in ("dotnet-project", "dotnet-solution"):
        name_hint = p.name
        out = Path.home() / ".avua" / "builds" / name_hint
        build_dotnet_project(p, out)
        return _run_dotnet_output(out, name_hint, extra_args)

    if kind == "dotnet-single-cs":
        out = Path.home() / ".avua" / "builds" / (p.stem + "_single")
        build_single_cs(p, out)
        return _run_dotnet_output(out, "AvuaSingle", extra_args)

    if kind in ("python", "node", "ruby", "php", "perl"):
        return run_script(p, extra_args)

    if kind == "batch":
        return run_batch(p, extra_args)

    if kind == "powershell":
        return run_powershell(p, extra_args)

    raise SystemExit(f"[avua] '{kind}' turu icin otomatik calistirma desteklenmiyor.")

def _cmd_run_exec(name: str, extra_args=None):
    out = Path.home() / ".avua" / "builds" / name
    if not out.exists():
        raise SystemExit(f"[avua] derleme bulunamadi: {out}\nOnce: avua build <proje>")
    return _run_dotnet_output(out, name, extra_args)

def _cmd_build(src: str, build_all: bool = False):
    from .builders import build_dotnet_project

    p = Path(src).resolve()
    if not p.exists():
        raise SystemExit(f"[avua] bulunamadi: {p}")

    if build_all:
        if not (p.is_file() and p.suffix.lower() == ".sln"):
            raise SystemExit("[avua] --all icin bir .sln dosyasi verin")
        from .multi_build import build_all as _multi
        results = _multi(p)
        exes = [n for n, r in results.items() if r["exe"] and r["rc"] == 0]
        if exes:
            print("\n[avua] calistirilabilir projeler:")
            for e in exes:
                print(f"  avua run-exec {e}")
        return 0 if all(r["rc"] == 0 for r in results.values()) else 1

    out = Path.home() / ".avua" / "builds" / p.name
    build_dotnet_project(p, out)
    print(f"[avua] cikti: {out}")
    return 0

def _cmd_pack(src: str, name: str | None = None, version: str = "1.0.0"):
    from .builders import build_dotnet_project
    from .packaging import build_deb

    p = Path(src).resolve()
    if not p.exists():
        raise SystemExit(f"[avua] bulunamadi: {p}")

    pkg_name = name or f"avua-{p.name.lower()}"
    out_build = Path.home() / ".avua" / "builds" / p.name
    print(f"[avua] derleniyor -> {out_build}")
    build_dotnet_project(p, out_build)

    out_deb = Path.cwd() / f"{pkg_name}_{version}_aarch64.deb"
    print(f"[avua] paketleniyor -> {out_deb}")
    build_deb(out_build, out_deb, pkg_name, version)
    print(f"[avua] hazir: {out_deb}")
    print(f"[avua] kurmak icin: dpkg -i {out_deb.name}")
    return 0

def _cmd_shim(name: str):
    shims_dir = Path(__file__).parent / "shims"
    target = shims_dir / f"{name}.py"
    if target.exists():
        print(f"[avua] shim mevcut: {target}")
        print(f"[avua] kullanim: PYTHONPATH={shims_dir} python <script.py>")
    else:
        print(f"[avua] '{name}' shim'i yok. Mevcut shim'ler:")
        for f in sorted(shims_dir.glob("*.py")):
            if f.name != "__init__.py":
                print(f"  - {f.stem}")

def _cmd_doctor():
    checks = ["dotnet", "python", "node", "ruby", "php", "perl", "pwsh", "ar", "dpkg"]
    for c in checks:
        print(f"  {c:8s}: {'OK' if shutil.which(c) else 'YOK'}")
    from .runtime_loader import get_runtime_path
    rt = get_runtime_path()
    print(f"  runtime : {rt} ({'OK' if rt.exists() else 'YOK'})")

def _usage():
    print(
        "Kullanim:\n"
        "  avua                          # .NET CoreCLR smoke test\n"
        "  avua run <yol> [args]         # kaynak paket/dosya calistir\n"
        "  avua build <dizin>            # .NET projesini mobil icin derle\n"
        "  avua build --all <sln>        # .sln icindeki tum projeleri derle\n"
        "  avua run-exec <ad> [args]     # ~/.avua/builds/<ad>'i calistir\n"
        "  avua pack <dizin> [ad] [ver]  # .deb paketi uret\n"
        "  avua shim <ad>                # Windows shim'i hakkinda bilgi\n"
        "  avua doctor                   # ortam kontrolu\n"
    )

def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        return _cmd_dotnet_hello()

    cmd, *rest = args

    if cmd == "run":
        if not rest:
            _usage(); return 2
        return _cmd_run(rest[0], rest[1:])

    if cmd == "run-exec":
        if not rest:
            _usage(); return 2
        return _cmd_run_exec(rest[0], rest[1:])

    if cmd == "build":
        if not rest:
            _usage(); return 2
        all_flag = "--all" in rest
        target = next((r for r in rest if r != "--all"), None)
        if target is None:
            _usage(); return 2
        return _cmd_build(target, build_all=all_flag)

    if cmd == "pack":
        if not rest:
            _usage(); return 2
        src = rest[0]
        name = rest[1] if len(rest) > 1 else None
        ver = rest[2] if len(rest) > 2 else "1.0.0"
        return _cmd_pack(src, name, ver)

    if cmd == "shim":
        if not rest:
            _usage(); return 2
        return _cmd_shim(rest[0])

    if cmd == "doctor":
        return _cmd_doctor()

    if cmd in ("-h", "--help", "help"):
        _usage(); return 0

    return _cmd_dotnet_hello()
