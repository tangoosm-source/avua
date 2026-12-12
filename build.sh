#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

ROOT="/storage/emulated/0/avua"
cd "$ROOT"

FW_VERSION="8.0.34"
FW_DIR="avua/runtime/shared/Microsoft.NETCore.App/$FW_VERSION"

echo "[1/7] Temizlik..."
rm -rf avua/runtime
mkdir -p avua/runtime

echo "[2/7] dotnet publish..."
dotnet publish src/Avua.Cli/Avua.Cli.csproj \
    -c Release -r linux-bionic-arm64 --self-contained true \
    -o avua/runtime

echo "[3/7] Framework dizini: $FW_DIR"
mkdir -p "$FW_DIR"

echo "[4/7] Host + yerel kutuphaneler kopyalaniyor..."
for f in libhostfxr.so libhostpolicy.so libcoreclr.so \
         libSystem.Native.so libSystem.Globalization.Native.so \
         libSystem.IO.Compression.Native.so; do
    [ -f "avua/runtime/$f" ] && cp "avua/runtime/$f" "$FW_DIR/"
done

echo "[5/7] Framework DLL'leri ve deps.json..."
find avua/runtime -maxdepth 1 -name "*.dll" ! -name "Avua.*" -exec cp {} "$FW_DIR/" \;

DEPS_SRC=$(find $PREFIX/lib/dotnet/shared/Microsoft.NETCore.App -name "Microsoft.NETCore.App.deps.json" 2>/dev/null | head -n 1)
[ -n "$DEPS_SRC" ] && cp "$DEPS_SRC" "$FW_DIR/"

echo "[6/7] runtimeconfig.json duzenleniyor..."
python3 - <<'PYEOF'
import json, pathlib
p = pathlib.Path("/storage/emulated/0/avua/avua/runtime/Avua.Cli.runtimeconfig.json")
data = json.loads(p.read_text())
rt = data.get("runtimeOptions", {})
if "includedFrameworks" in rt:
    rt["framework"] = rt.pop("includedFrameworks")[0]
    p.write_text(json.dumps(data, indent=2))
PYEOF

echo "[7/7] Kontrol:"
ls -la "$FW_DIR/libcoreclr.so" "$FW_DIR/libSystem.Native.so" "$FW_DIR/Microsoft.NETCore.App.deps.json"
echo "[OK] Build tamam."
