#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Miyoo Flip 浏览器外壳（PyQt5 + QtWebEngine，linuxfb + 软件渲染）

- 标签页 / 地址栏
- 屏幕键盘（F1 或工具栏 ⌨；D-pad 选键、A 输入、B 退格、START 回车）
- 全屏（F11 或工具栏 ⛶）
- 缩放：L1 缩小 / R1 放大（Ctrl+- / Ctrl+= 也行）
- 手柄输入走 FIFO /tmp/qtbrowser.in（不依赖 Qt 的 evdev 插件）
"""
import os
import sys
import json
import socket
import struct
import time

from PyQt5.QtCore import (Qt, QUrl, QTimer, QPoint, QPointF, QEvent, QObject,
                          QCoreApplication, QSocketNotifier)
from PyQt5.QtGui import (QFont, QKeySequence, QPixmap, QPainter, QColor,
                         QPolygon, QMouseEvent, QWheelEvent, QKeyEvent, QCursor)
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLineEdit, QPushButton, QTabWidget, QShortcut, QGridLayout, QLabel,
    QScrollArea, QFrame
)
from PyQt5.QtWebEngineWidgets import QWebEngineView, QWebEnginePage

HOME = os.environ.get("BROWSER_HOME", "https://www.baidu.com")
PYDICT = {}
try:
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pinyin.json"),
              "r", encoding="utf-8") as _f:
        PYDICT = {k: v.split("|") for k, v in json.load(_f).items()}
except Exception:
    PYDICT = {}


def load_conf():
    try:
        p = os.path.join(os.path.dirname(__file__), "browser.conf")
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


class WebView(QWebEngineView):
    def __init__(self, window):
        super().__init__()
        self.win = window
        self.setPage(QWebEnginePage(window.profile, self))
        # linuxfb 上 WebEngine 的右键菜单是独立弹窗，容易叠一堆且关不掉
        self.setContextMenuPolicy(Qt.NoContextMenu)
        self.urlChanged.connect(self.on_url)
        self.titleChanged.connect(self.on_title)

    def contextMenuEvent(self, event):
        event.accept()

    def on_url(self, url):
        if self is self.win.current_view():
            self.win.url_edit.setText(url.toString())
            self.win.url_edit.setCursorPosition(0)

    def on_title(self, title):
        i = self.win.tabs.indexOf(self)
        if i >= 0:
            self.win.tabs.setTabText(i, (title or "…")[:12])

    def createWindow(self, _type):
        return self.win.new_tab()


class KeyButton(QPushButton):
    """键盘按键：方向键在网格里移动；中文模式下左右选候选"""
    def __init__(self, text, kb):
        super().__init__(text)
        self.kb = kb
        self.setFocusPolicy(Qt.StrongFocus)

    def keyPressEvent(self, e):
        k = e.key()
        if k in (Qt.Key_Up, Qt.Key_Down, Qt.Key_Left, Qt.Key_Right):
            dx = -1 if k == Qt.Key_Left else (1 if k == Qt.Key_Right else 0)
            dy = -1 if k == Qt.Key_Up else (1 if k == Qt.Key_Down else 0)
            self.kb.on_arrow(self, dx, dy)
            return
        if k in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.click()
            return
        super().keyPressEvent(e)


class Keyboard(QWidget):
    KEYS = [
        list("1234567890"),
        list("qwertyuiop"),
        list("asdfghjkl;"),
        list("zxcvbnm,./"),
    ]
    ACTIONS = ["SPACE", ".com", ":", "/", "?", "=", "&", "_", "DEL", "OK"]
    MAX_CAND = 40

    def __init__(self, window):
        super().__init__()
        self.win = window
        self.cn = False
        self.py = ""
        self.cands = []
        self.sel = 0
        self.setStyleSheet("""
            QPushButton { background:#242833; color:#e6e6e6; border:1px solid #333a48;
                          border-radius:6px; font-size:15px; }
            QPushButton:focus { background:#2f6fd0; border:1px solid #7db2ff; }
            QPushButton:pressed { background:#1c4f9c; }
            QLabel { color:#dfe6f0; }
        """)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(3, 3, 3, 3)
        outer.setSpacing(3)

        bar = QHBoxLayout()
        bar.setSpacing(4)
        self.mode_btn = KeyButton("EN", self)
        self.mode_btn.setFixedSize(56, 26)
        self.mode_btn.clicked.connect(self.toggle_mode)
        self.cand_label = QLabel("")
        self.cand_label.setStyleSheet("color:#7db2ff;font-size:15px;padding-left:2px;")
        self.cand_label.setMaximumWidth(120)
        bar.addWidget(self.mode_btn)
        bar.addWidget(self.cand_label)

        # 候选做成可聚焦按钮，放在横向滚动区里：方向键左右选，自动跟随滚动
        self.cand_scroll = QScrollArea()
        self.cand_scroll.setFrameShape(QFrame.NoFrame)
        self.cand_scroll.setWidgetResizable(False)
        self.cand_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.cand_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.cand_scroll.setFixedHeight(30)
        self.cand_inner = QWidget()
        self.cand_row = QHBoxLayout(self.cand_inner)
        self.cand_row.setContentsMargins(0, 0, 0, 0)
        self.cand_row.setSpacing(4)
        self.cand_btns = []
        for i in range(self.MAX_CAND):
            b = KeyButton("", self)
            b.setFixedHeight(26)
            b.setMinimumWidth(26)
            b.clicked.connect(lambda _, i=i: self.commit_at(i))
            b.setVisible(False)
            self.cand_row.addWidget(b)
            self.cand_btns.append(b)
        self.cand_scroll.setWidget(self.cand_inner)
        bar.addWidget(self.cand_scroll, 1)

        self.tip = QLabel("")
        self.tip.setStyleSheet("color:#8a93a6;font-size:14px;padding-left:4px;")
        bar.addWidget(self.tip)
        outer.addLayout(bar)

        keys_w = QWidget()
        grid = QGridLayout(keys_w)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(3)
        outer.addWidget(keys_w)

        self.buttons = []
        self.pos = {}
        self.where = {}

        for r, row in enumerate(self.KEYS):
            for c, ch in enumerate(row):
                b = KeyButton(ch, self)
                b.setFixedHeight(31)
                b.clicked.connect(lambda _, ch=ch: self.input_char(ch))
                grid.addWidget(b, r, c)
                self.buttons.append(b)
                self.pos[(r, c)] = b
                self.where[b] = (r, c)

        n = len(self.KEYS)
        for i, a in enumerate(self.ACTIONS):
            r = n + i // 5
            c = i % 5
            b = KeyButton(a, self)
            b.setFixedHeight(27)
            b.clicked.connect(lambda _, a=a: self.do_action(a))
            grid.addWidget(b, r, c)
            self.buttons.append(b)
            self.pos[(r, c)] = b
            self.where[b] = (r, c)

        self.nrows = n + 2
        self._grid_focus = self.pos.get((1, 0))
        # 顶部「中/英」按钮也纳入焦点导航：最上排按上可到，按下回到第一排
        self.where[self.mode_btn] = (-1, 0)

    # ---------- 中英切换 ----------
    def toggle_mode(self):
        self.cn = not self.cn
        self.py = ""
        self.cands = []
        self.sel = 0
        self.mode_btn.setText("中文" if self.cn else "EN")
        self.update_label()
        if QApplication.focusWidget() in self.cand_btns:
            self.mode_btn.setFocus()

    def update_label(self):
        if not self.cn:
            self.cand_label.setText("English  ↑切换")
            self._show_cands(0)
            return
        if not self.py:
            self.cand_label.setText("拼音输入…  ↑切换")
            self._show_cands(0)
            return
        n = min(len(self.cands), self.MAX_CAND)
        if n == 0:
            self.cand_label.setText(self.py + "  (无候选)")
            self._show_cands(0)
            return
        self.cand_label.setText(self.py)
        self._show_cands(n)

    def _show_cands(self, n):
        for i, b in enumerate(self.cand_btns):
            if i < n:
                b.setText(self.cands[i])
                b.setVisible(True)
            else:
                b.setVisible(False)
        self.cand_inner.adjustSize()
        self.cand_scroll.horizontalScrollBar().setValue(0)
        self.tip.setText("↑选 A上屏" if n else "")
        self.tip.setVisible(bool(n))

    def ensure_cand_visible(self, btn):
        try:
            if btn in self.cand_btns:
                self.cand_scroll.ensureWidgetVisible(btn, 40, 0)
        except Exception:
            pass

    def lookup(self):
        if not self.py:
            self.cands = []
            return
        if self.py in PYDICT:
            self.cands = PYDICT[self.py][:self.MAX_CAND]
            return
        found = []
        # 没拼完时按短到长找（"nih" -> nihao -> 你好）
        for k in sorted((k for k in PYDICT if k.startswith(self.py)), key=len)[:4]:
            found.extend(PYDICT[k][:2])
            if len(found) >= self.MAX_CAND:
                break
        self.cands = found[:self.MAX_CAND]

    def input_char(self, ch):
        if not self.cn:
            self.win.insert_text(ch)
            return
        if ch.isalpha():
            self.py += ch
            self.sel = 0
            self.lookup()
            self.update_label()
        else:
            self.commit_or_insert(ch)

    def commit(self):
        return self.commit_at(0)

    def commit_at(self, idx):
        if not self.cands:
            return False
        if idx < 0 or idx >= len(self.cands):
            idx = 0
        self.win.insert_text(self.cands[idx])
        self.py = ""
        self.cands = []
        self.sel = 0
        self.update_label()
        self.restore_grid_focus()
        return True

    def restore_grid_focus(self):
        t = self._grid_focus
        try:
            if t is not None and t.isVisible():
                t.setFocus()
                return
        except RuntimeError:
            pass
        t = self.pos.get((1, 0))
        if t:
            t.setFocus()

    def commit_or_insert(self, ch):
        if self.cands and self.commit():
            return
        self.win.insert_text(ch)

    def on_arrow(self, btn, dx, dy):
        self.move_focus(btn, dx, dy)

    def bar_items(self):
        return [self.mode_btn] + [b for b in self.cand_btns if b.isVisible()]

    def row_width(self, r):
        cs = [c for (rr, c) in self.pos if rr == r]
        return max(cs) + 1 if cs else 0

    def move_focus(self, btn, dx, dy):
        items = self.bar_items()
        if btn in items:
            i = items.index(btn)
            if dy > 0:
                # 从候选栏回到键盘第一排
                t = self.pos.get((0, max(0, min(9, i - 1))))
                if t:
                    t.setFocus()
                    self._grid_focus = t
            elif dx:
                j = max(0, min(len(items) - 1, i + dx))
                items[j].setFocus()
                self.ensure_cand_visible(items[j])
            return
        rc = self.where.get(btn)
        if not rc:
            return
        r, c = rc
        if dy:
            nr = r + dy
            if nr < 0:
                # 从数字排往上：优先落到候选（没有候选时是「中/英」按钮）
                j = min(len(items) - 1, c + 1)
                items[j].setFocus()
                self.ensure_cand_visible(items[j])
                return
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
            self._grid_focus = t

    def type_char(self, ch):
        self.input_char(ch)

    def do_action(self, a):
        if a == "SPACE":
            self.commit_or_insert(" ")
        elif a == ".com":
            self.commit_or_insert(".com")
        elif a == "DEL":
            if self.cn and self.py:
                self.py = self.py[:-1]
                self.lookup()
                self.sel = 0
                self.update_label()
                if QApplication.focusWidget() in self.cand_btns:
                    self.restore_grid_focus()
            else:
                self.win.press_key("BackSpace")
        elif a == "OK":
            if self.cn and self.cands:
                self.commit()
            else:
                self.win.press_key("Return")
                self.win.toggle_keyboard(False)
        else:
            self.commit_or_insert(a)


class BrowserWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Browser")
        self.kb_target = None
        self._url_replace = False
        self.resize(640, 480)

        # 速度（设置里可改，存 settings.json）
        self.mouse_speed = 1.0
        self.scroll_speed = 1.0
        try:
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   "settings.json"), "r", encoding="utf-8") as f:
                st = json.load(f)
            self.mouse_speed = max(0.2, min(3.0, float(st.get("mouse_speed", 1.0))))
            self.scroll_speed = max(0.2, min(3.0, float(st.get("scroll_speed", 1.0))))
        except Exception:
            pass

        from PyQt5.QtWebEngineWidgets import QWebEngineProfile
        self.profile = QWebEngineProfile("miyoo", self)
        self.profile.setHttpUserAgent(
            "Mozilla/5.0 (X11; Linux aarch64) AppleWebKit/537.36 (KHTML, like Gecko) "
            "MiyooFlip/1.0 Safari/537.36")
        self.profile.downloadRequested.connect(self.on_download)

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # 工具栏
        self.toolbar = QWidget()
        tb = QHBoxLayout(self.toolbar)
        tb.setContentsMargins(4, 2, 4, 2)
        tb.setSpacing(4)

        def mk(text, slot, w=40):
            b = QPushButton(text)
            b.setFixedSize(w, 32)
            b.clicked.connect(slot)
            return b

        tb.addWidget(mk("←", self.go_back))
        tb.addWidget(mk("→", self.go_forward))
        tb.addWidget(mk("刷新", self.reload, 52))
        self.url_edit = QLineEdit()
        self.url_edit.setFixedHeight(32)
        self.url_edit.setContextMenuPolicy(Qt.NoContextMenu)
        self.url_edit.returnPressed.connect(self.navigate)
        self.url_edit.setStyleSheet(
            "QLineEdit{background:#22242c;color:#eee;border:1px solid #333;"
            "border-radius:4px;padding:2px 6px;font-size:14px}")
        tb.addWidget(self.url_edit, 1)

        tb.addWidget(mk("网址", self.focus_url, 52))
        tb.addWidget(mk("键盘", lambda: self.toggle_keyboard(), 56))
        tb.addWidget(mk("全屏", lambda: self.toggle_fullscreen(), 56))
        root.addWidget(self.toolbar)

        # 标签栏
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self.on_tab_changed)
        self.tabs.setStyleSheet("""
            QTabBar::tab { background:#1b1e26; color:#bbb; padding:4px 8px; font-size:12px; }
            QTabBar::tab:selected { background:#2f6fd0; color:#fff; }
        """)
        plus = QPushButton("+")
        plus.setFixedSize(28, 24)
        plus.clicked.connect(lambda: self.new_tab(HOME))
        self.tabs.setCornerWidget(plus, Qt.TopRightCorner)
        self.newtab_btn = plus
        root.addWidget(self.tabs, 1)

        # 屏幕键盘
        self.kb = Keyboard(self)
        self.kb.setVisible(False)
        self.kb.setFixedHeight(248)
        root.addWidget(self.kb)

        # 鼠标指针（软件绘制）
        self.cursor = QLabel(central)
        self.cursor.setPixmap(self.make_cursor_pixmap())
        self.cursor.setFixedSize(16, 20)
        self.cursor.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.cursor.move(320, 240)
        self.cursor.raise_()

        # 快捷键（硬件键盘）
        QShortcut(QKeySequence("F1"), self, activated=lambda: self.toggle_keyboard())
        QShortcut(QKeySequence("F11"), self, activated=lambda: self.toggle_fullscreen())
        QShortcut(QKeySequence("Ctrl+T"), self, activated=lambda: self.new_tab(HOME))
        QShortcut(QKeySequence("Ctrl+W"), self, activated=lambda: self.close_tab(self.tabs.currentIndex()))
        QShortcut(QKeySequence("Ctrl+="), self, activated=lambda: self.zoom(+1))
        QShortcut(QKeySequence("Ctrl++"), self, activated=lambda: self.zoom(+1))
        QShortcut(QKeySequence("Ctrl+-"), self, activated=lambda: self.zoom(-1))
        QShortcut(QKeySequence("Ctrl+0"), self, activated=lambda: self.zoom(0))

        self.fullscreen_chrome = False
        self.new_tab(HOME)

        self.vin = VirtualInput(self)
        self.vin.start()
        QApplication.instance().focusChanged.connect(self.on_focus_changed)

    def on_focus_changed(self, old, new):
        """记住最后聚焦的输入框，屏幕键盘输入要送到它里面"""
        if isinstance(new, QLineEdit):
            self.kb_target = new
        elif isinstance(new, QWebEngineView):
            self.kb_target = None

    def make_cursor_pixmap(self):
        pm = QPixmap(16, 20)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        poly = QPolygon([QPoint(0, 0), QPoint(0, 16), QPoint(4, 12),
                         QPoint(7, 19), QPoint(9, 18), QPoint(6, 11), QPoint(11, 11)])
        p.setBrush(QColor(255, 255, 255))
        p.setPen(QColor(0, 0, 0))
        p.drawPolygon(poly)
        p.end()
        return pm

    # ---------- 标签 ----------
    def current_view(self):
        return self.tabs.currentWidget()

    def new_tab(self, url=None):
        v = WebView(self)
        i = self.tabs.addTab(v, "…")
        self.tabs.setCurrentIndex(i)
        if url:
            v.setUrl(QUrl(url))
        v.setFocus()
        return v

    def close_tab(self, i):
        if i < 0:
            return
        w = self.tabs.widget(i)
        self.tabs.removeTab(i)
        if w:
            w.deleteLater()
        if self.tabs.count() == 0:
            self.new_tab(HOME)

    def on_tab_changed(self, i):
        v = self.tabs.widget(i)
        if v:
            self.url_edit.setText(v.url().toString())
            self.url_edit.setCursorPosition(0)
            v.setFocus()

    # ---------- 导航 ----------
    def navigate(self):
        t = self.url_edit.text().strip()
        if not t:
            return
        self._url_replace = False
        if not (t.startswith("http://") or t.startswith("https://") or t.startswith("file:")):
            t = "https://" + t
        v = self.current_view()
        if v:
            v.setUrl(QUrl(t))
            v.setFocus()

    def go_back(self):
        v = self.current_view()
        if v:
            v.back()

    def go_forward(self):
        v = self.current_view()
        if v:
            v.forward()

    def reload(self):
        v = self.current_view()
        if v:
            v.reload()

    # ---------- 下载 ----------
    def on_download(self, download):
        try:
            d = "/mnt/SDCARD/Downloads"
            os.makedirs(d, exist_ok=True)
            name = os.path.basename(download.path()) or download.suggestedFileName()
            if not name:
                name = "download.bin"
            target = os.path.join(d, name)
            i = 1
            base, ext = os.path.splitext(name)
            while os.path.exists(target):
                target = os.path.join(d, "%s_%d%s" % (base, i, ext))
                i += 1
            download.setPath(target)
            download.accept()
            try:
                self.statusBar().showMessage("下载中: " + os.path.basename(target), 8000)
            except Exception:
                pass

            def done():
                try:
                    self.statusBar().showMessage("已保存: " + target, 8000)
                except Exception:
                    pass
            download.finished.connect(done)
        except Exception as e:
            print("download error:", e, flush=True)

    # ---------- 缩放 ----------
    def zoom(self, direction):
        v = self.current_view()
        if not v:
            return
        z = v.zoomFactor()
        if direction > 0:
            z = min(z * 1.15, 3.0)
        elif direction < 0:
            z = max(z / 1.15, 0.35)
        else:
            z = 1.0
        v.setZoomFactor(z)

    # ---------- 输入 ----------
    def insert_text(self, text):
        if self.kb_target is self.url_edit:
            if self._url_replace:
                self.url_edit.setText(text)
                self.url_edit.setCursorPosition(len(text))
                self._url_replace = False
            else:
                self.url_edit.insert(text)
            return
        if self.kb_target is not None:
            self.kb_target.insert(text)
            return
        v = self.current_view()
        if not v:
            return
        js = """
        (function(t){
          var el = document.activeElement;
          if (!el) return;
          var tag = (el.tagName||'').toLowerCase();
          if (tag === 'input' || tag === 'textarea') {
            var s = el.selectionStart, e = el.selectionEnd;
            if (s !== null && e !== null) {
              el.value = el.value.slice(0,s) + t + el.value.slice(e);
              el.selectionStart = el.selectionEnd = s + t.length;
            } else { el.value += t; }
            el.dispatchEvent(new Event('input', {bubbles:true}));
            el.dispatchEvent(new Event('change', {bubbles:true}));
          } else if (el.isContentEditable) {
            document.execCommand('insertText', false, t);
          }
        })(%s);
        """ % json.dumps(text)
        v.page().runJavaScript(js)

    def press_key(self, key):
        if self.kb_target is not None:
            if key == "Return":
                if self.kb_target is self.url_edit:
                    self.navigate()
                return
            if key == "BackSpace":
                self._url_replace = False
                self.kb_target.backspace()
                return
        v = self.current_view()
        if not v:
            return
        if key == "Return":
            v.page().runJavaScript("""
              (function(){
                var el=document.activeElement;
                if(el){ el.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',keyCode:13,bubbles:true}));
                        el.dispatchEvent(new KeyboardEvent('keyup',{key:'Enter',keyCode:13,bubbles:true}));
                        if(el.form){ el.form.submit(); } }
              })();""")
        elif key == "BackSpace":
            v.page().runJavaScript("""
              (function(){
                var el=document.activeElement;
                if(!el) return;
                var tag=(el.tagName||'').toLowerCase();
                if(tag==='input'||tag==='textarea'){
                  var s=el.selectionStart,e=el.selectionEnd;
                  if(s!==null&&e!==null&&(s>0||e>s)){
                    var a=s===e?s-1:s;
                    el.value=el.value.slice(0,a)+el.value.slice(e);
                    el.selectionStart=el.selectionEnd=a;
                    el.dispatchEvent(new Event('input',{bubbles:true}));
                  }
                } else if(el.isContentEditable){ document.execCommand('delete'); }
              })();""")

    # ---------- 键盘 / 全屏 ----------
    def focus_url(self):
        """网址按钮：选中地址栏并直接打开键盘，输入完按 OK 导航"""
        self.url_edit.setFocus(Qt.OtherFocusReason)
        self.url_edit.selectAll()
        self.kb_target = self.url_edit
        self.toggle_keyboard(True)

    def toggle_keyboard(self, show=None):
        vis = (not self.kb.isVisible()) if show is None else show
        self.kb.setVisible(vis)
        if vis:
            if self.kb_target is self.url_edit:
                self._url_replace = True
                self.url_edit.selectAll()
            if self.kb.buttons:
                self.kb.pos.get((1, 0), self.kb.buttons[0]).setFocus()
        else:
            v = self.current_view()
            if v:
                v.setFocus()

    def toggle_fullscreen(self):
        self.fullscreen_chrome = not self.fullscreen_chrome
        if self.fullscreen_chrome:
            self.toolbar.setVisible(False)
            self.tabs.tabBar().setVisible(False)
            if getattr(self, "newtab_btn", None):
                self.newtab_btn.setVisible(False)
            self.kb.setVisible(False)
        else:
            self.toolbar.setVisible(True)
            self.tabs.tabBar().setVisible(True)
            if getattr(self, "newtab_btn", None):
                self.newtab_btn.setVisible(True)


class VirtualInput:
    """从 Unix 数据报 socket 读手柄事件，转成 Qt 事件派发"""
    SOCK = "/tmp/qtbrowser.sock"

    KEYMAP = {
        "Up": Qt.Key_Up, "Down": Qt.Key_Down,
        "Left": Qt.Key_Left, "Right": Qt.Key_Right,
        "Return": Qt.Key_Return, "BackSpace": Qt.Key_Backspace,
        "Escape": Qt.Key_Escape, "Tab": Qt.Key_Tab,
    }

    def __init__(self, win):
        self.win = win
        self.sock = None
        self.notifier = None
        self.x = 320
        self.y = 240
        self.buttons = 0
        self.mx_acc = 0.0
        self.my_acc = 0.0
        self.vx = 0
        self.vy = 0
        self.scroll_acc_x = 0.0
        self.scroll_acc_y = 0.0
        self.last_v = 0.0
        self.scroll_timer = QTimer(win)
        self.scroll_timer.setInterval(16)
        self.scroll_timer.timeout.connect(self.scroll_tick)

    def start(self):
        try:
            if os.path.exists(self.SOCK):
                os.unlink(self.SOCK)
        except OSError:
            pass
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        self.sock.setblocking(False)
        try:
            self.sock.bind(self.SOCK)
            os.chmod(self.SOCK, 0o666)
        except OSError as e:
            print("bind sock failed:", e, flush=True)
            self.sock = None
            return
        self.notifier = QSocketNotifier(self.sock.fileno(), QSocketNotifier.Read, self.win)
        self.notifier.activated.connect(self.on_readable)

    def on_readable(self):
        while True:
            try:
                data = self.sock.recv(256)
            except BlockingIOError:
                break
            except OSError:
                break
            if not data:
                break
            try:
                self.handle(data.decode("utf-8", "ignore").strip())
            except Exception:
                pass

    def target_at(self):
        w = QApplication.widgetAt(self.x, self.y)
        return w or self.win.current_view()

    def handle(self, line):
        if not line:
            return
        try:
            with open("/tmp/vin.log", "a") as f:
                f.write("cmd=%s focus=%s\n" % (line, type(QApplication.focusWidget()).__name__))
        except Exception:
            pass
        parts = line.split()
        cmd = parts[0]
        if cmd == "m" and len(parts) >= 3:
            self.move(int(parts[1]), int(parts[2]))
        elif cmd == "b" and len(parts) >= 3:
            self.click(int(parts[1]), int(parts[2]) == 1)
        elif cmd == "w" and len(parts) >= 2:
            if len(parts) >= 3:
                self.wheel(int(parts[1]), int(parts[2]))
            else:
                self.wheel(0, int(parts[1]))
        elif cmd == "v" and len(parts) >= 3:
            self.set_velocity(int(parts[1]), int(parts[2]))
        elif cmd == "k" and len(parts) >= 2:
            self.key(parts[1])

    # ---- 鼠标 ----
    def move(self, dx, dy):
        s = getattr(self.win, "mouse_speed", 1.0)
        if s != 1.0:
            self.mx_acc += dx * s
            self.my_acc += dy * s
            dx = int(self.mx_acc)
            dy = int(self.my_acc)
            self.mx_acc -= dx
            self.my_acc -= dy
        if not dx and not dy:
            return
        self.x = max(0, min(self.win.width() - 1, self.x + dx))
        self.y = max(0, min(self.win.height() - 1, self.y + dy))
        self.win.cursor.move(self.x, self.y)
        try:
            with open("/tmp/vin.pos", "w") as f:
                f.write("%d %d\n" % (self.x, self.y))
        except Exception:
            pass
        w = self.target_at()
        if w:
            local = w.mapFrom(self.win, QPoint(self.x, self.y))
            ev = QMouseEvent(QEvent.MouseMove, QPointF(local), QPointF(local),
                             QPointF(self.x, self.y), Qt.NoButton, Qt.NoButton, Qt.NoModifier)
            QCoreApplication.postEvent(w, ev)

    def click(self, btn, down):
        # 屏幕键盘打开时：A=确认当前键，B=退格
        kb_open = self.win.kb.isVisible()
        if kb_open:
            if not down:
                return
            if btn == 0:
                w = QApplication.focusWidget()
                if w is not None and hasattr(w, "click"):
                    w.click()
            else:
                kb = self.win.kb
                if kb.cn and kb.py:
                    kb.do_action("DEL")
                else:
                    self.win.press_key("BackSpace")
            return
        # B=后退（linuxfb 上右键菜单会叠弹窗且关不掉，右键已禁用）
        if btn == 1:
            if down:
                self.win.go_back()
            return
        w = self.target_at()
        if not w:
            return
        # 点地址栏：聚焦并全选，键盘输入时直接替换旧网址
        if down and btn == 0 and w is self.win.url_edit:
            w.setFocus(Qt.MouseFocusReason)
            w.selectAll()
            self.win._url_replace = True
            return
        # 合成鼠标事件不会触发 Qt 的“点击聚焦”，这里手动聚焦
        if down and btn == 0:
            self.win._url_replace = False
            w.setFocus(Qt.MouseFocusReason)
        qbtn = Qt.LeftButton if btn == 0 else Qt.RightButton
        if down:
            self.buttons |= qbtn
            t = QEvent.MouseButtonPress
        else:
            self.buttons &= ~qbtn
            t = QEvent.MouseButtonRelease
        local = w.mapFrom(self.win, QPoint(self.x, self.y))
        ev = QMouseEvent(t, QPointF(local), QPointF(local), QPointF(self.x, self.y),
                         qbtn, Qt.MouseButtons(self.buttons), Qt.NoModifier)
        QCoreApplication.postEvent(w, ev)

    def wheel(self, dx, dy):
        """离散滚动：dx>0 向右，dy>0 向下"""
        self.wheel_px(dx * 40, dy * 40)

    def wheel_px(self, px, py):
        """按像素滚动：px>0 向右，py>0 向下"""
        v = self.win.current_view()
        w = self.target_at()
        # 光标不在网页上时，退回 WebEngine 的渲染控件
        if v and not (w is v or v.isAncestorOf(w)):
            w = v.focusProxy() or v
        if not w:
            return
        local = w.mapFrom(self.win, QPoint(self.x, self.y))
        # QtWebEngine 里滚轮负值才是向右/向下，这里两个轴都取反
        ev = QWheelEvent(QPointF(local), QPointF(self.x, self.y),
                         QPoint(-px, -py), QPoint(int(-px * 3), int(-py * 3)),
                         Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False)
        QCoreApplication.postEvent(w, ev)

    def set_velocity(self, vx, vy):
        """右摇杆模拟量（-100..100），按力度持续滚动"""
        self.vx = max(-100, min(100, vx))
        self.vy = max(-100, min(100, vy))
        self.last_v = time.monotonic()
        if self.vx or self.vy:
            if not self.scroll_timer.isActive():
                self.scroll_timer.start()
        else:
            self.scroll_timer.stop()
            self.scroll_acc_x = self.scroll_acc_y = 0.0

    def scroll_tick(self):
        # inputd 掉线保护：超过 0.8 秒没更新就停
        if time.monotonic() - self.last_v > 0.8:
            self.set_velocity(0, 0)
            return
        speed = getattr(self.win, "scroll_speed", 1.0)
        self.scroll_acc_x += self.vx * 0.2 * speed
        self.scroll_acc_y += self.vy * 0.2 * speed
        px = int(self.scroll_acc_x)
        py = int(self.scroll_acc_y)
        self.scroll_acc_x -= px
        self.scroll_acc_y -= py
        if px or py:
            self.wheel_px(px, py)

    # ---- 键盘 ----
    def key(self, name):
        if name == "QUIT":
            QCoreApplication.quit()
            return
        if name == "F1":
            self.win.toggle_keyboard()
            return
        if name == "F11":
            self.win.toggle_fullscreen()
            return
        if name == "TAB_CLOSE":
            self.win.close_tab(self.win.tabs.currentIndex())
            return
        if name == "TAB_NEW":
            self.win.new_tab(HOME)
            return
        if name == "NAV_BACK":
            self.win.go_back()
            return
        if name == "NAV_FORWARD":
            self.win.go_forward()
            return
        if name in ("ctrl+plus", "ctrl+minus"):
            self.win.zoom(1 if name == "ctrl+plus" else -1)
            return
        if name == "ctrl+0":
            self.win.zoom(0)
            return
        k = self.KEYMAP.get(name)
        if k is None:
            return
        w = QApplication.focusWidget() or self.win.current_view()
        if not w:
            return
        for t in (QEvent.KeyPress, QEvent.KeyRelease):
            QCoreApplication.postEvent(w, QKeyEvent(t, k, Qt.NoModifier))


class ContextMenuBlocker(QObject):
    """linuxfb 上右键菜单是独立弹窗，会叠一堆且关不掉，直接吞掉"""
    def eventFilter(self, obj, ev):
        return ev.type() == QEvent.ContextMenu


def main():
    # 代理：从 settings.json 读，追加到 Chromium flags（如果还没有）
    try:
        with open(os.path.join(os.path.dirname(__file__), "settings.json"),
                  "r", encoding="utf-8") as f:
            st = json.load(f)
        p = st.get("proxy") or {}
        flags = os.environ.get("QTWEBENGINE_CHROMIUM_FLAGS", "")
        if (p.get("type") in ("http", "socks5") and p.get("host") and p.get("port")
                and "--proxy-server" not in flags):
            scheme = "http" if p["type"] == "http" else "socks5"
            proxy = "%s://%s:%d" % (scheme, p["host"], int(p["port"]))
            os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = (flags + " --proxy-server=" + proxy).strip()
    except Exception:
        pass

    app = QApplication(sys.argv)
    app.setApplicationName("MiyooBrowser")
    _ctx_blocker = ContextMenuBlocker(app)
    app.installEventFilter(_ctx_blocker)
    f = QFont("WenQuanYi Micro Hei")
    f.setPointSize(10)
    app.setFont(f)
    w = BrowserWindow()
    w.showFullScreen()

    shot = os.environ.get("BROWSER_SHOT") if os.environ.get("BROWSER_ALLOW_SHOT") == "1" else None
    if os.environ.get("BROWSER_SELFTEST") == "1":
        QTimer.singleShot(3000, lambda: w.vin.handle("k F1"))
        QTimer.singleShot(4200, lambda: w.vin.handle("k Down"))
        QTimer.singleShot(4600, lambda: w.vin.handle("k Right"))
        QTimer.singleShot(5000, lambda: w.vin.handle("m 40 30"))
        QTimer.singleShot(5400, lambda: w.vin.handle("m 40 30"))
    if os.environ.get("BROWSER_START_FULLSCREEN"):
        QTimer.singleShot(2500, lambda: w.toggle_fullscreen() if not w.fullscreen_chrome else None)
    if shot:
        if os.environ.get("BROWSER_START_KB"):
            QTimer.singleShot(3000, lambda: w.toggle_keyboard(True))
        if os.environ.get("BROWSER_KB_NAV"):
            def _nav_test():
                w.toggle_keyboard(True)
                for i, k in enumerate(os.environ.get("BROWSER_KB_NAV", "").split(",")):
                    if k:
                        QTimer.singleShot(350 * (i + 1),
                                          lambda k=k: w.vin.handle("k " + k))
            QTimer.singleShot(3400, _nav_test)
        if os.environ.get("BROWSER_KB_PINYIN"):
            def _py_test():
                w.toggle_keyboard(True)
                if not w.kb.cn:
                    w.kb.toggle_mode()
                for ch in os.environ.get("BROWSER_KB_PINYIN", ""):
                    w.kb.input_char(ch)
                if os.environ.get("BROWSER_KB_COMMIT") == "1":
                    w.kb.commit()
            QTimer.singleShot(3200, _py_test)

        def _grab():
            pm = w.grab()
            ok = pm.save(shot, "PNG")
            print("SHOT saved=%s size=%dx%d" % (ok, pm.width(), pm.height()), flush=True)
            app.quit()
        QTimer.singleShot(9000, _grab)

    rc = app.exec_()
    # QtWebEngine 在 linuxfb 上退出时偶尔会在析构阶段 segfault（页面还没删干净），
    # 直接结束进程；UI 由 launch.sh 负责恢复。
    os._exit(rc if isinstance(rc, int) else 0)


if __name__ == "__main__":
    main()
