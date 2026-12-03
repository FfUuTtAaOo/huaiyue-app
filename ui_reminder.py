from datetime import datetime, timedelta

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, Qt, QTime, QTimer, Signal
from PySide6.QtGui import QColor, QCursor, QGuiApplication, QPainter, QPen
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

import theme
from reminders import Reminder, ReminderStore
from ui_widgets import Avatar

WEEKDAYS = "一二三四五六日"


def gap_text(due: datetime, now: datetime) -> str:
    secs = int((due - now).total_seconds())
    if secs <= 0:
        return "即将提醒"
    days, rem = divmod(secs, 86400)
    hours, rem = divmod(rem, 3600)
    mins = rem // 60
    if days:
        return f"还有 {days} 天 {hours} 小时"
    if hours:
        return f"还有 {hours} 小时 {mins} 分"
    if mins:
        return f"还有 {mins} 分 {rem % 60} 秒"
    return f"还有 {secs} 秒"


def day_text(due: datetime, now: datetime) -> str:
    if due.date() == now.date():
        return "今天"
    if due.date() == now.date() + timedelta(days=1):
        return "明天"
    return due.strftime("%m-%d")


def chip(text: str, color: str) -> QLabel:
    lab = QLabel(text)
    lab.setStyleSheet(
        f"border: 1px solid {color}; color: {color}; border-radius: 8px; "
        f"padding: 1px 8px; font-size: 10px; background: transparent;"
    )
    return lab


class ReminderCard(QFrame):
    removed = Signal(str)

    def __init__(self, reminder: Reminder, parent=None):
        super().__init__(parent)
        self.reminder = reminder
        self.setObjectName("card")
        self.setFixedHeight(88)

        root = QHBoxLayout(self)
        root.setContentsMargins(18, 12, 10, 12)
        root.setSpacing(14)

        time_col = QVBoxLayout()
        time_col.setSpacing(0)
        time_label = QLabel(f"{reminder.hh:02d}:{reminder.mm:02d}")
        time_label.setStyleSheet(
            f'font-family: "KaiTi","STKaiti","SimSun"; font-size: 26px; '
            f"color: {theme.INK}; background: transparent;"
        )
        time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        time_col.addWidget(time_label)
        time_col.addStretch(1)
        wrap_time = QWidget()
        wrap_time.setFixedWidth(78)
        wrap_time.setLayout(time_col)
        root.addWidget(wrap_time)

        text_col = QVBoxLayout()
        text_col.setSpacing(6)
        text_label = QLabel(reminder.text)
        text_label.setStyleSheet(
            f"font-size: 15px; color: {theme.INK}; background: transparent;"
        )
        text_label.setWordWrap(True)
        text_col.addWidget(text_label)

        sub_row = QHBoxLayout()
        sub_row.setSpacing(8)
        if reminder.daily:
            sub_row.addWidget(chip("每 日", theme.GOLD_DARK))
        else:
            sub_row.addWidget(chip("单 次", "#A9A090"))
        if reminder.snoozed:
            sub_row.addWidget(chip("已 稍 后", theme.JADE_DARK))
        self.date_label = QLabel()
        self.date_label.setStyleSheet(
            f"font-size: 11px; color: {theme.MUTED}; background: transparent;"
        )
        self.gap_label = QLabel()
        self.gap_label.setStyleSheet(
            f"font-size: 11px; color: {theme.JADE_DARK}; background: transparent;"
        )
        sub_row.addWidget(self.date_label)
        sub_row.addWidget(self.gap_label)
        sub_row.addStretch(1)
        text_col.addLayout(sub_row)
        root.addLayout(text_col, 1)

        del_btn = QPushButton("✕")
        del_btn.setObjectName("delBtn")
        del_btn.setFixedSize(28, 28)
        del_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        del_btn.setToolTip("删除这条提醒")
        del_btn.clicked.connect(lambda: self.removed.emit(self.reminder.id))
        root.addWidget(del_btn, alignment=Qt.AlignmentFlag.AlignTop)

        self.update_countdown(datetime.now())

    def update_countdown(self, now: datetime) -> None:
        due = self.reminder.next_due
        self.date_label.setText(f"{day_text(due, now)} {due.hour:02d}:{due.minute:02d} ·")
        self.gap_label.setText(gap_text(due, now))

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(QColor(theme.GOLD))
        pen.setWidthF(3.0)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        p.drawLine(1, 20, 1, self.height() - 20)
        p.end()


class ReminderPopup(QWidget):
    snoozed = Signal(int)
    acknowledged = Signal()
    closed = Signal()

    def __init__(self, reminder: Reminder, preview: bool = False):
        super().__init__(None)
        self.reminder = reminder
        self.preview = preview
        self._acted = False

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedWidth(560)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(26, 26, 26, 26)

        card = QFrame()
        card.setObjectName("popupCard")
        shadow = QGraphicsDropShadowEffect(card)
        shadow.setBlurRadius(42)
        shadow.setOffset(0, 10)
        shadow.setColor(QColor(24, 20, 30, 150))
        card.setGraphicsEffect(shadow)
        outer.addWidget(card)

        box = QVBoxLayout(card)
        box.setContentsMargins(26, 22, 26, 20)
        box.setSpacing(14)

        header = QHBoxLayout()
        header.setSpacing(16)
        header.addWidget(Avatar(76, radius=16), alignment=Qt.AlignmentFlag.AlignTop)

        head_col = QVBoxLayout()
        head_col.setSpacing(6)
        title_row = QHBoxLayout()
        title_row.setSpacing(10)
        title = QLabel("时 辰 已 到")
        title.setStyleSheet(
            f'font-family: "KaiTi","STKaiti","SimSun"; font-size: 25px; '
            f"color: {theme.INK}; background: transparent;"
        )
        title_row.addWidget(title)
        if preview:
            title_row.addWidget(chip("预 览", "#A9A090"))
        elif reminder.daily:
            title_row.addWidget(chip("每 日", theme.GOLD_DARK))
        else:
            title_row.addWidget(chip("单 次", "#A9A090"))
        title_row.addStretch(1)
        head_col.addLayout(title_row)

        sub = QLabel("离恨烟 · 提醒　—　笛声起，莫忘手中事")
        sub.setStyleSheet(
            f"font-size: 11px; color: {theme.MUTED}; background: transparent;"
        )
        head_col.addWidget(sub)
        head_col.addStretch(1)
        header.addLayout(head_col, 1)
        box.addLayout(header)

        message = QLabel(reminder.text)
        message.setWordWrap(True)
        message.setStyleSheet(
            f'font-size: 17px; color: {theme.INK}; background: transparent; '
            f'font-family: "Microsoft YaHei UI","Microsoft YaHei";'
        )
        box.addWidget(message)

        hint_text = (
            "明日此时还会再提醒你"
            if reminder.daily
            else "知晓后，此条提醒即结束"
        )
        if preview:
            hint_text = "这是一次预览，不会留下记录"
        hint = QLabel(hint_text)
        hint.setStyleSheet(
            f"font-size: 11px; color: {theme.MUTED}; background: transparent;"
        )
        box.addWidget(hint)

        divider = QFrame()
        divider.setFixedHeight(1)
        divider.setStyleSheet("background: rgba(201, 162, 75, 0.28); border: none;")
        box.addWidget(divider)

        buttons = QHBoxLayout()
        buttons.setSpacing(10)
        self.spin = QSpinBox()
        self.spin.setRange(1, 120)
        self.spin.setValue(5)
        self.spin.setSuffix(" 分钟")
        self.spin.setFixedSize(96, 40)
        self.spin.setToolTip("多久之后再提醒")
        buttons.addWidget(self.spin)

        snooze_btn = QPushButton("稍后提醒")
        snooze_btn.setObjectName("ghost")
        snooze_btn.setFixedHeight(40)
        snooze_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        snooze_btn.clicked.connect(self._do_snooze)
        buttons.addWidget(snooze_btn)
        buttons.addStretch(1)

        ack_btn = QPushButton("我 已 知 晓")
        ack_btn.setObjectName("primary")
        ack_btn.setFixedHeight(40)
        ack_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        ack_btn.clicked.connect(self._do_ack)
        buttons.addWidget(ack_btn)
        box.addLayout(buttons)

        self._center_on_screen()
        self._fade = QPropertyAnimation(self, b"windowOpacity", self)
        self._fade.setDuration(180)
        self._fade.setStartValue(0.0)
        self._fade.setEndValue(1.0)
        self._fade.setEasingCurve(QEasingCurve.Type.OutCubic)

    def _center_on_screen(self) -> None:
        screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        if screen is None:
            return
        geo = screen.availableGeometry()
        self.adjustSize()
        self.move(
            geo.center().x() - self.width() // 2,
            geo.center().y() - self.height() // 2,
        )

    def showEvent(self, event):
        super().showEvent(event)
        self.setWindowOpacity(0.0)
        self._fade.start()
        self.raise_()
        self.activateWindow()
        try:
            import winsound

            winsound.MessageBeep(winsound.MB_ICONASTERISK)
        except Exception:
            pass

    def _do_snooze(self) -> None:
        if self._acted:
            return
        self._acted = True
        minutes = self.spin.value()
        self.close()
        if self.preview:
            self.closed.emit()
        else:
            self.snoozed.emit(minutes)

    def _do_ack(self) -> None:
        if self._acted:
            return
        self._acted = True
        self.close()
        if self.preview:
            self.closed.emit()
        else:
            self.acknowledged.emit()

    def shutdown(self) -> None:
        self._acted = True
        self.close()

    def closeEvent(self, event):
        super().closeEvent(event)
        if not self._acted:
            self._acted = True
            if self.preview:
                self.closed.emit()
            else:
                self.snoozed.emit(self.spin.value())

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self._do_ack()
        elif event.key() == Qt.Key.Key_Escape:
            self._do_snooze()
        else:
            super().keyPressEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton and hasattr(self, "_drag_pos"):
            self.move(event.globalPosition().toPoint() - self._drag_pos)
        super().mouseMoveEvent(event)


class ReminderPage(QWidget):
    def __init__(self, store: ReminderStore, parent=None):
        super().__init__(parent)
        self.store = store
        self.popup: ReminderPopup | None = None
        self._cards: dict[str, ReminderCard] = {}

        page = QVBoxLayout(self)
        page.setContentsMargins(32, 6, 32, 22)
        page.setSpacing(14)

        title_row = QHBoxLayout()
        title = QLabel("定时提醒")
        title.setStyleSheet(
            f'font-family: "KaiTi","STKaiti","SimSun"; font-size: 30px; '
            f"color: {theme.INK}; background: transparent;"
        )
        title_row.addWidget(title)
        title_row.addStretch(1)
        today = datetime.now()
        date_label = QLabel(f"今日 · {today.month}月{today.day}日 周{WEEKDAYS[today.weekday()]}")
        date_label.setStyleSheet(
            f"font-size: 12px; color: {theme.MUTED}; background: transparent;"
        )
        title_row.addWidget(date_label, alignment=Qt.AlignmentFlag.AlignBottom)
        page.addLayout(title_row)

        desc = QLabel("设一个时辰，写下要做的事 —— 到点，桌面抬眸便见。")
        desc.setStyleSheet(
            f'font-family: "KaiTi","STKaiti","SimSun"; font-size: 13px; '
            f"color: {theme.MUTED}; background: transparent;"
        )
        page.addWidget(desc)

        form_card = QFrame()
        form_card.setObjectName("card")
        form = QHBoxLayout(form_card)
        form.setContentsMargins(16, 14, 16, 14)
        form.setSpacing(10)

        self.time_edit = QTimeEdit()
        self.time_edit.setDisplayFormat("HH:mm")
        self.time_edit.setButtonSymbols(QTimeEdit.ButtonSymbols.NoButtons)
        self.time_edit.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.time_edit.setFixedSize(104, 46)
        self.time_edit.setToolTip("点数字直接输入，或滚轮微调")
        default = datetime.now() + timedelta(minutes=10)
        self.time_edit.setTime(QTime(default.hour, default.minute))
        form.addWidget(self.time_edit)

        self.text_edit = QLineEdit()
        self.text_edit.setPlaceholderText("要做的事，例如：喝水、打卡、收邮件……")
        self.text_edit.setFixedHeight(44)
        self.text_edit.returnPressed.connect(self._add_clicked)
        form.addWidget(self.text_edit, 1)

        self.daily_cb = QCheckBox("每天重复")
        form.addWidget(self.daily_cb)

        preview_btn = QPushButton("弹窗预览")
        preview_btn.setObjectName("ghost")
        preview_btn.setFixedHeight(44)
        preview_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        preview_btn.clicked.connect(self._preview)
        form.addWidget(preview_btn)

        self.add_btn = QPushButton("添 加")
        self.add_btn.setObjectName("primary")
        self.add_btn.setFixedHeight(44)
        self.add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_btn.clicked.connect(self._add_clicked)
        form.addWidget(self.add_btn)

        page.addWidget(form_card)

        list_head = QHBoxLayout()
        list_head.setSpacing(10)
        list_title = QLabel("提 醒 清 单")
        list_title.setStyleSheet(
            f"font-size: 11px; color: {theme.GOLD_DARK}; background: transparent;"
        )
        list_head.addWidget(list_title)
        self.count_label = QLabel()
        self.count_label.setStyleSheet(
            f"font-size: 11px; color: {theme.MUTED}; background: transparent;"
        )
        list_head.addWidget(self.count_label)
        list_head.addStretch(1)
        page.addLayout(list_head)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.list_host = QWidget()
        self.list_layout = QVBoxLayout(self.list_host)
        self.list_layout.setContentsMargins(0, 0, 6, 0)
        self.list_layout.setSpacing(10)
        self.scroll.setWidget(self.list_host)
        page.addWidget(self.scroll, 1)

        self.timer = QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self._tick)
        self.timer.start()

        self.rebuild()

    # ---------- list ----------

    def rebuild(self) -> None:
        while self.list_layout.count():
            item = self.list_layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.hide()
                w.setParent(None)
                w.deleteLater()

        self._cards = {}
        items = self.store.items
        self.count_label.setText(f"共 {len(items)} 条" if items else "")

        if not items:
            empty = QWidget()
            box = QVBoxLayout(empty)
            box.setContentsMargins(0, 64, 0, 0)
            box.setSpacing(8)
            line1 = QLabel("江湖无事，暂无提醒。")
            line1.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            line1.setStyleSheet(
                f'font-family: "KaiTi","STKaiti","SimSun"; font-size: 17px; '
                f"color: {theme.MUTED}; background: transparent;"
            )
            line2 = QLabel("— 在上方添一条吧 —")
            line2.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            line2.setStyleSheet(
                f"font-size: 11px; color: #B8AE9B; background: transparent;"
            )
            box.addWidget(line1)
            box.addWidget(line2)
            self.list_layout.addWidget(empty)
            self.list_layout.addStretch(1)
            return

        now = datetime.now()
        for r in items:
            card = ReminderCard(r)
            card.removed.connect(self._delete)
            card.update_countdown(now)
            self._cards[r.id] = card
            self.list_layout.addWidget(card)
        self.list_layout.addStretch(1)

    def _delete(self, rid: str) -> None:
        self.store.remove(rid)
        self.rebuild()

    # ---------- actions ----------

    def _add_clicked(self) -> None:
        t = self.time_edit.time()
        r = self.store.add(self.text_edit.text(), t.hour(), t.minute(), self.daily_cb.isChecked())
        self.text_edit.clear()
        self.rebuild()
        self.add_btn.setText("已添加 ✓")
        QTimer.singleShot(900, lambda: self.add_btn.setText("添 加"))
        self._flash_card(r.id)

    def _flash_card(self, rid: str) -> None:
        card = self._cards.get(rid)
        if card is None:
            return
        card.setStyleSheet(
            f"QFrame#card {{ background: {theme.PAPER_HI}; border: 1px solid {theme.GOLD}; "
            f"border-radius: 12px; }}"
        )
        QTimer.singleShot(1200, lambda: card.setStyleSheet(""))

    def _preview(self) -> None:
        if self.popup is not None:
            return
        now = datetime.now()
        fake = Reminder(
            id="__preview__",
            text="出来走走，看看月色。",
            hh=now.hour,
            mm=now.minute,
            daily=False,
            next_due=now,
        )
        self._open_popup(fake, preview=True)

    def _open_popup(self, r: Reminder, preview: bool = False) -> None:
        self.popup = ReminderPopup(r, preview=preview)
        if preview:
            self.popup.closed.connect(self._popup_done)
        else:
            self.popup.snoozed.connect(lambda minutes, rid=r.id: self._snooze(rid, minutes))
            self.popup.acknowledged.connect(lambda rid=r.id: self._ack(rid))
        self.popup.show()

    def _popup_done(self) -> None:
        self.popup = None

    def _snooze(self, rid: str, minutes: int) -> None:
        self.store.snooze(rid, minutes)
        self.popup = None
        self.rebuild()

    def _ack(self, rid: str) -> None:
        self.store.acknowledge(rid)
        self.popup = None
        self.rebuild()

    # ---------- tick ----------

    def _tick(self) -> None:
        now = datetime.now()
        for card in self._cards.values():
            card.update_countdown(now)
        if self.popup is not None:
            return
        due = self.store.due(now)
        if due:
            self._open_popup(due[0])

    def close_popup(self) -> None:
        if self.popup is not None:
            self.popup.shutdown()
            self.popup = None
