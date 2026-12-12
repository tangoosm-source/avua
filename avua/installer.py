import json
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request
import zipfile
from pathlib import Path

INSTALLED_FILE = Path.home() / ".avua" / "installed.json"
INSTALL_DIR = Path.home() / ".avua" / "installed"


def _load():
    if INSTALLED_FILE.exists():
        try:
            return json.loads(INSTALLED_FILE.read_text())
        except Exception:
            return {}
    return {}


def _save(data):
    INSTALLED_FILE.parent.mkdir(parents=True, exist_ok=True)
    INSTALLED_FILE.write_text(json.dumps(data, indent=2))


def _is_git_url(url: str) -> bool:
    if url.startswith("git@"):
        return True
    if url.endswith(".git"):
        return True
    if "github.com" in url and not url.endswith((".zip", ".tar.gz", ".tgz")):
        return True
    return False


def _fetch(url: str, dest: Path) -> Path:
    dest.mkdir(parents=True, exist_ok=True)
    if _is_git_url(url):
        subprocess.run(
            ["git", "clone", "--depth", "1", url, str(dest)],
            check=True,
        )
        return dest
    # arsiv
    with tempfile.NamedTemporaryFile(delete=False) as f:
        tmp_archive = Path(f.name)
    try:
        print(f"[avua] indiriliyor: {url}")
        urllib.request.urlretrieve(url, tmp_archive)
        if url.endswith(".zip"):
            with zipfile.ZipFile(tmp_archive) as z:
                z.extractall(dest)
        else:
            with tarfile.open(tmp_archive) as t:
                t.extractall(dest)
    finally:
        tmp_archive.unlink(missing_ok=True)
    # tek ust dizin -> flatten
    items = list(dest.iterdir())
    if len(items) == 1 and items[0].is_dir():
        return items[0]
    return dest


def install_from_url(url: str, name: str | None = None) -> int:
    INSTALL_DIR.mkdir(parents=True, exist_ok=True)
    if name is None:
        # https://github.com/x/y(.git) -> y ; https://x/y.zip -> y
        name = Path(url.rstrip("/")).name
        if name.endswith(".git"):
            name = name[:-4]
        for suf in (".zip", ".tar.gz", ".tgz"):
            if name.endswith(suf):
                name = name[: -len(suf)]

    tmp = Path(tempfile.mkdtemp(prefix="avua_install_"))
    try:
        src = _fetch(url, tmp / "src")
        dest = INSTALL_DIR / name
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(src, dest)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    data = _load()
    data[name] = {"url": url, "path": str(dest)}
    _save(data)

    print(f"[avua] kuruldu: {dest}")
    print(f"[avua] calistirmak icin: avua run '{dest}'")
    return 0


def list_installed() -> int:
    data = _load()
    if not data:
        print("[avua] kurulu paket yok.")
        return 0
    for name, info in data.items():
        print(f"  {name}  ->  {info['path']}  ({info['url']})")
    return 0


def uninstall(name: str) -> int:
    data = _load()
    if name not in data:
        raise SystemExit(f"[avua] kurulu degil: {name}")
    path = Path(data[name]["path"])
    if path.exists():
        shutil.rmtree(path, ignore_errors=True)
    del data[name]
    _save(data)
    print(f"[avua] kaldirildi: {name}")
    return 0
