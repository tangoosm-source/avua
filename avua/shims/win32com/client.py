"""win32com.client stub."""
import pywintypes

def Dispatch(prog_id, *args, **kwargs):
    raise pywintypes.com_error(
        f"win32com Dispatch desteklenmiyor (mobil): {prog_id}"
    )

def DispatchEx(*args, **kwargs):
    return Dispatch(*args, **kwargs)

def gencache(*args, **kwargs):
    raise pywintypes.com_error("gencache mobilde desteklenmiyor")
