import unittest
from datetime import datetime

from booking_reminder.state import (
    BookingStatus,
    InvalidTransitionError,
    allowed_targets,
    can_transition,
)
from helpers import make_booking


class TestStateMachine(unittest.TestCase):
    def test_legal_transitions(self):
        self.assertTrue(can_transition(BookingStatus.PENDING, BookingStatus.CONFIRMED))
        self.assertTrue(can_transition(BookingStatus.PENDING, BookingStatus.CANCELLED))
        self.assertTrue(can_transition(BookingStatus.PENDING, BookingStatus.NO_SHOW))
        self.assertTrue(can_transition(BookingStatus.CONFIRMED, BookingStatus.COMPLETED))
        self.assertTrue(can_transition(BookingStatus.CONFIRMED, BookingStatus.CANCELLED))
        self.assertTrue(can_transition(BookingStatus.CONFIRMED, BookingStatus.NO_SHOW))

    def test_illegal_transitions_rejected(self):
        illegal = [
            (BookingStatus.PENDING, BookingStatus.COMPLETED),
            (BookingStatus.PENDING, BookingStatus.PENDING),
            (BookingStatus.CONFIRMED, BookingStatus.PENDING),
            (BookingStatus.CONFIRMED, BookingStatus.CONFIRMED),
            (BookingStatus.COMPLETED, BookingStatus.CONFIRMED),
            (BookingStatus.CANCELLED, BookingStatus.PENDING),
            (BookingStatus.NO_SHOW, BookingStatus.COMPLETED),
        ]
        for current, target in illegal:
            with self.subTest(current=current, target=target):
                self.assertFalse(can_transition(current, target))

    def test_booking_transition_to_updates_status(self):
        booking = make_booking()
        previous = booking.transition_to(
            BookingStatus.CONFIRMED, at=datetime(2026, 12, 9, 9, 0)
        )
        self.assertEqual(previous, BookingStatus.PENDING)
        self.assertEqual(booking.status, BookingStatus.CONFIRMED)
        self.assertEqual(booking.confirmed_at, datetime(2026, 12, 9, 9, 0))
        booking.transition_to(BookingStatus.COMPLETED)
        self.assertEqual(booking.status, BookingStatus.COMPLETED)

    def test_booking_illegal_transition_raises_and_keeps_status(self):
        booking = make_booking()
        with self.assertRaises(InvalidTransitionError):
            booking.transition_to(BookingStatus.COMPLETED)
        self.assertEqual(booking.status, BookingStatus.PENDING)

    def test_terminal_states_have_no_targets(self):
        for status in (
            BookingStatus.COMPLETED,
            BookingStatus.CANCELLED,
            BookingStatus.NO_SHOW,
        ):
            self.assertEqual(allowed_targets(status), ())
            self.assertTrue(status.is_terminal)
            self.assertFalse(status.is_active)

    def test_from_value(self):
        self.assertEqual(BookingStatus.from_value("confirmed"), BookingStatus.CONFIRMED)
        self.assertEqual(BookingStatus.from_value(" NO_SHOW "), BookingStatus.NO_SHOW)
        with self.assertRaises(ValueError):
            BookingStatus.from_value("unknown")


if __name__ == "__main__":
    unittest.main()
