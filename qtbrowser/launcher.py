#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Miyoo Flip 浏览器前置 UI（PyQt5，linuxfb）

首页: 启动浏览器 / 设置 / 退出
设置: 手柄映射 / 主页 / 代理 / Swap / 书签 / 本地 HTML / 语言

说明：UI 导航按键固定，不吃 input.map，避免映射错了打不开设置。
浏览器里 SELECT+START = 强制退出。
"""
import os
import sys
import json
import struct
import subprocess
import select

from PyQt5.QtCore import Qt, QTimer, QThread, pyqtSignal
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import (QApplication, QWidget, QMainWindow, QStackedWidget,
                             QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
                             QGridLayout, QListWidget, QListWidgetItem, QLineEdit,
                             QScrollArea)

APP_DIR = os.path.dirname(os.path.abspath(__file__))
SETTINGS = os.path.join(APP_DIR, "settings.json")
MAP_FILE = os.path.join(APP_DIR, "input.map")

T = {
    "zh": {
        "title": "Miyoo 浏览器",
        "launch": "启动浏览器",
        "settings": "设置",
        "exit": "退出",
        "note": "A=确认  B=返回  方向键=移动\n"
                "浏览器里：SELECT=键盘  START=全屏  L1/R1=缩放  L2/R2=后退/前进  X/Y=关闭/新建标签\n"
                "SELECT+START = 强制退出浏览器\n"
                "本界面导航按键固定，不受映射影响",
        "mapping": "手柄映射",
        "home": "设置主页",
        "proxy": "代理设置",
        "swap": "Swap 设置",
        "bookmarks": "书签",
        "localhtml": "打开本地 HTML",
        "language": "语言",
        "back": "返回",
        "map_title": "手柄映射",
        "map_hint": "选一项，按 A 进入捕获，然后按机器上的按键",
        "map_saved": "已保存",
        "map_reset": "已恢复默认映射",
        "map_cancel": "已取消",
        "reset_default": "恢复默认",
        "swap_title": "Swap（zram）",
        "swap_now": "当前 zram swap: %s",
        "swap_off": "未开启",
        "speed_title": "速度设置",
        "mouse_speed": "鼠标速度",
        "scroll_speed": "滚动速度",
        "speed_note": "滚轮按右摇杆力度连续滚动；改完下次启动浏览器生效",
        "off": "关闭",
        "bm_title": "书签",
        "bm_add": "添加",
        "bm_del": "删除",
        "bm_open": "打开",
        "bm_kb": "键盘",
        "bm_ph": "输入网址…",
        "lh_title": "本地 HTML（/mnt/SDCARD/Roms/HTML）",
        "refresh": "刷新",
        "home_title": "浏览器主页",
        "save": "保存",
        "home_saved": "主页已保存：%s",
        "proxy_title": "代理设置",
        "proxy_none": "当前：不使用代理",
        "proxy_now": "当前：%s  %s:%s",
        "http": "HTTP",
        "socks": "SOCKS5",
        "lang_title": "语言 / Language",
        "lang_now": "已保存，退出重进生效",
        "axes": ["左摇杆 左/右", "左摇杆 上/下", "右摇杆 左/右", "右摇杆 上/下"],
        "btn_names": {"btn_a": "A（左键/确认）", "btn_b": "B（后退/退格）",
                      "btn_x": "X（关闭标签）", "btn_y": "Y（新建标签）",
                      "btn_l1": "L1（缩小）", "btn_r1": "R1（放大）",
                      "btn_l2": "L2（后退）", "btn_r2": "R2（前进）",
                      "btn_select": "SELECT（键盘）", "btn_start": "START（全屏）"},
    },
    "en": {
        "title": "Miyoo Browser",
        "launch": "Launch browser",
        "settings": "Settings",
        "exit": "Exit",
        "note": "A=OK  B=Back  D-pad=Move\n"
                "In browser: SELECT=keyboard  START=fullscreen  L1/R1=zoom  L2/R2=back/forward  X/Y=close/new tab\n"
                "SELECT+START = force quit browser\n"
                "UI navigation keys are fixed and not affected by mapping",
        "mapping": "Gamepad mapping",
        "home": "Home page",
        "proxy": "Proxy",
        "swap": "Swap",
        "bookmarks": "Bookmarks",
        "localhtml": "Local HTML",
        "language": "Language",
        "back": "Back",
        "map_title": "Gamepad mapping",
        "map_hint": "Select one, press A, then press the button",
        "map_saved": "Saved",
        "map_reset": "Default mapping restored",
        "map_cancel": "Cancelled",
        "reset_default": "Reset",
        "swap_title": "Swap (zram)",
        "swap_now": "Current zram swap: %s",
        "swap_off": "off",
        "speed_title": "Speed",
        "mouse_speed": "Mouse speed",
        "scroll_speed": "Scroll speed",
        "speed_note": "Right stick scrolls continuously by deflection; applies next launch",
        "off": "Off",
        "bm_title": "Bookmarks",
        "bm_add": "Add",
        "bm_del": "Del",
        "bm_open": "Open",
        "bm_kb": "Keyboard",
        "bm_ph": "URL…",
        "lh_title": "Local HTML (/mnt/SDCARD/Roms/HTML)",
        "refresh": "Refresh",
        "home_title": "Browser home page",
        "save": "Save",
        "home_saved": "Home saved: %s",
        "proxy_title": "Proxy",
        "proxy_none": "Current: no proxy",
        "proxy_now": "Current: %s  %s:%s",
        "http": "HTTP",
        "socks": "SOCKS5",
        "lang_title": "Language / 语言",
        "lang_now": "Saved. Reopen to apply.",
        "axes": ["Left stick X", "Left stick Y", "Right stick X", "Right stick Y"],
        "btn_names": {"btn_a": "A (left click/OK)", "btn_b": "B (back/backspace)",
                      "btn_x": "X (close tab)", "btn_y": "Y (new tab)",
                      "btn_l1": "L1 (zoom out)", "btn_r1": "R1 (zoom in)",
                      "btn_l2": "L2 (back)", "btn_r2": "R2 (forward)",
                      "btn_select": "SELECT (keyboard)", "btn_start": "START (fullscreen)"},
    },
}

DEFAULT_SETTINGS = {
    "home": "https://www.baidu.com",
    "swap_mb": 0,
    "lang": "zh",
    "mouse_speed": 1.0,
    "scroll_speed": 1.0,
    "proxy": {"type": "none", "host": "", "port": 0},
    "bookmarks": [
        {"title": "百度", "url": "https://www.baidu.com"},
        {"title": "Bing", "url": "https://www.bing.com"},
        {"title": "维基", "url": "https://zh.wikipedia.org"},
        {"title": "本地主页", "url": "file:///mnt/SDCARD/Roms/HTML/index.html"},
    ],
}

DEFAULT_MAP = {
    "left_x": "ABS_X", "left_y": "ABS_Y",
    "right_x": "ABS_RX", "right_y": "ABS_RY",
    "btn_a": "BTN_EAST", "btn_b": "BTN_SOUTH",
    "btn_x": "BTN_NORTH", "btn_y": "BTN_WEST",
    "btn_l1": "BTN_TL", "btn_r1": "BTN_TR",
    "btn_l2": "BTN_TL2", "btn_r2": "BTN_TR2",
    "btn_select": "BTN_SELECT", "btn_start": "BTN_START",
}

MAP_KEYS = ["left_x", "left_y", "right_x", "right_y",
            "btn_a", "btn_b", "btn_x", "btn_y",
            "btn_l1", "btn_r1", "btn_l2", "btn_r2",
            "btn_select", "btn_start"]

AXIS_HINT = {"zh": {"left_x": "向左推到底", "left_y": "向上推到底",
                    "right_x": "向右推到底", "right_y": "向下推到底"},
             "en": {"left_x": "push left", "left_y": "push up",
                    "right_x": "push right", "right_y": "push down"}}

CODE_NAMES = {
    304: "BTN_SOUTH", 305: "BTN_EAST", 307: "BTN_NORTH", 308: "BTN_WEST",
    310: "BTN_TL", 311: "BTN_TR", 312: "BTN_TL2", 313: "BTN_TR2",
    314: "BTN_SELECT", 315: "BTN_START",
    0: "ABS_X", 1: "ABS_Y", 2: "ABS_Z", 3: "ABS_RX", 4: "ABS_RY", 5: "ABS_RZ",
}

NAV_A = 305   # 物理 A = BTN_EAST
NAV_B = 304   # 物理 B = BTN_SOUTH
NAV_SEL = 314
NAV_STA = 315


def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            d = json.load(f)
            for k, v in default.items():
                d.setdefault(k, v)
            return d
    except Exception:
        return dict(default)


def save_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def load_map():
    m = dict(DEFAULT_MAP)
    try:
        with open(MAP_FILE, "r", encoding="utf-8") as f:
            for line in f:
                if "=" in line:
                    k, v = line.split("=", 1)
                    m[k.strip()] = v.strip()
    except Exception:
        pass
    return m


def save_map(m):
    with open(MAP_FILE, "w", encoding="utf-8") as f:
        for k in MAP_KEYS:
            if k in m:
                f.write("%s=%s\n" % (k, m[k]))


class PadReader(QThread):
    nav = pyqtSignal(str)
    raw_key = pyqtSignal(int, int)
    raw_abs = pyqtSignal(int, int, int)

    def __init__(self):
        super().__init__()
        self.fd = -1
        self.running = True
        self.capture = False

    def find_pad(self):
        for i in range(8):
            p = "/dev/input/event%d" % i
            try:
                fd = os.open(p, os.O_RDONLY | os.O_NONBLOCK)
            except OSError:
                continue
            try:
                import fcntl
                buf = b"\0" * 256
                name = fcntl.ioctl(fd, 0x80ff4506, buf)
                nm = name.split(b"\0")[0].decode("utf-8", "ignore")
                if "MIYOO" in nm or "Player1" in nm:
                    self.fd = fd
                    return
            except Exception:
                pass
            os.close(fd)

    def run(self):
        self.find_pad()
        if self.fd < 0:
            return
        sel = sta = 0
        while self.running:
            r, _, _ = select.select([self.fd], [], [], 0.05)
            if not r:
                continue
            try:
                data = os.read(self.fd, 24 * 64)
            except OSError:
                continue
            for off in range(0, len(data) - 23, 24):
                _, _, typ, code, val = struct.unpack("qqHHi", data[off:off + 24])
                if typ == 1:
                    if code == NAV_SEL:
                        sel = 1 if val else 0
                    elif code == NAV_STA:
                        sta = 1 if val else 0
                    if sel and sta:
                        self.nav.emit("quit")
                    if self.capture and val == 1:
                        self.raw_key.emit(code, val)
                    elif val == 1:
                        if code == NAV_A:
                            self.nav.emit("enter")
                        elif code == NAV_B:
                            self.nav.emit("back")
                        elif code == NAV_SEL:
                            self.nav.emit("back")
                        elif code == NAV_STA:
                            self.nav.emit("enter")
                elif typ == 3:
                    if self.capture:
                        self.raw_abs.emit(code, val, 0)
                    if code == 16:
                        if val > 0: self.nav.emit("right")
                        elif val < 0: self.nav.emit("left")
                    elif code == 17:
                        if val > 0: self.nav.emit("down")
                        elif val < 0: self.nav.emit("up")

    def stop(self):
        self.running = False


class KeyButton(QPushButton):
    def __init__(self, text, kb):
        super().__init__(text)
        self.kb = kb
        self.setFocusPolicy(Qt.StrongFocus)

    def keyPressEvent(self, e):
        k = e.key()
        if k in (Qt.Key_Up, Qt.Key_Down, Qt.Key_Left, Qt.Key_Right):
            dx = -1 if k == Qt.Key_Left else (1 if k == Qt.Key_Right else 0)
            dy = -1 if k == Qt.Key_Up else (1 if k == Qt.Key_Down else 0)
            self.kb.move_focus(self, dx, dy)
            return
        if k in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.click()
            return
        super().keyPressEvent(e)


class Keyboard(QWidget):
    KEYS = [list("1234567890"), list("qwertyuiop"),
            list("asdfghjkl;"), list("zxcvbnm,./")]
    ACTIONS = ["SPACE", ".com", ":", "/", "?", "=", "-", "_", "DEL", "OK"]

    def __init__(self, on_char, on_action):
        super().__init__()
        self.on_char = on_char
        self.on_action = on_action
        self.setStyleSheet("""
            QPushButton { background:#242833; color:#e6e6e6; border:1px solid #333a48;
                          border-radius:6px; font-size:15px; }
            QPushButton:focus { background:#2f6fd0; }
        """)
        g = QGridLayout(self)
        g.setContentsMargins(3, 3, 3, 3)
        g.setSpacing(3)
        self.buttons = []
        self.pos = {}
        self.where = {}
        for r, row in enumerate(self.KEYS):
            for c, ch in enumerate(row):
                b = KeyButton(ch, self)
                b.setFixedHeight(33)
                b.clicked.connect(lambda _, ch=ch: self.on_char(ch))
                g.addWidget(b, r, c)
                self.buttons.append(b)
                self.pos[(r, c)] = b
                self.where[b] = (r, c)
        n = len(self.KEYS)
        for i, a in enumerate(self.ACTIONS):
            r, c = n + i // 5, i % 5
            b = KeyButton(a, self)
            b.setFixedHeight(29)
            b.clicked.connect(lambda _, a=a: self.on_action(a))
            g.addWidget(b, r, c)
            self.buttons.append(b)
            self.pos[(r, c)] = b
            self.where[b] = (r, c)
        self.nrows = n + 2

    def row_width(self, r):
        cs = [c for (rr, c) in self.pos if rr == r]
        return max(cs) + 1 if cs else 0

    def move_focus(self, btn, dx, dy):
        rc = self.where.get(btn)
        if not rc:
            return
        r, c = rc
        if dy:
            nr = r + dy
            while 0 <= nr < self.nrows and self.row_width(nr) == 0:
                nr += dy
            if not (0 <= nr < self.nrows):
                return
            nc = min(c, self.row_width(nr) - 1)
        else:
            nc = c + dx
            if not (0 <= nc < self.row_width(r)):
                return
            nr = r
        t = self.pos.get((nr, nc))
        if t:
            t.setFocus()


class Launcher(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = load_json(SETTINGS, DEFAULT_SETTINGS)
        self.map = load_map()
        self.lang = self.settings.get("lang", "zh")
        if self.lang not in T:
            self.lang = "zh"
        self.setWindowTitle("Miyoo Browser")
        self.resize(640, 480)
        self.in_browser = False

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)
        self.pages = {}
        self.nav = {}
        self.build_all()

        self.pad = PadReader()
        self.pad.nav.connect(self.on_nav)
        self.pad.raw_key.connect(self.on_raw_key)
        self.pad.raw_abs.connect(self.on_raw_abs)
        self.pad.start()

        self.stack.setCurrentWidget(self.pages["home"])

    def t(self, key):
        return T[self.lang].get(key, T["zh"].get(key, key))

    def build_all(self):
        self.build_home()
        self.build_settings()
        self.build_mapping()
        self.build_homepage()
        self.build_proxy()
        self.build_swap()
        self.build_speed()
        self.build_bookmarks()
        self.build_localhtml()
        self.build_language()

    def rebuild(self):
        while self.stack.count():
            w = self.stack.widget(0)
            self.stack.removeWidget(w)
            w.deleteLater()
        self.pages = {}
        self.build_all()
        self.stack.setCurrentWidget(self.pages["settings"])

    # ---------- 通用 ----------
    def page(self, name):
        w = QWidget()
        self.pages[name] = w
        self.stack.addWidget(w)
        return w

    def btn(self, text, slot, w=None, h=44):
        b = QPushButton(text)
        b.setMinimumHeight(h)
        b.setFocusPolicy(Qt.StrongFocus)
        b.clicked.connect(slot)
        if w:
            b.setFixedWidth(w)
        return b

    def title(self, text):
        l = QLabel(text)
        l.setStyleSheet("color:#eaeaea;font-size:18px;padding:6px 4px;")
        return l

    def goto(self, name):
        if name not in self.pages:
            return
        self.stack.setCurrentWidget(self.pages[name])
        items = [x for x in self.nav.get(name, [])
                 if x is not None and x.isVisible() and x.isEnabled()]
        if items:
            items[0].setFocus()
            if isinstance(items[0], QListWidget) and items[0].count():
                items[0].setCurrentRow(0)

    def active_kb(self):
        for name in ("bm_kb", "home_kb", "proxy_kb"):
            kb = getattr(self, name, None)
            if kb is not None and kb.isVisible():
                return kb
        return None

    def on_nav(self, act):
        if act == "quit":
            self.close()
            return
        if self.in_browser:
            return
        kb = self.active_kb()
        if kb and act in ("up", "down", "left", "right"):
            w = QApplication.focusWidget()
            if w not in kb.buttons:
                kb.buttons[0].setFocus()
                return
            dx = -1 if act == "left" else (1 if act == "right" else 0)
            dy = -1 if act == "up" else (1 if act == "down" else 0)
            kb.move_focus(w, dx, dy)
            return
        w = QApplication.focusWidget()
        # 列表里：上下移动行，左右跳出
        if isinstance(w, QListWidget):
            if act in ("up", "down"):
                n = w.count()
                if n <= 0:
                    return
                r = w.currentRow()
                r = 0 if r < 0 else max(0, min(n - 1, r + (1 if act == "down" else -1)))
                w.setCurrentRow(r)
                return
            if act == "enter":
                if hasattr(w, "activate"):
                    w.activate()
                return
        if act == "enter":
            if isinstance(w, QLineEdit):
                kb = self.kb_for(w)
                if kb:
                    self.show_kb(kb)
                return
            if kb:
                if w is not None and hasattr(w, "click"):
                    w.click()
            elif w is not None and hasattr(w, "click"):
                w.click()
        elif act in ("up", "down", "left", "right"):
            self.move_focus(act)
        elif act == "back":
            if kb:
                kb.setVisible(False)
            elif self.stack.currentWidget() is self.pages.get("home"):
                pass
            else:
                self.goto("home")

    def kb_action_common(self, edit, kb, a):
        """统一处理键盘动作键（含 : / ? = - _ 等符号）"""
        if a == "SPACE":
            edit.setText(edit.text() + " ")
        elif a == ".com":
            edit.setText(edit.text() + ".com")
        elif a == "DEL":
            edit.setText(edit.text()[:-1])
        elif a == "OK":
            kb.setVisible(False)
            edit.setFocus()
        else:
            edit.setText(edit.text() + a)

    def kb_for(self, edit):
        try:
            if edit is getattr(self, "proxy_input", None):
                return getattr(self, "proxy_kb", None)
            if edit is getattr(self, "home_edit", None):
                return getattr(self, "home_kb", None)
            if edit is getattr(self, "bm_input", None):
                return getattr(self, "bm_kb", None)
        except Exception:
            pass
        return None

    def show_kb(self, kb):
        kb.setVisible(True)
        if kb.buttons:
            kb.buttons[0].setFocus()

    def current_page_name(self):
        w = self.stack.currentWidget()
        for k, v in self.pages.items():
            if v is w:
                return k
        return None

    def focusables(self):
        name = self.current_page_name()
        out = []
        for x in self.nav.get(name, []):
            try:
                if x is not None and x.isVisible() and x.isEnabled():
                    out.append(x)
            except RuntimeError:
                pass
        return out

    def ensure_visible(self, w):
        """把滚动区里的控件滚到可见位置"""
        p = w.parentWidget()
        while p is not None:
            if isinstance(p, QScrollArea):
                p.ensureWidgetVisible(w, 0, 10)
                return
            p = p.parentWidget()

    def move_focus(self, act):
        items = self.focusables()
        if not items:
            return
        cur = QApplication.focusWidget()
        if cur not in items:
            items[0].setFocus()
            self.ensure_visible(items[0])
            return
        i = items.index(cur)
        if act in ("down", "right"):
            i = (i + 1) % len(items)
        else:
            i = (i - 1) % len(items)
        items[i].setFocus()
        if isinstance(items[i], QListWidget) and items[i].count() and items[i].currentRow() < 0:
            items[i].setCurrentRow(0)
        try:
            with open("/tmp/focus.txt", "w") as f:
                f.write("page=%s items=%s\n" % (
                    self.current_page_name(),
                    ",".join(type(x).__name__ for x in items)))
                f.write("picked=%s row=%s\n" % (
                    type(items[i]).__name__,
                    items[i].currentRow() if isinstance(items[i], QListWidget) else "-"))
        except Exception:
            pass
        self.ensure_visible(items[i])

    # ---------- 首页 ----------
    def build_home(self):
        w = self.page("home")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(24, 12, 24, 12)
        lay.setSpacing(10)
        lay.addWidget(self.title(self.t("title")))
        b1 = self.btn(self.t("launch"), self.launch_browser, h=52)
        b2 = self.btn(self.t("bookmarks"), lambda: self.goto("bookmarks"), h=48)
        b3 = self.btn(self.t("localhtml"), lambda: self.goto("localhtml"), h=48)
        b4 = self.btn(self.t("settings"), lambda: self.goto("settings"), h=48)
        b5 = self.btn(self.t("exit"), self.close, h=44)
        for b in (b1, b2, b3, b4, b5):
            lay.addWidget(b)
        lay.addStretch(1)
        note = QLabel(self.t("note"))
        note.setStyleSheet("color:#8a93a6;font-size:12px;")
        note.setWordWrap(True)
        lay.addWidget(note)
        self.nav["home"] = [b1, b2, b3, b4, b5]
        b1.setFocus()

    def launch_browser(self, url=None):
        url = url or self.settings.get("home") or "https://www.baidu.com"
        env = dict(os.environ)
        env["QT_QPA_PLATFORM"] = "linuxfb:fb=/dev/fb0"
        env["QT_QUICK_BACKEND"] = "software"
        env["BROWSER_HOME"] = url
        p = self.settings.get("proxy") or {}
        if p.get("type") in ("http", "socks5") and p.get("host") and p.get("port"):
            scheme = "http" if p["type"] == "http" else "socks5"
            proxy = "%s://%s:%d" % (scheme, p["host"], int(p["port"]))
            env["QTWEBENGINE_CHROMIUM_FLAGS"] = (
                "--disable-gpu --no-sandbox --proxy-server=" + proxy)
        self.in_browser = True
        self.pad.capture = False
        self.hide()
        try:
            subprocess.call(["/bin/sh", "-c", "killall miyoo-inputd 2>/dev/null"])
            subprocess.Popen([os.path.join(APP_DIR, "bin", "miyoo-inputd"), "-v"],
                             stdout=open(os.path.join(APP_DIR, "browser.log"), "a"),
                             stderr=subprocess.STDOUT)
        except Exception:
            pass
        try:
            subprocess.call([os.path.join(APP_DIR, "pyqt-launch.sh")], env=env)
        except Exception as e:
            print("launch failed:", e, flush=True)
        try:
            subprocess.call(["/bin/sh", "-c", "killall miyoo-inputd 2>/dev/null"])
        except Exception:
            pass
        self.in_browser = False
        self.showFullScreen()
        self.activateWindow()
        self.stack.currentWidget().setFocus()

    # ---------- 设置 ----------
    def build_settings(self):
        w = self.page("settings")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(24, 10, 24, 10)
        lay.setSpacing(6)
        lay.addWidget(self.title(self.t("settings")))
        s1 = self.btn(self.t("mapping"), lambda: self.goto("mapping"), h=40)
        s2 = self.btn(self.t("home"), lambda: self.goto("home_edit"), h=40)
        s3 = self.btn(self.t("proxy"), lambda: self.goto("proxy"), h=40)
        s4 = self.btn(self.t("speed_title"), lambda: self.goto("speed"), h=40)
        s5 = self.btn(self.t("swap"), lambda: self.goto("swap"), h=40)
        s6 = self.btn(self.t("language"), lambda: self.goto("language"), h=40)
        s8 = self.btn(self.t("back"), lambda: self.goto("home"), h=36)
        for b in (s1, s2, s3, s4, s5, s6):
            lay.addWidget(b)
        lay.addStretch(1)
        lay.addWidget(s8)
        self.nav["settings"] = [s1, s2, s3, s4, s5, s6, s8]

    # ---------- 映射 ----------
    def map_label(self, key):
        if key in ("left_x", "left_y", "right_x", "right_y"):
            idx = {"left_x": 0, "left_y": 1, "right_x": 2, "right_y": 3}[key]
            return T[self.lang]["axes"][idx]
        return T[self.lang]["btn_names"].get(key, key)

    def build_mapping(self):
        w = self.page("mapping")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(12, 8, 12, 8)
        lay.setSpacing(6)
        lay.addWidget(self.title(self.t("map_title")))
        self.map_hint = QLabel(self.t("map_hint"))
        self.map_hint.setStyleSheet("color:#9aa4b8;font-size:13px;")
        self.map_hint.setWordWrap(True)
        self.map_hint.setFixedHeight(36)
        lay.addWidget(self.map_hint)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        inner = QWidget()
        self.map_grid = QVBoxLayout(inner)
        self.map_grid.setContentsMargins(0, 0, 0, 0)
        self.map_grid.setSpacing(4)
        scroll.setWidget(inner)
        lay.addWidget(scroll, 1)

        self.map_buttons = {}
        for key in MAP_KEYS:
            b = QPushButton()
            b.setMinimumHeight(32)
            b.setFocusPolicy(Qt.StrongFocus)
            b.clicked.connect(lambda _, k=key: self.start_capture(k))
            self.map_grid.addWidget(b)
            self.map_buttons[key] = b

        row = QHBoxLayout()
        rb = self.btn(self.t("reset_default"), self.reset_map, 110, 34)
        bb = self.btn(self.t("back"), lambda: self.goto("settings"), 80, 34)
        row.addWidget(rb)
        row.addWidget(bb)
        lay.addLayout(row)
        self.nav["mapping"] = [self.map_buttons[k] for k in MAP_KEYS] + [rb, bb]

        self.capture_key = None
        self.capture_kind = None
        self.capture_best = (0, None)
        self.refresh_map()

    def refresh_map(self):
        for key in MAP_KEYS:
            b = self.map_buttons.get(key)
            if b:
                b.setText("%s  →  %s" % (self.map_label(key), self.map.get(key, "?")))

    def start_capture(self, key):
        self.capture_key = key
        self.capture_kind = "axis" if key.startswith(("left_", "right_")) else "button"
        hint = AXIS_HINT[self.lang].get(key) if self.capture_kind == "axis" else self.map_label(key)
        self.capture_best = (0, None)
        self.map_hint.setText("▶ " + hint)
        self.pad.capture = True
        if self.capture_kind == "axis":
            QTimer.singleShot(2500, self.finish_axis)

    def on_raw_key(self, code, val):
        if not self.capture_key or self.capture_kind != "button":
            return
        name = CODE_NAMES.get(code)
        if not name:
            return
        if name == "BTN_EAST":
            self.cancel_capture()
            return
        self.map[self.capture_key] = name
        save_map(self.map)
        self.pad.capture = False
        self.capture_key = None
        self.map_hint.setText(self.t("map_saved"))
        self.refresh_map()

    def on_raw_abs(self, code, val, _span):
        if not self.capture_key or self.capture_kind != "axis":
            return
        if abs(val) > self.capture_best[0]:
            self.capture_best = (abs(val), code)

    def finish_axis(self):
        if not self.capture_key or self.capture_kind != "axis":
            return
        dev, code = self.capture_best
        self.pad.capture = False
        if code is None or dev < 1000:
            self.cancel_capture()
            return
        name = CODE_NAMES.get(code)
        if not name:
            self.cancel_capture()
            return
        self.map[self.capture_key] = name
        save_map(self.map)
        self.capture_key = None
        self.map_hint.setText(self.t("map_saved") + ": " + name)
        self.refresh_map()

    def cancel_capture(self):
        self.capture_key = None
        self.pad.capture = False
        self.map_hint.setText(self.t("map_cancel"))

    def reset_map(self):
        self.map = dict(DEFAULT_MAP)
        save_map(self.map)
        self.map_hint.setText(self.t("map_reset"))
        self.refresh_map()

    # ---------- 主页 ----------
    def build_homepage(self):
        w = self.page("home_edit")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(12, 8, 12, 8)
        lay.setSpacing(6)
        lay.addWidget(self.title(self.t("home_title")))
        self.home_edit = QLineEdit(self.settings.get("home", ""))
        lay.addWidget(self.home_edit)
        self.home_kb = Keyboard(self.home_type, self.home_action)
        self.home_kb.setVisible(False)
        self.home_kb.setFixedHeight(215)
        lay.addWidget(self.home_kb)
        row = QHBoxLayout()
        sb = self.btn(self.t("save"), self.save_home, 74, 34)
        kbb = self.btn(self.t("bm_kb"), self.toggle_home_kb, 74, 34)
        bb = self.btn(self.t("back"), lambda: self.goto("settings"), 74, 34)
        row.addWidget(sb)
        row.addWidget(kbb)
        row.addWidget(bb)
        lay.addLayout(row)
        self.nav["home_edit"] = [self.home_edit, sb, kbb, bb]

    def toggle_home_kb(self):
        self.home_kb.setVisible(not self.home_kb.isVisible())
        if self.home_kb.isVisible():
            self.home_kb.buttons[0].setFocus()
        else:
            self.home_edit.setFocus()

    def home_type(self, ch):
        self.home_edit.setText(self.home_edit.text() + ch)

    def home_action(self, a):
        self.kb_action_common(self.home_edit, self.home_kb, a)

    def save_home(self):
        u = self.home_edit.text().strip()
        if u and not (u.startswith("http://") or u.startswith("https://") or u.startswith("file:")):
            u = "https://" + u
        self.settings["home"] = u
        save_json(SETTINGS, self.settings)

    # ---------- 代理 ----------
    def build_proxy(self):
        w = self.page("proxy")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(12, 8, 12, 8)
        lay.setSpacing(6)
        lay.addWidget(self.title(self.t("proxy_title")))
        self.proxy_label = QLabel("")
        self.proxy_label.setStyleSheet("color:#9aa4b8;font-size:13px;")
        self.proxy_label.setFixedHeight(20)
        lay.addWidget(self.proxy_label)

        row = QHBoxLayout()
        self.proxy_input = QLineEdit()
        self.proxy_input.setPlaceholderText("192.168.1.1:1234")
        self.proxy_input.setFocusPolicy(Qt.StrongFocus)
        row.addWidget(self.proxy_input, 1)
        lay.addLayout(row)

        self.proxy_kb = Keyboard(self.proxy_type, self.proxy_action)
        self.proxy_kb.setVisible(False)
        self.proxy_kb.setFixedHeight(215)
        lay.addWidget(self.proxy_kb)
        self.proxy_focus = self.proxy_input

        row2 = QHBoxLayout()
        hb = self.btn(self.t("http"), lambda: self.set_proxy_type("http"), 74, 34)
        sb = self.btn(self.t("socks"), lambda: self.set_proxy_type("socks5"), 90, 34)
        ob = self.btn(self.t("off"), lambda: self.set_proxy_type("none"), 74, 34)
        row2.addWidget(hb)
        row2.addWidget(sb)
        row2.addWidget(ob)
        lay.addLayout(row2)

        row3 = QHBoxLayout()
        sv = self.btn(self.t("save"), self.save_proxy, 74, 34)
        kb2 = self.btn(self.t("bm_kb"), self.toggle_proxy_kb, 74, 34)
        bb = self.btn(self.t("back"), lambda: self.goto("settings"), 74, 34)
        row3.addWidget(sv)
        row3.addWidget(kb2)
        row3.addWidget(bb)
        lay.addLayout(row3)
        self.nav["proxy"] = [self.proxy_input, hb, sb, ob, sv, kb2, bb]

        p = self.settings.get("proxy") or {}
        if p.get("host"):
            self.proxy_input.setText("%s:%s" % (p.get("host"), p.get("port") or ""))
        self.refresh_proxy_label()

    def refresh_proxy_label(self):
        p = self.settings.get("proxy") or {}
        if p.get("type", "none") == "none":
            self.proxy_label.setText(self.t("proxy_none"))
        else:
            self.proxy_label.setText(self.t("proxy_now") % (p.get("type"), p.get("host"), p.get("port")))

    def set_proxy_type(self, t):
        p = self.settings.setdefault("proxy", {})
        p["type"] = t
        save_json(SETTINGS, self.settings)
        self.refresh_proxy_label()

    def toggle_proxy_kb(self):
        self.proxy_kb.setVisible(not self.proxy_kb.isVisible())
        if self.proxy_kb.isVisible():
            self.proxy_kb.buttons[0].setFocus()
        else:
            self.proxy_focus.setFocus()

    def proxy_type(self, ch):
        self.proxy_focus.setText(self.proxy_focus.text() + ch)

    def proxy_action(self, a):
        self.kb_action_common(self.proxy_input, self.proxy_kb, a)

    def save_proxy(self):
        p = self.settings.setdefault("proxy", {})
        s = self.proxy_input.text().strip()
        if not s:
            p["host"], p["port"] = "", 0
            save_json(SETTINGS, self.settings)
            self.refresh_proxy_label()
            return
        host, port = s, 0
        if ":" in s:
            host, _, ps = s.rpartition(":")
            try:
                port = int(ps)
            except ValueError:
                port = 0
        p["host"] = host.strip()
        p["port"] = port
        if p.get("type") in (None, "", "none"):
            p["type"] = "http"
        save_json(SETTINGS, self.settings)
        self.refresh_proxy_label()

    # ---------- Swap ----------
    def build_swap(self):
        w = self.page("swap")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(24, 10, 24, 10)
        lay.setSpacing(6)
        lay.addWidget(self.title(self.t("swap_title")))
        self.swap_label = QLabel("")
        self.swap_label.setStyleSheet("color:#bbb;font-size:13px;")
        lay.addWidget(self.swap_label)
        swap_btns = []
        for mb in (0, 256, 512, 1024, 2048):
            b = self.btn(self.t("off") if mb == 0 else "%d MB" % mb,
                         lambda _, mb=mb: self.apply_swap(mb), h=38)
            lay.addWidget(b)
            swap_btns.append(b)
        lay.addStretch(1)
        bb = self.btn(self.t("back"), lambda: self.goto("settings"), h=36)
        lay.addWidget(bb)
        self.nav["swap"] = swap_btns + [bb]
        self.refresh_swap()

    def refresh_swap(self):
        cur = 0
        try:
            with open("/proc/swaps") as f:
                for line in f:
                    if "zram" in line:
                        cur = int(line.split()[2]) // 1024
        except Exception:
            pass
        self.swap_label.setText(self.t("swap_now") % ("%d MB" % cur if cur else self.t("swap_off")))

    def apply_swap(self, mb):
        def run(cmd):
            subprocess.call(["/bin/sh", "-c", cmd])
        run("swapoff /dev/zram0 2>/dev/null")
        run("echo 1 > /sys/block/zram0/reset 2>/dev/null")
        if mb > 0:
            run("echo %dM > /sys/block/zram0/disksize" % mb)
            run("mkswap /dev/zram0 >/dev/null 2>&1")
            run("swapon /dev/zram0 2>/dev/null")
        self.settings["swap_mb"] = mb
        save_json(SETTINGS, self.settings)
        self.refresh_swap()

    # ---------- 速度 ----------
    def build_speed(self):
        w = self.page("speed")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(24, 10, 24, 10)
        lay.setSpacing(8)
        lay.addWidget(self.title(self.t("speed_title")))

        self.ms_label = QLabel("")
        self.ms_label.setStyleSheet("color:#9aa4b8;font-size:14px;")
        lay.addWidget(self.ms_label)
        speeds = (0.5, 0.75, 1.0, 1.5, 2.0)
        mb = []
        row = QHBoxLayout()
        for v in speeds:
            b = self.btn("%gx" % v, lambda _, v=v: self.set_speed("mouse_speed", v), 64, 36)
            row.addWidget(b)
            mb.append(b)
        lay.addLayout(row)

        self.ss_label = QLabel("")
        self.ss_label.setStyleSheet("color:#9aa4b8;font-size:14px;")
        lay.addWidget(self.ss_label)
        sb = []
        row2 = QHBoxLayout()
        for v in speeds:
            b = self.btn("%gx" % v, lambda _, v=v: self.set_speed("scroll_speed", v), 64, 36)
            row2.addWidget(b)
            sb.append(b)
        lay.addLayout(row2)

        note = QLabel(self.t("speed_note"))
        note.setStyleSheet("color:#8a93a6;font-size:12px;")
        note.setWordWrap(True)
        lay.addWidget(note)
        lay.addStretch(1)
        bb = self.btn(self.t("back"), lambda: self.goto("settings"), h=36)
        lay.addWidget(bb)
        self.nav["speed"] = mb + sb + [bb]
        self.refresh_speed()

    def set_speed(self, key, v):
        self.settings[key] = v
        save_json(SETTINGS, self.settings)
        self.refresh_speed()

    def refresh_speed(self):
        try:
            v = float(self.settings.get("mouse_speed", 1.0) or 1.0)
        except (TypeError, ValueError):
            v = 1.0
        self.ms_label.setText("%s: %gx" % (self.t("mouse_speed"), v))
        try:
            v = float(self.settings.get("scroll_speed", 1.0) or 1.0)
        except (TypeError, ValueError):
            v = 1.0
        self.ss_label.setText("%s: %gx" % (self.t("scroll_speed"), v))

    # ---------- 书签 ----------
    def build_bookmarks(self):
        w = self.page("bookmarks")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(12, 8, 12, 8)
        lay.setSpacing(6)
        lay.addWidget(self.title(self.t("bm_title")))
        self.bm_list = QListWidget()
        self.bm_list.setFocusPolicy(Qt.StrongFocus)
        self.bm_list.itemActivated.connect(self.open_bookmark)
        self.bm_list.activate = lambda: self.open_bookmark(self.bm_list.currentItem())
        lay.addWidget(self.bm_list, 1)
        row = QHBoxLayout()
        self.bm_input = QLineEdit()
        self.bm_input.setPlaceholderText(self.t("bm_ph"))
        ab = self.btn(self.t("bm_add"), self.add_bookmark, 64, 34)
        db = self.btn(self.t("bm_del"), self.del_bookmark, 64, 34)
        row.addWidget(self.bm_input, 1)
        row.addWidget(ab)
        row.addWidget(db)
        lay.addLayout(row)
        self.bm_kb = Keyboard(self.bm_type, self.bm_action)
        self.bm_kb.setVisible(False)
        self.bm_kb.setFixedHeight(215)
        lay.addWidget(self.bm_kb)
        nav = QHBoxLayout()
        ob = self.btn(self.t("bm_open"),
                      lambda: self.open_bookmark(self.bm_list.currentItem()), 74, 34)
        kb2 = self.btn(self.t("bm_kb"), self.toggle_bm_kb, 74, 34)
        bb = self.btn(self.t("back"), lambda: self.goto("home"), 74, 34)
        nav.addWidget(ob)
        nav.addWidget(kb2)
        nav.addWidget(bb)
        lay.addLayout(nav)
        self.nav["bookmarks"] = [self.bm_list, self.bm_input, ab, db, ob, kb2, bb]
        self.refresh_bookmarks()

    def toggle_bm_kb(self):
        self.bm_kb.setVisible(not self.bm_kb.isVisible())
        if self.bm_kb.isVisible():
            self.bm_kb.buttons[0].setFocus()
        else:
            self.bm_input.setFocus()

    def bm_type(self, ch):
        self.bm_input.setText(self.bm_input.text() + ch)

    def bm_action(self, a):
        self.kb_action_common(self.bm_input, self.bm_kb, a)

    def refresh_bookmarks(self):
        self.bm_list.clear()
        for bm in self.settings.get("bookmarks", []):
            it = QListWidgetItem("%s  —  %s" % (bm.get("title", ""), bm.get("url", "")))
            it.setData(Qt.UserRole, bm)
            self.bm_list.addItem(it)

    def add_bookmark(self):
        u = self.bm_input.text().strip()
        if not u:
            return
        if not (u.startswith("http://") or u.startswith("https://") or u.startswith("file:")):
            u = "https://" + u
        self.settings.setdefault("bookmarks", []).append(
            {"title": u.split("//")[-1][:24], "url": u})
        save_json(SETTINGS, self.settings)
        self.bm_input.clear()
        self.refresh_bookmarks()

    def del_bookmark(self):
        i = self.bm_list.currentRow()
        if i < 0:
            return
        del self.settings["bookmarks"][i]
        save_json(SETTINGS, self.settings)
        self.refresh_bookmarks()

    def open_bookmark(self, item):
        if not item:
            return
        bm = item.data(Qt.UserRole)
        if bm:
            self.launch_browser(bm.get("url"))

    # ---------- 本地 HTML ----------
    def build_localhtml(self):
        w = self.page("localhtml")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(12, 8, 12, 8)
        lay.setSpacing(6)
        lay.addWidget(self.title(self.t("lh_title")))
        self.lh_list = QListWidget()
        self.lh_list.setFocusPolicy(Qt.StrongFocus)
        self.lh_list.activate = lambda: self.open_html()
        lay.addWidget(self.lh_list, 1)
        nav = QHBoxLayout()
        rb = self.btn(self.t("refresh"), self.scan_html, 74, 34)
        ob = self.btn(self.t("bm_open"), self.open_html, 74, 34)
        bb = self.btn(self.t("back"), lambda: self.goto("home"), 74, 34)
        nav.addWidget(rb)
        nav.addWidget(ob)
        nav.addWidget(bb)
        lay.addLayout(nav)
        self.nav["localhtml"] = [self.lh_list, rb, ob, bb]
        self.scan_html()

    def scan_html(self):
        self.lh_list.clear()
        root = "/mnt/SDCARD/Roms/HTML"
        try:
            os.makedirs(root, exist_ok=True)
        except Exception:
            pass
        try:
            names = sorted(os.listdir(root))
        except Exception:
            names = []
        for fn in names:
            if fn.lower().endswith((".html", ".htm")):
                it = QListWidgetItem(fn)
                it.setData(Qt.UserRole, os.path.join(root, fn))
                self.lh_list.addItem(it)
        if not self.lh_list.count():
            it = QListWidgetItem("(empty)")
            it.setFlags(Qt.NoItemFlags)
            self.lh_list.addItem(it)

    def open_html(self):
        it = self.lh_list.currentItem()
        if it and it.data(Qt.UserRole):
            self.launch_browser("file://" + it.data(Qt.UserRole))

    # ---------- 语言 ----------
    def build_language(self):
        w = self.page("language")
        lay = QVBoxLayout(w)
        lay.setContentsMargins(24, 10, 24, 10)
        lay.setSpacing(10)
        lay.addWidget(self.title(self.t("lang_title")))
        self.lang_label = QLabel("")
        self.lang_label.setStyleSheet("color:#9aa4b8;font-size:13px;")
        lay.addWidget(self.lang_label)
        zb = self.btn("中文", lambda: self.set_language("zh"), h=48)
        eb = self.btn("English", lambda: self.set_language("en"), h=48)
        bb = self.btn(self.t("back"), lambda: self.goto("settings"), h=36)
        lay.addWidget(zb)
        lay.addWidget(eb)
        lay.addStretch(1)
        lay.addWidget(bb)
        self.nav["language"] = [zb, eb, bb]

    def set_language(self, lang):
        if lang not in T:
            return
        self.settings["lang"] = lang
        save_json(SETTINGS, self.settings)
        self.lang = lang
        self.rebuild()
        self.goto("language")
        self.lang_label.setText(self.t("lang_now"))


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("MiyooBrowserLauncher")
    app.setStyleSheet("""
        QWidget { background:#101014; color:#e6e6e6; }
        QPushButton { background:#242833; color:#e6e6e6; border:1px solid #333a48;
                      border-radius:8px; font-size:16px; padding:6px; }
        QPushButton:focus { background:#2f6fd0; border:1px solid #7db2ff; }
        QPushButton:pressed { background:#1c4f9c; }
        QListWidget { background:#151821; color:#ddd; border:1px solid #2a2f3a; font-size:14px; }
        QListWidget::item:selected { background:#2f6fd0; color:#fff; }
        QLineEdit { background:#22242c; color:#eee; border:1px solid #333; padding:4px; font-size:15px; }
        QLabel { color:#e6e6e6; }
        QScrollArea { border:none; }
    """)
    f = QFont("WenQuanYi Micro Hei")
    f.setPointSize(10)
    app.setFont(f)
    w = Launcher()
    w.showFullScreen()

    shot = os.environ.get("BROWSER_SHOT") if os.environ.get("BROWSER_ALLOW_SHOT") == "1" else None
    if shot:
        page = os.environ.get("BROWSER_SHOT_PAGE")
        if page:
            QTimer.singleShot(1500, lambda: w.goto(page))
        n = int(os.environ.get("BROWSER_SHOT_DOWN", "0") or 0)
        if n:
            def _down():
                for _ in range(n):
                    w.on_nav("down")
            QTimer.singleShot(2200, _down)
        def _grab():
            w.grab().save(shot, "PNG")
            print("SHOT saved", flush=True)
            app.quit()
        QTimer.singleShot(4000, _grab)

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
