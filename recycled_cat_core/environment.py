import sys
import ctypes

if sys.platform == "win32":
    import win32gui
    import win32con

class DesktopEnvironment:
    def __init__(self, own_hwnd=None):
        self.own_hwnd = own_hwnd
        self.window_rects = []

    def is_window_cloaked(self, hwnd):
        if sys.platform != "win32":
            return False
        try:
            cloaked = ctypes.c_int(0)
            ctypes.windll.dwmapi.DwmGetWindowAttribute(
                ctypes.wintypes.HWND(hwnd),
                14,
                ctypes.byref(cloaked),
                ctypes.sizeof(cloaked)
            )
            return cloaked.value != 0
        except Exception:
            return False

    def scan_windows(self):
        if sys.platform != "win32":
            return []
        rects = []
        ignore_titles = {
            "Program Manager", "Settings", "Windows Input Experience",
            "Liquid Cat Dashboard", "NVIDIA GeForce Overlay", "Microsoft Text Input Application"
        }

        def enum_handler(hwnd, _):
            if hwnd == self.own_hwnd:
                return True
            if win32gui.IsWindowVisible(hwnd) and not win32gui.IsIconic(hwnd):
                if self.is_window_cloaked(hwnd):
                    return True
                title = win32gui.GetWindowText(hwnd).strip()
                if title and title not in ignore_titles:
                    style = win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE)
                    if not (style & win32con.WS_EX_TOOLWINDOW) and not (style & win32con.WS_EX_TRANSPARENT):
                        placement = win32gui.GetWindowPlacement(hwnd)
                        if placement[1] == win32con.SW_SHOWMAXIMIZED:
                            return True
                        try:
                            l, t, r, b = win32gui.GetWindowRect(hwnd)
                            if (r - l) > 200 and (b - t) > 120 and t > 100:
                                rects.append((l, t, r, b))
                        except Exception:
                            pass
            return True

        try:
            win32gui.EnumWindows(enum_handler, None)
        except Exception:
            pass
        self.window_rects = rects[:4]
        return self.window_rects