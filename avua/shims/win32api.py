"""pywin32 uyumlulugu. MessageBox -> termux-notification."""
import os
import shutil
import subprocess
import time


def GetTickCount():
    return int(time.monotonic() * 1000)


def Sleep(ms):
    time.sleep(ms / 1000.0)


def Beep(freq, dur):
    # Termux'ta system beep yok; sessizce gec
    return None


def GetSystemMetrics(n):
    # Ekran boyutu; ortamdan oku
    return 1080  # varsayilan


def MessageBox(hwnd, text, caption, style):
    title = caption or "avua"
    if shutil.which("termux-notification"):
        subprocess.run(
            ["termux-notification", "--title", str(title), "--content", str(text)],
            check=False,
        )
    else:
        print(f"[MessageBox] {title}: {text}", flush=True)
    return 1  # IDOK


def WinExec(cmd, style=1):
    return subprocess.run(cmd, shell=True).returncode


def GetModuleFileName(handle, filename=None):
    return os.path.abspath(filename or __file__)
