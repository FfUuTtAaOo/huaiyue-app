import sys
from pathlib import Path

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap, QPolygonF


def _assets_dir() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / "assets"
    return Path(__file__).resolve().parent / "assets"


ASSETS = _assets_dir()
ICONS = ASSETS / "icons"
CHARACTER = ASSETS / "character.png"
APP_ICON = (ASSETS / "app.ico") if (ASSETS / "app.ico").exists() else CHARACTER

# 墨染江湖 · 离恨烟：宣纸、墨、烫金、胭脂红、天水碧
INK = "#262230"
INK_SOFT = "#454050"
PAPER = "#F6F0E3"
PAPER_HI = "#FCF8EE"
LINE = "#E1D5BA"
GOLD = "#C9A24B"
GOLD_DARK = "#A8853C"
ROUGE = "#9D2933"
ROUGE_HI = "#B23B48"
ROUGE_DARK = "#7C1F28"
JADE = "#7FA79F"
JADE_DARK = "#5F887F"
MUTED = "#8B8272"
SIDEBAR_A = "#272331"
SIDEBAR_B = "#1E1B24"
SIDEBAR_TX = "#B7AF9F"


def ensure_icons() -> None:
    ICONS.mkdir(parents=True, exist_ok=True)
    for name, up in (("arrow_up.png", True), ("arrow_down.png", False)):
        path = ICONS / name
        if path.exists():
            continue
        pm = QPixmap(20, 12)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(QColor(GOLD_DARK))
        pen.setWidthF(2.0)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        if up:
            p.drawPolyline(QPolygonF([QPointF(3, 9), QPointF(10, 3), QPointF(17, 9)]))
        else:
            p.drawPolyline(QPolygonF([QPointF(3, 3), QPointF(10, 9), QPointF(17, 3)]))
        p.end()
        pm.save(str(path))

    check = ICONS / "check.png"
    if not check.exists():
        pm = QPixmap(20, 16)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(QColor("#FBF3E4"))
        pen.setWidthF(2.6)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.drawPolyline(QPolygonF([QPointF(3, 8), QPointF(8, 13), QPointF(17, 3)]))
        p.end()
        pm.save(str(check))


def _url(path: Path) -> str:
    return path.resolve().as_posix()


def build_qss() -> str:
    arrow_up = _url(ICONS / "arrow_up.png")
    arrow_down = _url(ICONS / "arrow_down.png")
    check = _url(ICONS / "check.png")
    return f"""
    QWidget {{
        font-family: "Microsoft YaHei UI", "Microsoft YaHei", "Segoe UI";
        font-size: 13px;
        color: {INK_SOFT};
    }}
    QLabel {{ background: transparent; }}
    QFrame#card {{ background: {PAPER_HI}; border: 1px solid {LINE}; border-radius: 12px; }}
    QFrame#popupCard {{ background: {PAPER_HI}; border: 1px solid {GOLD}; border-radius: 18px; }}
    QFrame#divider {{ background: rgba(201, 162, 75, 0.35); border: none; }}

    QLineEdit, QTimeEdit, QSpinBox {{
        background: #FFFDF6;
        border: 1px solid #DCCFB2;
        border-radius: 9px;
        padding: 6px 10px;
        color: {INK};
        selection-background-color: {ROUGE};
        selection-color: #FFF8EA;
    }}
    QLineEdit:focus, QTimeEdit:focus, QSpinBox:focus {{ border: 1px solid {GOLD}; }}
    QTimeEdit {{
        font-family: "KaiTi", "STKaiti", "SimSun";
        font-size: 24px;
        padding: 1px 6px;
        color: {INK};
    }}
    QTimeEdit::up-button, QTimeEdit::down-button {{ width: 0px; border: none; }}
    QTimeEdit::up-arrow, QTimeEdit::down-arrow {{ width: 0px; height: 0px; image: none; }}
    QSpinBox {{ font-size: 14px; padding-right: 24px; }}
    QSpinBox::up-button {{
        subcontrol-origin: border; subcontrol-position: top right; width: 20px;
        border-left: 1px solid #E3D7BC; border-top-right-radius: 9px; background: transparent;
    }}
    QSpinBox::down-button {{
        subcontrol-origin: border; subcontrol-position: bottom right; width: 20px;
        border-left: 1px solid #E3D7BC; border-bottom-right-radius: 9px; background: transparent;
    }}
    QSpinBox::up-button:hover, QSpinBox::down-button:hover {{ background: #F2E9D5; }}
    QSpinBox::up-arrow {{ image: url("{arrow_up}"); width: 10px; height: 6px; }}
    QSpinBox::down-arrow {{ image: url("{arrow_down}"); width: 10px; height: 6px; }}

    QCheckBox {{ color: {INK_SOFT}; font-size: 13px; spacing: 8px; background: transparent; }}
    QCheckBox::indicator {{
        width: 18px; height: 18px; border: 1px solid #C2B48F; border-radius: 5px;
        background: #FFFDF6;
    }}
    QCheckBox::indicator:hover {{ border-color: {GOLD}; }}
    QCheckBox::indicator:checked {{ background: {ROUGE}; border-color: {ROUGE}; image: url("{check}"); }}

    QPushButton {{ outline: none; }}
    QPushButton#primary {{
        background: {ROUGE}; color: #FAF1E0; border: none; border-radius: 9px;
        padding: 0px 24px; font-size: 14px;
    }}
    QPushButton#primary:hover {{ background: {ROUGE_HI}; }}
    QPushButton#primary:pressed {{ background: {ROUGE_DARK}; }}
    QPushButton#ghost {{
        background: transparent; color: #6E6455; border: 1px solid #CDBF9F;
        border-radius: 9px; padding: 0px 16px; font-size: 13px;
    }}
    QPushButton#ghost:hover {{ color: {GOLD_DARK}; border-color: {GOLD}; }}
    QPushButton#navBtn {{
        background: transparent; color: {SIDEBAR_TX}; border: none;
        border-left: 3px solid transparent; text-align: left;
        padding: 0px 26px; font-size: 15px;
    }}
    QPushButton#navBtn:hover {{ color: #EDE4CE; background: rgba(255, 255, 255, 0.045); }}
    QPushButton#navBtn:checked {{
        color: #F5ECD6; background: rgba(255, 255, 255, 0.06);
        border-left: 3px solid {GOLD};
    }}
    QPushButton#winBtn {{ background: transparent; color: #7A7162; border: none; border-radius: 8px; font-size: 14px; }}
    QPushButton#winBtn:hover {{ background: rgba(38, 34, 43, 0.09); }}
    QPushButton#winBtnClose {{ background: transparent; color: #7A7162; border: none; border-radius: 8px; font-size: 14px; }}
    QPushButton#winBtnClose:hover {{ background: {ROUGE}; color: #FFF6EC; }}
    QPushButton#delBtn {{ background: transparent; color: #B4AA96; border: none; font-size: 15px; padding: 2px 6px; }}
    QPushButton#delBtn:hover {{ color: {ROUGE}; }}

    QScrollArea {{ border: none; background: transparent; }}
    QScrollArea > QWidget#qt_scrollarea_viewport,
    QScrollArea > QWidget > QWidget {{ background: transparent; }}
    QScrollBar:vertical {{ background: transparent; width: 8px; margin: 2px 0; }}
    QScrollBar::handle:vertical {{ background: #DAD0B6; border-radius: 4px; min-height: 32px; }}
    QScrollBar::handle:vertical:hover {{ background: {GOLD}; }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0px; }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}

    QToolTip {{
        background: {INK}; color: #F2E9D5; border: 1px solid {GOLD};
        padding: 4px 8px; border-radius: 6px;
    }}
    QMenu {{
        background: {PAPER_HI}; border: 1px solid {GOLD}; padding: 6px;
    }}
    QMenu::item {{
        padding: 6px 26px 6px 18px; border-radius: 6px;
        color: {INK_SOFT}; background: transparent;
    }}
    QMenu::item:selected {{ background: rgba(157, 41, 51, 0.12); color: {ROUGE}; }}
    QMenu::separator {{ height: 1px; background: rgba(201, 162, 75, 0.30); margin: 4px 8px; }}
    """
