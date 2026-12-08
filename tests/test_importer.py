import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from booking_reminder.importer import ImportError_, import_csv_file, parse_csv_text
from booking_reminder.state import BookingStatus

HEADER = (
    "booking_id,customer_id,customer_name,service,start,end,resource_id,"
    "created_at,history_no_shows,status,channel"
)


def row(**overrides):
    values = {
        "booking_id": "B1",
        "customer_id": "C1",
        "customer_name": "张三",
        "service": "洗牙",
        "start": "2026-12-10T10:00:00",
        "end": "2026-12-10T10:30:00",
        "resource_id": "room-a",
        "created_at": "2026-12-05T09:00:00",
        "history_no_shows": "1",
        "status": "confirmed",
        "channel": "wechat",
    }
    values.update(overrides)
    columns = HEADER.split(",")
    return ",".join(values[c] for c in columns)


class TestImporter(unittest.TestCase):
    def test_parse_valid_csv(self):
        bookings = parse_csv_text(HEADER + "\n" + row() + "\n")
        self.assertEqual(len(bookings), 1)
        booking = bookings[0]
        self.assertEqual(booking.booking_id, "B1")
        self.assertEqual(booking.start, datetime(2026, 12, 10, 10, 0))
        self.assertEqual(booking.history_no_shows, 1)
        self.assertEqual(booking.status, BookingStatus.CONFIRMED)
        self.assertEqual(booking.channel, "wechat")
        self.assertEqual(booking.duration_minutes, 30)

    def test_defaults_for_optional_columns(self):
        header = (
            "booking_id,customer_id,customer_name,service,start,end,"
            "resource_id,created_at"
        )
        text = header + "\nB9,C9,王五,复查,2026-12-11T09:00:00,2026-12-11T09:30:00,room-b,2026-12-08T09:00:00\n"
        bookings = parse_csv_text(text)
        self.assertEqual(bookings[0].history_no_shows, 0)
        self.assertEqual(bookings[0].status, BookingStatus.PENDING)
        self.assertEqual(bookings[0].channel, "sms")

    def test_sorted_by_start_then_id(self):
        text = "\n".join(
            [
                HEADER,
                row(booking_id="B2", start="2026-12-10T11:00:00", end="2026-12-10T11:30:00"),
                row(booking_id="B1"),
            ]
        )
        bookings = parse_csv_text(text)
        self.assertEqual([b.booking_id for b in bookings], ["B1", "B2"])

    def test_missing_column_rejected(self):
        with self.assertRaises(ImportError_):
            parse_csv_text("booking_id,customer_id\nB1,C1\n")

    def test_duplicate_id_rejected_with_row(self):
        text = "\n".join([HEADER, row(), row()])
        with self.assertRaises(ImportError_) as ctx:
            parse_csv_text(text)
        self.assertEqual(ctx.exception.row, 3)

    def test_bad_datetime_rejected(self):
        with self.assertRaises(ImportError_):
            parse_csv_text(HEADER + "\n" + row(start="not-a-date"))

    def test_end_before_start_rejected(self):
        with self.assertRaises(ImportError_):
            parse_csv_text(HEADER + "\n" + row(end="2026-12-10T09:00:00"))

    def test_blank_lines_skipped(self):
        text = HEADER + "\n\n" + row() + "\n\n"
        self.assertEqual(len(parse_csv_text(text)), 1)

    def test_import_csv_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bookings.csv"
            path.write_text(HEADER + "\n" + row() + "\n", encoding="utf-8")
            bookings = import_csv_file(path)
        self.assertEqual(len(bookings), 1)


if __name__ == "__main__":
    unittest.main()
