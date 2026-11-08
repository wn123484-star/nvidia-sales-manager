import sys
import math
import random
import ctypes
from ctypes import wintypes
from PySide6.QtGui import QColor, QPen, QBrush
from PySide6.QtCore import Qt, QPointF, QRectF

if sys.platform == "win32":
    import win32gui
    import win32api
    import win32con


LVM_FIRST = 0x1000
LVM_GETITEMCOUNT = LVM_FIRST + 4
LVM_SETITEMPOSITION = LVM_FIRST + 15
LVM_GETITEMPOSITION = LVM_FIRST + 16
LVM_SETITEMPOSITION32 = LVM_FIRST + 49
LVS_AUTOARRANGE = 0x0100
PROCESS_VM_OPERATION = 0x0008
PROCESS_VM_READ = 0x0010
PROCESS_VM_WRITE = 0x0020
MEM_COMMIT = 0x1000
MEM_RELEASE = 0x8000
PAGE_READWRITE = 0x04


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class DesktopIconInteractor:
    def __init__(self, screen_w=1920, screen_h=1080):
        self.screen_w = screen_w
        self.screen_h = screen_h
        self.dpi_scale_x = 1.0
        self.dpi_scale_y = 1.0
        self.listview_hwnd = None
        self.icon_count = 0
        self.icons = []
        self.active_heists = {}
        self.visual_ripples = []
        self.enabled = False
        self.scan_timer = 0.0
        self.refresh_real_icons()

    def find_desktop_listview(self):
        if sys.platform != "win32":
            return None
        self.listview_hwnd = None
        try:
            progman = win32gui.FindWindow("Progman", None)
            def_view = win32gui.FindWindowEx(progman, 0, "SHELLDLL_DefView", None)
            if def_view:
                self.listview_hwnd = win32gui.FindWindowEx(def_view, 0, "SysListView32", None)
            if not self.listview_hwnd:
                def enum_worker(hwnd, _):
                    dv = win32gui.FindWindowEx(hwnd, 0, "SHELLDLL_DefView", None)
                    if dv:
                        self.listview_hwnd = win32gui.FindWindowEx(dv, 0, "SysListView32", None)
                        return False
                    return True
                win32gui.EnumWindows(enum_worker, None)

            if self.listview_hwnd:
                try:
                    l, t, r, b = win32gui.GetWindowRect(self.listview_hwnd)
                    phys_w = max(1, r - l)
                    phys_h = max(1, b - t)
                    if phys_w > 400 and phys_h > 300:
                        self.dpi_scale_x = phys_w / float(self.screen_w)
                        self.dpi_scale_y = phys_h / float(self.screen_h)
                except Exception:
                    self.dpi_scale_x = 1.0
                    self.dpi_scale_y = 1.0

                try:
                    style = win32gui.GetWindowLong(self.listview_hwnd, win32con.GWL_STYLE)
                    if style & LVS_AUTOARRANGE:
                        win32gui.SetWindowLong(self.listview_hwnd, win32con.GWL_STYLE, style & ~LVS_AUTOARRANGE)
                except Exception:
                    pass
        except Exception:
            self.listview_hwnd = None
        return self.listview_hwnd

    def set_win32_icon_pos(self, idx, logical_x, logical_y):
        if sys.platform != "win32" or not self.listview_hwnd:
            return
        phys_x = int(max(4, (logical_x - 32.0) * self.dpi_scale_x))
        phys_y = int(max(4, (logical_y - 32.0) * self.dpi_scale_y))
        try:
            lparam = win32api.MAKELONG(phys_x & 0xFFFF, phys_y & 0xFFFF)
            win32gui.PostMessage(self.listview_hwnd, LVM_SETITEMPOSITION, idx, lparam)
        except Exception:
            pass

        try:
            pid = wintypes.DWORD()
            ctypes.windll.user32.GetWindowThreadProcessId(wintypes.HWND(self.listview_hwnd), ctypes.byref(pid))
            h_proc = ctypes.windll.kernel32.OpenProcess(
                PROCESS_VM_OPERATION | PROCESS_VM_WRITE, False, pid.value
            )
            if h_proc:
                ptr = ctypes.windll.kernel32.VirtualAllocEx(
                    h_proc, None, ctypes.sizeof(POINT), MEM_COMMIT, PAGE_READWRITE
                )
                if ptr:
                    pt = POINT(phys_x, phys_y)
                    written = ctypes.c_size_t(0)
                    ctypes.windll.kernel32.WriteProcessMemory(
                        h_proc, ptr, ctypes.byref(pt), ctypes.sizeof(POINT), ctypes.byref(written)
                    )
                    win32gui.SendMessage(self.listview_hwnd, LVM_SETITEMPOSITION32, idx, ptr)
                    ctypes.windll.kernel32.VirtualFreeEx(h_proc, ptr, 0, MEM_RELEASE)
                ctypes.windll.kernel32.CloseHandle(h_proc)
        except Exception:
            pass

    def refresh_real_icons(self):
        held_indices = {h["idx"] for h in self.active_heists.values()}
        existing_map = {ic["idx"]: ic for ic in self.icons}
        new_icons = []
        hwnd = self.find_desktop_listview()
        colors = ["#fbbf24", "#38bdf8", "#a855f7", "#4ade80", "#f43f5e"]

        if sys.platform == "win32" and hwnd:
            try:
                count = win32gui.SendMessage(hwnd, LVM_GETITEMCOUNT, 0, 0)
                self.icon_count = count
                if 0 < count <= 250:
                    pid = wintypes.DWORD()
                    ctypes.windll.user32.GetWindowThreadProcessId(wintypes.HWND(hwnd), ctypes.byref(pid))
                    h_proc = ctypes.windll.kernel32.OpenProcess(
                        PROCESS_VM_OPERATION | PROCESS_VM_READ | PROCESS_VM_WRITE, False, pid.value
                    )
                    if h_proc:
                        ptr = ctypes.windll.kernel32.VirtualAllocEx(
                            h_proc, None, ctypes.sizeof(POINT), MEM_COMMIT, PAGE_READWRITE
                        )
                        if ptr:
                            pt = POINT()
                            bytes_read = ctypes.c_size_t(0)
                            for i in range(count):
                                if i in held_indices and i in existing_map:
                                    new_icons.append(existing_map[i])
                                    continue
                                win32gui.SendMessage(hwnd, LVM_GETITEMPOSITION, i, ptr)
                                ok = ctypes.windll.kernel32.ReadProcessMemory(
                                    h_proc, ptr, ctypes.byref(pt), ctypes.sizeof(POINT), ctypes.byref(bytes_read)
                                )
                                if ok:
                                    lx = float(pt.x) / self.dpi_scale_x + 32.0
                                    ly = float(pt.y) / self.dpi_scale_y + 32.0
                                    if 0 <= lx <= self.screen_w and 0 <= ly <= self.screen_h:
                                        new_icons.append({
                                            "idx": i,
                                            "x": lx,
                                            "y": ly,
                                            "color": colors[i % len(colors)]
                                        })
                            ctypes.windll.kernel32.VirtualFreeEx(h_proc, ptr, 0, MEM_RELEASE)
                        ctypes.windll.kernel32.CloseHandle(h_proc)
            except Exception:
                pass

        if new_icons:
            self.icons = new_icons
        elif not self.icons:
            self.init_fallback_grid()

    def init_fallback_grid(self):
        idx = 0
        colors = ["#fbbf24", "#38bdf8", "#a855f7", "#4ade80", "#f43f5e"]
        for c in range(3):
            for r in range(8):
                self.icons.append({
                    "idx": idx,
                    "x": float(48 + c * 88),
                    "y": float(54 + r * 94),
                    "color": colors[idx % len(colors)]
                })
                idx += 1
        for c in range(3, 11):
            self.icons.append({
                "idx": idx,
                "x": float(48 + c * 92),
                "y": 48.0,
                "color": colors[idx % len(colors)]
            })
            idx += 1

    def cancel_all_heists(self):
        self.active_heists.clear()
        self.visual_ripples.clear()

    def get_icon_for_cat(self, cx, cy, organizer_mode=False):
        if not self.enabled or not self.icons:
            return None
        held_indices = {h["idx"] for h in self.active_heists.values()}
        avail = [ic for ic in self.icons if ic["idx"] not in held_indices]
        if not avail:
            return None
        if organizer_mode:
            messy = [ic for ic in avail if ic["x"] > 340 or (ic["y"] > 140 and (int(ic["x"] - 48) % 88 > 18))]
            if messy:
                return min(messy, key=lambda ic: math.hypot(ic["x"] - cx, ic["y"] - cy))
        nearby = [ic for ic in avail if math.hypot(ic["x"] - cx, ic["y"] - cy) < 560]
        pool = nearby if nearby else avail
        return random.choice(pool)

    def get_neat_corner_slot(self, exclude_idx=-1):
        max_rows = max(5, min(10, (self.screen_h - 140) // 94))
        for col in range(4):
            for row in range(max_rows):
                sx = float(48 + col * 88)
                sy = float(54 + row * 94)
                occupied = False
                for ic in self.icons:
                    if ic["idx"] != exclude_idx and math.hypot(ic["x"] - sx, ic["y"] - sy) < 44.0:
                        occupied = True
                        break
                if not occupied:
                    return (sx, sy)
        return (48.0 + random.randint(0, 2) * 88.0, 54.0 + random.randint(0, 6) * 94.0)

    def get_chaotic_target(self, cx, cy):
        if cx < self.screen_w * 0.5:
            tx = random.uniform(self.screen_w * 0.58, self.screen_w - 110)
        else:
            tx = random.uniform(140.0, self.screen_w * 0.42)
        ty = random.uniform(140.0, self.screen_h - 120.0)
        return (tx, ty)

    def grab_icon(self, cat_id, cx, cy, target_ic=None):
        if not self.enabled or not self.icons:
            return None
        held_indices = {h["idx"] for h in self.active_heists.values()}
        avail = [ic for ic in self.icons if ic["idx"] not in held_indices]
        if not avail:
            return None
        best_ic = target_ic if (target_ic in avail) else min(avail, key=lambda ic: math.hypot(ic["x"] - cx, ic["y"] - cy))
        heist_data = {
            "idx": best_ic["idx"],
            "x": float(cx),
            "y": float(cy),
            "orig_x": best_ic["x"],
            "orig_y": best_ic["y"],
            "color": best_ic.get("color", "#fbbf24"),
            "ref": best_ic,
            "strain_count": 0
        }
        best_ic["x"] = float(cx)
        best_ic["y"] = float(cy)
        self.active_heists[cat_id] = heist_data
        self.set_win32_icon_pos(best_ic["idx"], cx, cy)
        return heist_data

    def resolve_multi_layer_icon_push(self, active_idx, src_x, src_y):
        held_indices = {h["idx"] for h in self.active_heists.values()}
        pushed_set = set()
        min_sep = 78.0

        for ic in self.icons:
            if ic["idx"] == active_idx or ic["idx"] in held_indices:
                continue
            dx = ic["x"] - src_x
            dy = ic["y"] - src_y
            dist = math.hypot(dx, dy)
            if dist < min_sep:
                if dist < 1.0:
                    dx, dy, dist = random.choice([-1.0, 1.0]), random.uniform(-0.8, 0.8), 1.0
                push_amt = (min_sep - dist) * 1.15 + 10.0
                nx = max(32.0, min(self.screen_w - 64.0, ic["x"] + (dx / dist) * push_amt))
                ny = max(32.0, min(self.screen_h - 92.0, ic["y"] + (dy / dist) * push_amt))
                ic["x"] = nx
                ic["y"] = ny
                self.set_win32_icon_pos(ic["idx"], nx, ny)
                pushed_set.add(ic["idx"])
                self.add_or_refresh_ripple(ic["idx"], nx, ny, ic.get("color", "#38bdf8"))

        for _ in range(3):
            any_moved = False
            for i in range(len(self.icons)):
                a = self.icons[i]
                for j in range(i + 1, len(self.icons)):
                    b = self.icons[j]
                    if b["idx"] == active_idx or b["idx"] in held_indices:
                        continue
                    if a["idx"] == active_idx or a["idx"] in held_indices:
                        continue
                    dx = b["x"] - a["x"]
                    dy = b["y"] - a["y"]
                    dist = math.hypot(dx, dy)
                    if dist < 72.0:
                        if dist < 1.0:
                            dx, dy, dist = 1.0, 0.5, 1.12
                        overlap = (72.0 - dist) * 0.65 + 4.0
                        ux = (dx / dist) * overlap
                        uy = (dy / dist) * overlap
                        a["x"] = max(32.0, min(self.screen_w - 64.0, a["x"] - ux))
                        a["y"] = max(32.0, min(self.screen_h - 92.0, a["y"] - uy))
                        b["x"] = max(32.0, min(self.screen_w - 64.0, b["x"] + ux))
                        b["y"] = max(32.0, min(self.screen_h - 92.0, b["y"] + uy))
                        self.set_win32_icon_pos(a["idx"], a["x"], a["y"])
                        self.set_win32_icon_pos(b["idx"], b["x"], b["y"])
                        pushed_set.add(a["idx"])
                        pushed_set.add(b["idx"])
                        self.add_or_refresh_ripple(a["idx"], a["x"], a["y"], a.get("color", "#38bdf8"))
                        self.add_or_refresh_ripple(b["idx"], b["x"], b["y"], b.get("color", "#38bdf8"))
                        any_moved = True
            if not any_moved:
                break

        return len(pushed_set)

    def add_or_refresh_ripple(self, idx, x, y, color_hex):
        for rp in self.visual_ripples:
            if rp.get("idx") == idx:
                rp["x"] = x
                rp["y"] = y
                rp["life"] = max(rp["life"], 0.85)
                return
        self.visual_ripples.append({
            "idx": idx,
            "x": x, "y": y,
            "vx": 0.0, "vy": -25.0,
            "color": color_hex,
            "life": 0.95
        })

    def move_grabbed_icon(self, cat_id, new_x, new_y):
        if cat_id not in self.active_heists:
            return 0
        h = self.active_heists[cat_id]
        nx = float(max(28.0, min(self.screen_w - 64.0, new_x)))
        ny = float(max(28.0, min(self.screen_h - 90.0, new_y)))
        h["x"] = nx
        h["y"] = ny
        h["ref"]["x"] = nx
        h["ref"]["y"] = ny

        self.set_win32_icon_pos(h["idx"], nx, ny)
        pushed_cnt = self.resolve_multi_layer_icon_push(h["idx"], nx, ny)
        h["strain_count"] = pushed_cnt
        return pushed_cnt

    def release_grabbed_icon(self, cat_id, drop_x=None, drop_y=None):
        if cat_id not in self.active_heists:
            return
        h = self.active_heists.pop(cat_id)
        fx = float(drop_x if drop_x is not None else h["x"])
        fy = float(drop_y if drop_y is not None else h["y"])
        fx = max(28.0, min(self.screen_w - 64.0, fx))
        fy = max(28.0, min(self.screen_h - 90.0, fy))
        h["ref"]["x"] = fx
        h["ref"]["y"] = fy

        self.set_win32_icon_pos(h["idx"], fx, fy)
        self.resolve_multi_layer_icon_push(h["idx"], fx, fy)
        self.add_or_refresh_ripple(h["idx"], fx, fy, h["color"])

    def nudge_icon_near(self, cx, cy, push_dx, push_dy):
        if not self.enabled or not self.icons:
            return False
        best_item = min(self.icons, key=lambda ic: math.hypot(ic["x"] - cx, ic["y"] - cy))
        if math.hypot(best_item["x"] - cx, best_item["y"] - cy) > 240:
            return False

        nx = float(max(28.0, min(self.screen_w - 64.0, best_item["x"] + push_dx)))
        ny = float(max(28.0, min(self.screen_h - 90.0, best_item["y"] + push_dy)))
        best_item["x"] = nx
        best_item["y"] = ny

        self.set_win32_icon_pos(best_item["idx"], nx, ny)
        self.resolve_multi_layer_icon_push(best_item["idx"], nx, ny)
        self.add_or_refresh_ripple(best_item["idx"], nx, ny, best_item.get("color", "#38bdf8"))
        return True

    def update(self, dt):
        self.scan_timer += dt
        if self.scan_timer > 35.0 and not self.active_heists:
            self.scan_timer = 0.0
            self.refresh_real_icons()

        for rp in self.visual_ripples[:]:
            rp["x"] += rp["vx"] * dt
            rp["y"] += rp["vy"] * dt
            rp["vy"] += 120.0 * dt
            rp["life"] -= dt * 1.1
            if rp["life"] <= 0:
                self.visual_ripples.remove(rp)

    def draw_icon_graphic(self, painter, x, y, color_hex, alpha=235):
        painter.save()
        painter.translate(x, y)
        c_main = QColor(color_hex)
        c_main.setAlpha(alpha)
        painter.setPen(QPen(QColor(15, 23, 42, alpha), 2.5))
        painter.setBrush(QBrush(c_main))
        painter.drawRoundedRect(QRectF(-20, -14, 18, 8), 3, 3)
        painter.drawRoundedRect(QRectF(-20, -10, 40, 28), 5, 5)
        painter.setBrush(QBrush(QColor(255, 255, 255, int(alpha * 0.85))))
        painter.drawRoundedRect(QRectF(-14, -4, 28, 16), 3, 3)
        painter.restore()

    def draw(self, painter):
        if not self.enabled:
            return
        for cat_id, h in self.active_heists.items():
            painter.save()
            painter.setPen(QPen(QColor(56, 189, 248, 130), 2.2, Qt.DashLine))
            painter.drawLine(QPointF(h["orig_x"], h["orig_y"]), QPointF(h["x"], h["y"]))
            painter.restore()
            self.draw_icon_graphic(painter, h["x"], h["y"], h["color"], 250)

        for rp in self.visual_ripples:
            alpha = int(max(0.0, min(1.0, rp["life"])) * 215)
            self.draw_icon_graphic(painter, rp["x"], rp["y"], rp.get("color", "#fbbf24"), alpha)

    def organize_all_icons(self, mode="group"):
        if not self.enabled or not self.icons:
            return []
        self.cancel_all_heists()
        sorted_icons = sorted(self.icons, key=lambda ic: (ic.get("color", ""), ic["idx"]) if mode == "group" else ic["idx"])
        max_rows = max(5, min(9, (self.screen_h - 150) // 94))
        moved_targets = []

        if mode == "group":
            color_groups = {}
            for ic in sorted_icons:
                col_key = ic.get("color", "#fbbf24")
                color_groups.setdefault(col_key, []).append(ic)
            col_idx = 0
            for col_key, group_list in color_groups.items():
                row_idx = 0
                for ic in group_list:
                    tx = float(48 + col_idx * 96)
                    ty = float(54 + row_idx * 94)
                    ic["x"] = tx
                    ic["y"] = ty
                    self.set_win32_icon_pos(ic["idx"], tx, ty)
                    self.add_or_refresh_ripple(ic["idx"], tx, ty, col_key)
                    moved_targets.append((tx, ty))
                    row_idx += 1
                    if row_idx >= max_rows:
                        row_idx = 0
                        col_idx += 1
                col_idx += 1
        else:
            for i, ic in enumerate(sorted_icons):
                col_idx = i // max_rows
                row_idx = i % max_rows
                tx = float(48 + col_idx * 90)
                ty = float(54 + row_idx * 94)
                ic["x"] = tx
                ic["y"] = ty
                self.set_win32_icon_pos(ic["idx"], tx, ty)
                self.add_or_refresh_ripple(ic["idx"], tx, ty, ic.get("color", "#38bdf8"))
                moved_targets.append((tx, ty))

        return moved_targets
