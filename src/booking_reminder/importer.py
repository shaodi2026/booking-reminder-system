"""CSV import for bookings.

Expected header (column order may vary; extra columns are ignored)::

    booking_id,customer_id,customer_name,service,start,end,resource_id,
    created_at,history_no_shows,status,channel

Required columns: booking_id, customer_id, customer_name, service,
start, end, resource_id, created_at.
Optional columns: history_no_shows (default 0), status (default
pending), channel (default sms).

Datetimes use ISO 8601, e.g. ``2026-12-12T10:00:00``.
"""

from __future__ import annotations

import csv
import io
from datetime import datetime
from pathlib import Path

from .models import Booking
from .state import BookingStatus

REQUIRED_COLUMNS = (
    "booking_id",
    "customer_id",
    "customer_name",
    "service",
    "start",
    "end",
    "resource_id",
    "created_at",
)


class ImportError_(ValueError):
    """CSV import failure carrying the offending row number."""

    def __init__(self, message: str, row: int | None = None) -> None:
        self.row = row
        prefix = f"row {row}: " if row is not None else ""
        super().__init__(prefix + message)


def _parse_datetime(value: str, column: str, row: int) -> datetime:
    try:
        return datetime.fromisoformat(value.strip())
    except ValueError as exc:
        raise ImportError_(
            f"invalid datetime in column {column}: {value!r}", row=row
        ) from exc


def parse_csv_text(csv_text: str) -> list[Booking]:
    """Parse CSV text into bookings, sorted by (start, booking_id)."""
    reader = csv.DictReader(io.StringIO(csv_text))
    if reader.fieldnames is None:
        raise ImportError_("empty CSV: missing header row")
    header = [name.strip() for name in reader.fieldnames if name]
    missing = [c for c in REQUIRED_COLUMNS if c not in header]
    if missing:
        raise ImportError_(f"missing required columns: {', '.join(missing)}")

    bookings: list[Booking] = []
    seen_ids: set[str] = set()
    for index, raw in enumerate(reader):
        row_number = index + 2  # header is row 1
        row = {
            (key.strip() if key else key): (value.strip() if value else "")
            for key, value in raw.items()
            if key
        }
        if not any(row.values()):
            continue  # skip blank lines
        for column in REQUIRED_COLUMNS:
            if not row.get(column):
                raise ImportError_(
                    f"missing value in column {column}", row=row_number
                )
        booking_id = row["booking_id"]
        if booking_id in seen_ids:
            raise ImportError_(
                f"duplicate booking_id: {booking_id}", row=row_number
            )
        seen_ids.add(booking_id)

        history_raw = row.get("history_no_shows") or "0"
        try:
            history_no_shows = int(history_raw)
        except ValueError as exc:
            raise ImportError_(
                f"invalid history_no_shows: {history_raw!r}", row=row_number
            ) from exc

        status_raw = row.get("status") or BookingStatus.PENDING.value
        try:
            status = BookingStatus.from_value(status_raw)
        except ValueError as exc:
            raise ImportError_(str(exc), row=row_number) from exc

        try:
            booking = Booking(
                booking_id=booking_id,
                customer_id=row["customer_id"],
                customer_name=row["customer_name"],
                service=row["service"],
                start=_parse_datetime(row["start"], "start", row_number),
                end=_parse_datetime(row["end"], "end", row_number),
                resource_id=row["resource_id"],
                created_at=_parse_datetime(
                    row["created_at"], "created_at", row_number
                ),
                history_no_shows=history_no_shows,
                status=status,
                channel=row.get("channel") or "sms",
            )
        except ImportError_:
            raise
        except ValueError as exc:
            raise ImportError_(str(exc), row=row_number) from exc
        bookings.append(booking)

    bookings.sort(key=lambda b: (b.start, b.booking_id))
    return bookings


def import_csv_file(path: str | Path) -> list[Booking]:
    """Read a CSV file (UTF-8, BOM tolerated) and parse it."""
    text = Path(path).read_text(encoding="utf-8-sig")
    return parse_csv_text(text)
