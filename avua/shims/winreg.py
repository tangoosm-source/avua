"""Windows kayit defteri shim'i. JSON dosyasina yazar."""
import json
import os
from pathlib import Path

HKEY_CURRENT_USER = 0x80000001
HKEY_LOCAL_MACHINE = 0x80000002
HKEY_CLASSES_ROOT = 0x80000000
HKEY_USERS = 0x80000003
HKEY_CURRENT_CONFIG = 0x80000005

REG_SZ = 1
REG_EXPAND_SZ = 2
REG_DWORD = 4
REG_QWORD = 11

_BACKING = Path(
    os.environ.get("AVUA_REGISTRY", str(Path.home() / ".avua" / "registry.json"))
).expanduser()

def _load() -> dict:
    if _BACKING.exists():
        try:
            return json.loads(_BACKING.read_text())
        except Exception:
            return {}
    return {}

def _save(d: dict) -> None:
    _BACKING.parent.mkdir(parents=True, exist_ok=True)
    _BACKING.write_text(json.dumps(d, indent=2))

def _key(hkey, sub_key):
    return f"{hkey}\\{sub_key}".strip("\\")

def OpenKey(key, sub_key, reserved=0, access=0):
    return _key(key, sub_key)

def CreateKey(key, sub_key):
    k = _key(key, sub_key)
    d = _load(); d.setdefault(k, {}); _save(d)
    return k

def SetValueEx(key, value_name, reserved, type_, value):
    d = _load()
    d.setdefault(str(key), {})[value_name or ""] = value
    _save(d)

def QueryValueEx(key, value_name):
    d = _load().get(str(key), {})
    if value_name not in d:
        raise FileNotFoundError(value_name)
    return d[value_name], REG_SZ

def DeleteValue(key, value_name):
    d = _load()
    d.get(str(key), {}).pop(value_name, None)
    _save(d)

def DeleteKey(key, sub_key):
    d = _load()
    d.pop(_key(key, sub_key), None)
    _save(d)

def CloseKey(key):
    return None
