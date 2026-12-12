import os
from pathlib import Path

FW_VERSION = "8.0.34"

def get_runtime_path() -> Path:
    return Path(__file__).parent / "runtime"

def load_runtime():
    rt = get_runtime_path()
    fw = rt / "shared" / "Microsoft.NETCore.App" / FW_VERSION
    runtimeconfig = rt / "Avua.Cli.runtimeconfig.json"
    if not runtimeconfig.exists():
        raise RuntimeError(f"Runtime bulunamadi: {rt}")

    # Yerel kutuphaneler icin arama yolu (framework dizini + kok)
    ld = os.environ.get("LD_LIBRARY_PATH", "")
    os.environ["LD_LIBRARY_PATH"] = f"{fw}:{rt}:{ld}"
    os.environ["DOTNET_ROOT"] = str(rt)
    os.environ["PYTHONNET_RUNTIME"] = "coreclr"
    # Android'de ICU bulunmayabilir -> invariant globalization
    os.environ["DOTNET_SYSTEM_GLOBALIZATION_INVARIANT"] = "1"

    # Trace'i kapali tut
    os.environ.pop("COREHOST_TRACE", None)
    os.environ.pop("COREHOST_TRACEFILE", None)

    from pythonnet import load
    load("coreclr", runtime_config=str(runtimeconfig), dotnet_root=str(rt))

    import clr
    return clr
