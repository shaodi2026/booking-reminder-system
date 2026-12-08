import unittest
from datetime import datetime, timedelta

from booking_reminder.reminders import (
    ReminderTier,
    build_reminder_schedule,
    due_reminders,
    next_reminder,
    reminders_for_booking,
    upcoming_reminders,
)
from booking_reminder.state import BookingStatus
from helpers import BASE, make_booking


class TestReminders(unittest.TestCase):
    def test_three_tiers_scheduled(self):
        booking = make_booking(start=BASE, created_at=BASE - timedelta(days=10))
        reminders = reminders_for_booking(booking)
        self.assertEqual(
            [r.tier for r in reminders],
            [ReminderTier.THREE_DAYS, ReminderTier.ONE_DAY, ReminderTier.TWO_HOURS],
        )
        self.assertEqual(reminders[0].remind_at, BASE - timedelta(days=3))
        self.assertEqual(reminders[2].remind_at, BASE - timedelta(hours=2))

    def test_late_booking_skips_passed_tiers(self):
        booking = make_booking(start=BASE, created_at=BASE - timedelta(hours=5))
        tiers = [r.tier for r in reminders_for_booking(booking)]
        self.assertEqual(tiers, [ReminderTier.TWO_HOURS])

    def test_cancelled_booking_has_no_reminders(self):
        booking = make_booking(status=BookingStatus.CANCELLED)
        self.assertEqual(reminders_for_booking(booking), [])

    def test_due_window(self):
        booking = make_booking(start=BASE, created_at=BASE - timedelta(days=10))
        now = BASE - timedelta(hours=20)
        due = due_reminders([booking], now)
        self.assertEqual(
            [r.tier for r in due],
            [ReminderTier.THREE_DAYS, ReminderTier.ONE_DAY],
        )
        # At start time nothing is due any more.
        self.assertEqual(due_reminders([booking], BASE), [])
        # Before the first tier nothing is due.
        self.assertEqual(due_reminders([booking], BASE - timedelta(days=4)), [])

    def test_schedule_sorted_and_upcoming(self):
        a = make_booking("A", start=BASE, created_at=BASE - timedelta(days=10))
        b = make_booking("B", start=BASE + timedelta(days=2), created_at=BASE - timedelta(days=10))
        schedule = build_reminder_schedule([b, a])
        times = [r.remind_at for r in schedule]
        self.assertEqual(times, sorted(times))
        now = BASE - timedelta(days=3, hours=1)
        upcoming = upcoming_reminders([a, b], now, timedelta(hours=2))
        self.assertEqual(len(upcoming), 1)
        self.assertEqual(upcoming[0].booking_id, "A")
        nxt = next_reminder([a, b], now)
        self.assertEqual(nxt.booking_id, "A")

    def test_message_contains_service_and_time(self):
        booking = make_booking(start=BASE, created_at=BASE - timedelta(days=10))
        reminder = reminders_for_booking(booking)[0]
        self.assertIn("洗牙", reminder.message)
        self.assertIn("2026-12-10 10:00", reminder.message)


if __name__ == "__main__":
    unittest.main()
