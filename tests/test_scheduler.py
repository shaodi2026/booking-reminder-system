import unittest
from datetime import datetime, timedelta

from booking_reminder.scheduler import (
    bookings_on,
    conflicts_for,
    find_conflicts,
    is_slot_free,
)
from booking_reminder.state import BookingStatus
from helpers import BASE, make_booking


class TestScheduler(unittest.TestCase):
    def test_overlap_same_resource_conflicts(self):
        a = make_booking("A", start=BASE, minutes=60)
        b = make_booking("B", start=BASE + timedelta(minutes=30), minutes=60)
        conflicts = find_conflicts([a, b])
        self.assertEqual(len(conflicts), 1)
        self.assertEqual(conflicts[0].overlap_minutes, 30)
        self.assertEqual({conflicts[0].booking_a, conflicts[0].booking_b}, {"A", "B"})

    def test_back_to_back_no_conflict(self):
        a = make_booking("A", start=BASE, minutes=30)
        b = make_booking("B", start=BASE + timedelta(minutes=30), minutes=30)
        self.assertEqual(find_conflicts([a, b]), [])

    def test_different_resource_no_conflict(self):
        a = make_booking("A", resource_id="room-a")
        b = make_booking("B", resource_id="room-b")
        self.assertEqual(find_conflicts([a, b]), [])

    def test_cancelled_ignored(self):
        a = make_booking("A")
        b = make_booking("B", status=BookingStatus.CANCELLED)
        self.assertEqual(find_conflicts([a, b]), [])
        self.assertEqual(conflicts_for(a, [a, b]), [])

    def test_three_way_conflicts_count(self):
        bookings = [
            make_booking("A", start=BASE, minutes=90),
            make_booking("B", start=BASE + timedelta(minutes=10), minutes=90),
            make_booking("C", start=BASE + timedelta(minutes=20), minutes=90),
        ]
        conflicts = find_conflicts(bookings)
        self.assertEqual(len(conflicts), 3)

    def test_is_slot_free(self):
        a = make_booking("A", start=BASE, minutes=30)
        self.assertFalse(
            is_slot_free("room-a", BASE + timedelta(minutes=10), BASE + timedelta(minutes=40), [a])
        )
        self.assertTrue(
            is_slot_free("room-a", BASE + timedelta(minutes=30), BASE + timedelta(minutes=60), [a])
        )
        self.assertTrue(
            is_slot_free("room-b", BASE, BASE + timedelta(minutes=30), [a])
        )
        self.assertTrue(
            is_slot_free("room-a", BASE, BASE + timedelta(minutes=30), [a], exclude_booking_id="A")
        )
        with self.assertRaises(ValueError):
            is_slot_free("room-a", BASE, BASE, [a])

    def test_bookings_on(self):
        a = make_booking("A", start=datetime(2026, 12, 10, 9, 0))
        b = make_booking("B", start=datetime(2026, 12, 11, 9, 0))
        result = bookings_on([b, a], datetime(2026, 12, 10).date())
        self.assertEqual([x.booking_id for x in result], ["A"])


if __name__ == "__main__":
    unittest.main()
