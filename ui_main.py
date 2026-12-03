import ctypes
import sys
from ctypes import wintypes

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QStackedWidget,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

import theme
from reminders import ReminderStore
from ui_reminder import ReminderPage
from ui_widgets import Avatar

APP_NAME = "怀月小筑"

WM_NCHITTEST = 0x0084
HIT_CODES = {
    "left": 10, "right": 11, "top": 12, "bottom": 15,
    "topleft": 13, "topright": 14, "bottomleft": 16, "bottomright": 17,
}


class _WINRECT(ctypes.Structure):
    _fields_ = [
        ("left", ctypes.c_long),
        ("top", ctypes.c_long),
        ("right", ctypes.c_long),
        ("bottom", ctypes.c_long),
    ]


class DragArea(QWidget):
    """按住拖动整个窗口。"""

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = e.globalPosition().toPoint() - self.window().frameGeometry().topLeft()
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        if e.buttons() & Qt.MouseButton.LeftButton and hasattr(self, "_drag_pos"):
            self.window().move(e.globalPosition().toPoint() - self._drag_pos)
        super().mouseMoveEvent(e)


class Frame(QWidget):
    RADIUS = 18

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(r, self.RADIUS, self.RADIUS)
        p.setClipPath(path)
        p.fillPath(path, QColor(theme.PAPER))

        w, h = self.width(), self.height()
        g = QRadialGradient(QPointF(w * 0.88, h * 0.06), max(300.0, w * 0.42))
        g.setColorAt(0.0, QColor(127, 167, 159, 42))
        g.setColorAt(1.0, QColor(127, 167, 159, 0))
        p.fillRect(self.rect(), g)

        g2 = QRadialGradient(QPointF(w * 0.10, h * 1.04), max(320.0, w * 0.45))
        g2.setColorAt(0.0, QColor(38, 34, 48, 22))
        g2.setColorAt(1.0, QColor(38, 34, 48, 0))
        p.fillRect(self.rect(), g2)

        p.setClipping(False)
        center = QPointF(w * 0.94, h * 0.04)
        ring = QPen(QColor(201, 162, 75, 58))
        ring.setWidthF(1.2)
        p.setPen(ring)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(center, 96.0, 96.0)
        ring2 = QPen(QColor(201, 162, 75, 28))
        ring2.setWidthF(1.0)
        p.setPen(ring2)
        p.drawEllipse(center, 79.0, 79.0)
        p.end()


class Sidebar(QWidget):
    WIDTH = 212

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(self.WIDTH)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 18)
        layout.setSpacing(0)

        logo = DragArea()
        logo_box = QVBoxLayout(logo)
        logo_box.setContentsMargins(0, 30, 0, 18)
        logo_box.setSpacing(8)
        logo_box.addWidget(Avatar(92, radius=18), alignment=Qt.AlignmentFlag.AlignHCenter)

        name = QLabel(APP_NAME)
        name.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        name.setStyleSheet(
            f'font-family: "KaiTi","STKaiti","SimSun"; font-size: 23px; '
            f"color: #F1E7D2; background: transparent;"
        )
        logo_box.addWidget(name)

        sub = QLabel("离恨烟 · 小工具集")
        sub.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        sub.setStyleSheet(
            f"font-size: 10px; color: {theme.GOLD}; letter-spacing: 1px; background: transparent;"
        )
        logo_box.addWidget(sub)
        layout.addWidget(logo)

        divider = QFrame()
        divider.setFixedHeight(1)
        divider.setStyleSheet("background: rgba(201, 162, 75, 0.35); border: none;")
        line_wrap = QWidget()
        lw = QHBoxLayout(line_wrap)
        lw.setContentsMargins(28, 0, 28, 0)
        lw.addWidget(divider)
        layout.addWidget(line_wrap)

        self.nav_layout = QVBoxLayout()
        self.nav_layout.setContentsMargins(0, 14, 0, 0)
        self.nav_layout.setSpacing(6)
        layout.addLayout(self.nav_layout)
        layout.addStretch(1)

        quote = QLabel("❀  离恨无泪 · 烟笛无情")
        quote.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        quote.setStyleSheet(
            f'font-family: "KaiTi","STKaiti","SimSun"; font-size: 11px; '
            f"color: #6E6759; background: transparent;"
        )
        layout.addWidget(quote)

        version = QLabel("huaiyue · v0.1")
        version.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        version.setStyleSheet("font-size: 9px; color: #575249; background: transparent;")
        version.setContentsMargins(0, 4, 0, 0)
        layout.addWidget(version)

    def add_nav(self, text: str) -> QPushButton:
        btn = QPushButton(text)
        btn.setObjectName("navBtn")
        btn.setCheckable(True)
        btn.setFixedHeight(48)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.nav_layout.addWidget(btn)
        return btn

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = float(self.width()), float(self.height())
        r = Frame.RADIUS
        path = QPainterPath()
        path.moveTo(w, 0)
        path.lineTo(r, 0)
        path.quadTo(0, 0, 0, r)
        path.lineTo(0, h - r)
        path.quadTo(0, h, r, h)
        path.lineTo(w, h)
        path.closeSubpath()
        grad = QLinearGradient(0, 0, 0, h)
        grad.setColorAt(0.0, QColor(theme.SIDEBAR_A))
        grad.setColorAt(1.0, QColor(theme.SIDEBAR_B))
        p.fillPath(path, grad)
        pen = QPen(QColor(201, 162, 75, 46))
        pen.setWidthF(1.0)
        p.setPen(pen)
        p.drawLine(QPointF(w - 0.5, 16.0), QPointF(w - 0.5, h - 16.0))
        p.end()


class TitleBar(DragArea):
    def __init__(self, window: QWidget):
        super().__init__()
        self.setFixedHeight(56)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(30, 0, 16, 0)
        layout.setSpacing(6)

        self.crumb = QLabel()
        self.crumb.setStyleSheet(
            f"font-size: 11px; color: #A08F6F; letter-spacing: 1px; background: transparent;"
        )
        layout.addWidget(self.crumb)
        layout.addStretch(1)

        min_btn = QPushButton("—")
        min_btn.setObjectName("winBtn")
        min_btn.setFixedSize(34, 30)
        min_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        min_btn.clicked.connect(window.showMinimized)
        layout.addWidget(min_btn)

        close_btn = QPushButton("✕")
        close_btn.setObjectName("winBtnClose")
        close_btn.setFixedSize(34, 30)
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.clicked.connect(window.close)
        layout.addWidget(close_btn)

    def set_crumb(self, text: str) -> None:
        self.crumb.setText(text)


class ExitPrompt(QDialog):
    TRAY = 1
    QUIT = 2

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setModal(True)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 24, 24, 24)

        card = QFrame()
        card.setObjectName("popupCard")
        shadow = QGraphicsDropShadowEffect(card)
        shadow.setBlurRadius(36)
        shadow.setOffset(0, 8)
        shadow.setColor(QColor(24, 20, 30, 140))
        card.setGraphicsEffect(shadow)
        outer.addWidget(card)

        box = QVBoxLayout(card)
        box.setContentsMargins(24, 20, 24, 16)
        box.setSpacing(12)

        head = QHBoxLayout()
        head.setSpacing(14)
        head.addWidget(Avatar(52, radius=12), alignment=Qt.AlignmentFlag.AlignTop)

        head_col = QVBoxLayout()
        head_col.setSpacing(4)
        title = QLabel("要离开了吗？")
        title.setStyleSheet(
            f'font-family: "KaiTi","STKaiti","SimSun"; font-size: 21px; '
            f"color: {theme.INK}; background: transparent;"
        )
        head_col.addWidget(title)
        sub = QLabel("阿离还替你看着时辰呢")
        sub.setStyleSheet(
            f"font-size: 11px; color: {theme.MUTED}; background: transparent;"
        )
        head_col.addWidget(sub)
        head.addLayout(head_col, 1)
        box.addLayout(head)

        text = QLabel("退出应用会停止全部提醒；缩到托盘后，提醒照常送达。")
        text.setWordWrap(True)
        text.setStyleSheet(
            f"font-size: 13px; color: {theme.INK_SOFT}; background: transparent;"
        )
        box.addWidget(text)

        buttons = QHBoxLayout()
        buttons.setSpacing(10)
        buttons.addStretch(1)
        quit_btn = QPushButton("退出应用")
        quit_btn.setObjectName("ghost")
        quit_btn.setFixedHeight(38)
        quit_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        quit_btn.clicked.connect(lambda: self.done(self.QUIT))
        buttons.addWidget(quit_btn)

        tray_btn = QPushButton("最小化到托盘")
        tray_btn.setObjectName("primary")
        tray_btn.setFixedHeight(38)
        tray_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        tray_btn.clicked.connect(lambda: self.done(self.TRAY))
        buttons.addWidget(tray_btn)
        box.addLayout(buttons)

        hint = QLabel("按 Esc 留下")
        hint.setStyleSheet(
            f"font-size: 10px; color: #B8AE9B; background: transparent;"
        )
        box.addWidget(hint, alignment=Qt.AlignmentFlag.AlignRight)

        self.setMinimumWidth(505)
        self.adjustSize()
        geo = parent.frameGeometry()
        self.move(
            geo.center().x() - self.width() // 2,
            geo.center().y() - self.height() // 2,
        )

    @classmethod
    def ask(cls, parent: QWidget) -> int:
        return cls(parent).exec()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton and hasattr(self, "_drag_pos"):
            self.move(event.globalPosition().toPoint() - self._drag_pos)
        super().mouseMoveEvent(event)


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowTitle(APP_NAME)
        self.resize(1020, 700)
        self.setMinimumSize(900, 640)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 16, 20, 22)

        frame = Frame()
        shadow = QGraphicsDropShadowEffect(frame)
        shadow.setBlurRadius(38)
        shadow.setOffset(0, 8)
        shadow.setColor(QColor(24, 20, 30, 110))
        frame.setGraphicsEffect(shadow)
        outer.addWidget(frame)

        body = QHBoxLayout(frame)
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        self.sidebar = Sidebar()
        body.addWidget(self.sidebar)

        right = QWidget()
        right_box = QVBoxLayout(right)
        right_box.setContentsMargins(0, 0, 0, 0)
        right_box.setSpacing(0)

        self.title_bar = TitleBar(self)
        right_box.addWidget(self.title_bar)

        self.stack = QStackedWidget()
        right_box.addWidget(self.stack, 1)
        body.addWidget(right, 1)

        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        self.store = ReminderStore()
        self._crubs: list[str] = []

        work_page = ReminderPage(self.store, self)
        self.add_page("工 作", "工 作 · 定时提醒", work_page)

        self._really_quit = False
        self._tray_hinted = False
        self._setup_tray()

    def _setup_tray(self) -> None:
        self.tray: QSystemTrayIcon | None = None
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(QIcon(str(theme.APP_ICON)), self)
        self.tray.setToolTip("怀月小筑 · 提醒照常送达")
        menu = QMenu()
        open_action = menu.addAction("打开主界面")
        open_action.triggered.connect(self._restore_from_tray)
        menu.addSeparator()
        quit_action = menu.addAction("退出应用")
        quit_action.triggered.connect(self._quit_app)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._tray_activated)
        self.tray.show()

    def _tray_activated(self, reason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self._restore_from_tray()

    def _restore_from_tray(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def _quit_app(self) -> None:
        self._really_quit = True
        self.close()
        app = QApplication.instance()
        if app is not None:
            app.quit()

    def add_page(self, nav_text: str, crumb: str, widget: QWidget) -> None:
        index = self.stack.count()
        btn = self.sidebar.add_nav(nav_text)
        self.nav_group.addButton(btn, index)
        self.stack.addWidget(widget)
        self._crubs.append(crumb)

        def go(checked: bool, i=index):
            if checked:
                self.stack.setCurrentIndex(i)
                self.title_bar.set_crumb(self._crubs[i])

        btn.toggled.connect(go)
        if index == 0:
            btn.setChecked(True)
            self.title_bar.set_crumb(crumb)

    def closeEvent(self, event):
        if not self._really_quit and self.tray is not None:
            choice = ExitPrompt.ask(self)
            if choice == ExitPrompt.TRAY:
                event.ignore()
                self.hide()
                if not self._tray_hinted:
                    self._tray_hinted = True
                    self.tray.showMessage(
                        "怀月小筑",
                        "已缩到托盘，提醒照常送达。双击图标可唤回。",
                        QSystemTrayIcon.MessageIcon.Information,
                        4000,
                    )
                return
            if choice != ExitPrompt.QUIT:
                event.ignore()
                return
            self._really_quit = True
        page = self.stack.widget(0)
        if isinstance(page, ReminderPage):
            page.close_popup()
        if self.tray is not None:
            self.tray.hide()
        super().closeEvent(event)

    def _resize_hit(self, lparam: int) -> int:
        if self.isMaximized() or self.isFullScreen():
            return 0
        x = wintypes.SHORT(lparam & 0xFFFF).value
        y = wintypes.SHORT((lparam >> 16) & 0xFFFF).value
        rect = _WINRECT()
        if not ctypes.windll.user32.GetWindowRect(int(self.winId()), ctypes.byref(rect)):
            return 0
        border = 7
        left = x < rect.left + border
        right = x >= rect.right - border
        top = y < rect.top + border
        bottom = y >= rect.bottom - border
        if top and left:
            return HIT_CODES["topleft"]
        if top and right:
            return HIT_CODES["topright"]
        if bottom and left:
            return HIT_CODES["bottomleft"]
        if bottom and right:
            return HIT_CODES["bottomright"]
        if left:
            return HIT_CODES["left"]
        if right:
            return HIT_CODES["right"]
        if top:
            return HIT_CODES["top"]
        if bottom:
            return HIT_CODES["bottom"]
        return 0

    def nativeEvent(self, event_type, message):
        if sys.platform == "win32" and event_type == b"windows_generic_MSG":
            msg = wintypes.MSG.from_address(int(message))
            if msg.message == WM_NCHITTEST:
                code = self._resize_hit(int(msg.lParam))
                if code:
                    return True, code
        return super().nativeEvent(event_type, message)
