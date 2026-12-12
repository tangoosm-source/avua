import os
import re
import shutil

GENERIC_READ = 0x80000000
GENERIC_WRITE = 0x40000000
OPEN_EXISTING = 3
OPEN_ALWAYS = 4
CREATE_ALWAYS = 2
CREATE_NEW = 1
INVALID_HANDLE_VALUE = -1


def _norm_path(path):
    if isinstance(path, (bytes, bytearray)):
        path = path.decode()
    path = str(path)
    tmp = os.environ.get("TMPDIR") or "/data/data/com.termux/files/usr/tmp"
    if path == "/tmp":
        return tmp
    if path.startswith("/tmp/"):
        return tmp + path[4:]
    if re.match(r"^[A-Za-z]:[\\/]", path):
        raise OSError(f"Windows yolu mobilde desteklenmiyor: {path}")
    return path


class _Handle:
    def __init__(self, f):
        self._f = f


def CreateFile(path, access, share, sec, disposition, flags, template):
    path = _norm_path(path)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    mode = "r+b"
    if disposition == CREATE_ALWAYS:
        mode = "wb"
    elif disposition == CREATE_NEW:
        if os.path.exists(path):
            raise OSError("Dosya zaten var")
        mode = "wb"
    elif disposition == OPEN_ALWAYS:
        mode = "ab"
    return _Handle(open(path, mode))


def ReadFile(handle, n):
    return handle._f.read(n), None


def WriteFile(handle, data):
    handle._f.write(data)
    return len(data), None


def CloseHandle(handle):
    if hasattr(handle, "_f"):
        handle._f.close()


def GetFileAttributes(path):
    path = _norm_path(path)
    if not os.path.exists(path):
        raise OSError("Dosya yok")
    return 0x80


def DeleteFile(path):
    os.remove(_norm_path(path))


def MoveFile(src, dst):
    os.rename(_norm_path(src), _norm_path(dst))


def CopyFile(src, dst, fail_if_exists=True):
    src, dst = _norm_path(src), _norm_path(dst)
    if fail_if_exists and os.path.exists(dst):
        raise OSError("Hedef var")
    shutil.copy2(src, dst)
