import json
import sys
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

BASE_DIR = (
    Path(sys.executable).resolve().parent
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parent
)
DATA_FILE = BASE_DIR / "reminders.json"


def next_occurrence(hh: int, mm: int, after: datetime) -> datetime:
    t = after.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if t <= after:
        t += timedelta(days=1)
    return t


@dataclass
class Reminder:
    id: str
    text: str
    hh: int
    mm: int
    daily: bool
    next_due: datetime
    snoozed: bool = False

    def to_json(self) -> dict:
        return {
            "id": self.id,
            "text": self.text,
            "hh": self.hh,
            "mm": self.mm,
            "daily": self.daily,
            "next_due": self.next_due.isoformat(),
            "snoozed": self.snoozed,
        }

    @classmethod
    def from_json(cls, d: dict) -> "Reminder":
        return cls(
            id=str(d["id"]),
            text=str(d["text"]),
            hh=int(d["hh"]),
            mm=int(d["mm"]),
            daily=bool(d["daily"]),
            next_due=datetime.fromisoformat(d["next_due"]),
            snoozed=bool(d.get("snoozed", False)),
        )


class ReminderStore:
    def __init__(self, path: Path = DATA_FILE):
        self.path = path
        self.items: list[Reminder] = []
        self.load()

    def load(self) -> None:
        if not self.path.exists():
            return
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        items = []
        for d in raw if isinstance(raw, list) else []:
            try:
                items.append(Reminder.from_json(d))
            except (KeyError, TypeError, ValueError):
                continue
        self.items = sorted(items, key=lambda r: r.next_due)

    def save(self) -> None:
        payload = [r.to_json() for r in self.items]
        try:
            self.path.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        except OSError:
            pass

    def get(self, rid: str) -> Reminder | None:
        return next((r for r in self.items if r.id == rid), None)

    def add(self, text: str, hh: int, mm: int, daily: bool, now: datetime | None = None) -> Reminder:
        now = now or datetime.now()
        r = Reminder(
            id=uuid.uuid4().hex[:8],
            text=text.strip() or "到点啦，记得手头的事",
            hh=hh,
            mm=mm,
            daily=daily,
            next_due=next_occurrence(hh, mm, now),
        )
        self.items.append(r)
        self._sort()
        self.save()
        return r

    def remove(self, rid: str) -> None:
        self.items = [r for r in self.items if r.id != rid]
        self.save()

    def due(self, now: datetime) -> list[Reminder]:
        return sorted(
            (r for r in self.items if r.next_due <= now), key=lambda r: r.next_due
        )

    def snooze(self, rid: str, minutes: int, now: datetime | None = None) -> None:
        now = now or datetime.now()
        r = self.get(rid)
        if r is None:
            return
        r.next_due = now + timedelta(minutes=max(1, minutes))
        r.snoozed = True
        self._sort()
        self.save()

    def acknowledge(self, rid: str, now: datetime | None = None) -> None:
        now = now or datetime.now()
        r = self.get(rid)
        if r is None:
            return
        if r.daily:
            r.next_due = next_occurrence(r.hh, r.mm, now)
            r.snoozed = False
            self._sort()
            self.save()
        else:
            self.remove(rid)

    def _sort(self) -> None:
        self.items.sort(key=lambda r: r.next_due)
