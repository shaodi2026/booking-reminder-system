import unittest
from datetime import date, datetime, timedelta

from booking_reminder.report import generate_daily_report, render_text
from booking_reminder.state import BookingStatus
from helpers import make_booking

REPORT_DATE = date(2026, 12, 10)
NOW = datetime(2026, 12, 9, 11, 0)


def sample_bookings():
    return [
        make_booking(
            "A",
            start=datetime(2026, 12, 10, 10, 0),
            minutes=60,
            status=BookingStatus.CONFIRMED,
            created_at=datetime(2026, 12, 5, 9, 0),
            customer_name="张三",
        ),
        make_booking(
            "B",
            start=datetime(2026, 12, 10, 10, 30),
            minutes=30,
            status=BookingStatus.PENDING,
            history_no_shows=3,
            created_at=datetime(2026, 12, 9, 9, 0),
            customer_name="李四",
        ),
        make_booking(
            "C",
            start=datetime(2026, 12, 12, 14, 0),
            status=BookingStatus.PENDING,
            created_at=datetime(2026, 12, 8, 9, 0),
            customer_name="王五",
        ),
    ]


class TestReport(unittest.TestCase):
    def test_daily_report_contents(self):
        bookings = sample_bookings()
        report = generate_daily_report(bookings, REPORT_DATE, NOW)
        self.assertEqual(report.total_today, 2)
        self.assertEqual(report.status_counts["confirmed"], 1)
        self.assertEqual(report.status_counts["pending"], 1)
        self.assertEqual(report.resource_counts, {"room-a": 2})
        self.assertEqual([b.booking_id for b in report.pending_confirmation], ["B"])
        self.assertEqual(len(report.conflicts), 1)
        self.assertEqual([r.booking_id for r in report.high_risk], ["B"])
        self.assertTrue(report.due)

    def test_render_text(self):
        bookings = sample_bookings()
        report = generate_daily_report(bookings, REPORT_DATE, NOW)
        text = render_text(report, bookings)
        self.assertIn("日报 2026-12-10", text)
        self.assertIn("当日预约总数：2", text)
        self.assertIn("高爽约风险：1 条", text)
        self.assertIn("时间冲突：1 组", text)
        self.assertIn("李四", text)

    def test_to_dict(self):
        bookings = sample_bookings()
        data = generate_daily_report(bookings, REPORT_DATE, NOW).to_dict()
        self.assertEqual(data["report_date"], "2026-12-10")
        self.assertEqual(data["total_today"], 2)
        self.assertEqual(data["todays_bookings"], ["A", "B"])
        self.assertEqual(data["high_risk"][0]["booking_id"], "B")

    def test_empty_day(self):
        report = generate_daily_report([], REPORT_DATE, NOW)
        self.assertEqual(report.total_today, 0)
        text = render_text(report, [])
        self.assertIn("当日预约总数：0", text)


if __name__ == "__main__":
    unittest.main()
