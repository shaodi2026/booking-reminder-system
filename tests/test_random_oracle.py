"""Randomized oracle tests.

Random bookings are generated with fixed seeds and every engine
(conflicts, reminders, risk, state machine) is compared item by item
against an independent brute-force reference implementation written
directly from the specification in this file.
"""

import random
import unittest
from datetime import datetime, timedelta

from booking_reminder.models import Booking
from booking_reminder.reminders import build_reminder_schedule, due_reminders
from booking_reminder.risk import assess_risk
from booking_reminder.scheduler import find_conflicts
from booking_reminder.state import (
    BookingStatus,
    InvalidTransitionError,
    can_transition,
)

# ---------------------------------------------------------------------------
# Brute-force reference implementations (spec restated independently)
# ---------------------------------------------------------------------------

REF_OFFSETS = {"3d": timedelta(days=3), "1d": timedelta(days=1), "2h": timedelta(hours=2)}

REF_TRANSITIONS = {
    "pending": {"confirmed", "cancelled", "no_show"},
    "confirmed": {"completed", "cancelled", "no_show"},
    "completed": set(),
    "cancelled": set(),
    "no_show": set(),
}


def ref_conflicts(bookings):
    """O(n^2) scan of every pair; returns {(id_a, id_b): overlap_minutes}."""
    result = {}
    for i in range(len(bookings)):
        for j in range(len(bookings)):
            if i >= j:
                continue
            a, b = bookings[i], bookings[j]
            if a.status.value not in ("pending", "confirmed"):
                continue
            if b.status.value not in ("pending", "confirmed"):
                continue
            if a.resource_id != b.resource_id:
                continue
            overlap_start = max(a.start, b.start)
            overlap_end = min(a.end, b.end)
            if overlap_start < overlap_end:
                key = tuple(sorted((a.booking_id, b.booking_id)))
                result[key] = (overlap_end - overlap_start).total_seconds() / 60.0
    return result


def ref_schedule(bookings):
    """Returns sorted [(booking_id, tier, remind_at), ...]."""
    result = []
    for b in bookings:
        if b.status.value not in ("pending", "confirmed"):
            continue
        for tier, offset in REF_OFFSETS.items():
            remind_at = b.start - offset
            if remind_at < b.created_at:
                continue
            result.append((b.booking_id, tier, remind_at))
    return sorted(result, key=lambda item: (item[2], item[0], item[1]))


def ref_due(bookings, now):
    starts = {b.booking_id: b.start for b in bookings}
    return [
        item
        for item in ref_schedule(bookings)
        if item[2] <= now < starts[item[0]]
    ]


def ref_risk_score(booking, now):
    if booking.status.value in ("completed", "cancelled", "no_show"):
        return 0
    score = {0: 0, 1: 25, 2: 45}.get(booking.history_no_shows, 60)
    lead = booking.start - booking.created_at
    if lead < timedelta(hours=2):
        score += 20
    elif lead < timedelta(days=1):
        score += 12
    elif lead < timedelta(days=3):
        score += 5
    if booking.status.value == "pending":
        score += 20
        until = booking.start - now
        if timedelta(0) <= until < timedelta(hours=2):
            score += 15
        elif timedelta(0) <= until < timedelta(hours=24):
            score += 10
    return min(score, 100)


def ref_level(score):
    if score >= 60:
        return "high"
    if score >= 35:
        return "medium"
    return "low"


# ---------------------------------------------------------------------------
# Random data generation
# ---------------------------------------------------------------------------

RESOURCES = ["room-a", "room-b", "doctor-1"]
SERVICES = ["洗牙", "复查", "咨询", "护理"]
STATUSES = list(BookingStatus)


def random_bookings(rng, count):
    bookings = []
    day_zero = datetime(2026, 12, 10, 8, 0)
    for index in range(count):
        start = day_zero + timedelta(
            days=rng.randint(0, 4),
            minutes=rng.randrange(0, 600, 10),
        )
        lead_minutes = rng.choice([15, 90, 300, 1200, 3000, 9000])
        bookings.append(
            Booking(
                booking_id=f"R{index:03d}",
                customer_id=f"C{rng.randint(1, 40)}",
                customer_name=f"客户{index}",
                service=rng.choice(SERVICES),
                start=start,
                end=start + timedelta(minutes=rng.choice([15, 30, 45, 60, 90])),
                resource_id=rng.choice(RESOURCES),
                created_at=start - timedelta(minutes=lead_minutes),
                history_no_shows=rng.randint(0, 5),
                status=rng.choice(STATUSES),
                channel=rng.choice(["sms", "wechat", "phone"]),
            )
        )
    return bookings


class TestRandomOracle(unittest.TestCase):
    def test_conflicts_match_brute_force(self):
        for seed in range(30):
            rng = random.Random(1000 + seed)
            bookings = random_bookings(rng, rng.randint(0, 25))
            expected = ref_conflicts(bookings)
            actual = {
                tuple(sorted((c.booking_a, c.booking_b))): c.overlap_minutes
                for c in find_conflicts(bookings)
            }
            with self.subTest(seed=seed):
                self.assertEqual(actual, expected)

    def test_reminder_schedule_matches_reference(self):
        for seed in range(30):
            rng = random.Random(2000 + seed)
            bookings = random_bookings(rng, rng.randint(0, 25))
            expected = ref_schedule(bookings)
            actual = [
                (r.booking_id, r.tier.value, r.remind_at)
                for r in build_reminder_schedule(bookings)
            ]
            with self.subTest(seed=seed):
                self.assertEqual(actual, expected)

    def test_due_reminders_match_reference(self):
        for seed in range(30):
            rng = random.Random(3000 + seed)
            bookings = random_bookings(rng, rng.randint(0, 25))
            now = datetime(2026, 12, 11, 9, 0) + timedelta(hours=rng.randint(0, 72))
            expected = ref_due(bookings, now)
            actual = [
                (r.booking_id, r.tier.value, r.remind_at)
                for r in due_reminders(bookings, now)
            ]
            with self.subTest(seed=seed):
                self.assertEqual(actual, expected)

    def test_risk_scores_match_reference(self):
        for seed in range(30):
            rng = random.Random(4000 + seed)
            bookings = random_bookings(rng, rng.randint(1, 25))
            now = datetime(2026, 12, 11, 9, 0) + timedelta(hours=rng.randint(0, 72))
            for booking in bookings:
                expected_score = ref_risk_score(booking, now)
                actual = assess_risk(booking, now)
                with self.subTest(seed=seed, booking=booking.booking_id):
                    self.assertEqual(actual.score, expected_score)
                    self.assertEqual(actual.level.value, ref_level(expected_score))
                    self.assertGreaterEqual(actual.score, 0)
                    self.assertLessEqual(actual.score, 100)

    def test_state_machine_matches_reference(self):
        rng = random.Random(5000)
        for _ in range(400):
            current = rng.choice(STATUSES)
            target = rng.choice(STATUSES)
            expected = target.value in REF_TRANSITIONS[current.value]
            self.assertEqual(can_transition(current, target), expected)
            booking = Booking(
                booking_id="S1",
                customer_id="C1",
                customer_name="测试",
                service="复查",
                start=datetime(2026, 12, 12, 10, 0),
                end=datetime(2026, 12, 12, 10, 30),
                resource_id="room-a",
                created_at=datetime(2026, 12, 1, 9, 0),
                status=current,
            )
            if expected:
                booking.transition_to(target)
                self.assertEqual(booking.status, target)
            else:
                with self.assertRaises(InvalidTransitionError):
                    booking.transition_to(target)
                self.assertEqual(booking.status, current)

    def test_random_walk_never_leaves_terminal(self):
        rng = random.Random(6000)
        booking = Booking(
            booking_id="W1",
            customer_id="C1",
            customer_name="测试",
            service="复查",
            start=datetime(2026, 12, 12, 10, 0),
            end=datetime(2026, 12, 12, 10, 30),
            resource_id="room-a",
            created_at=datetime(2026, 12, 1, 9, 0),
        )
        for _ in range(200):
            target = rng.choice(STATUSES)
            before = booking.status
            try:
                booking.transition_to(target)
                self.assertIn(target.value, REF_TRANSITIONS[before.value])
            except InvalidTransitionError:
                self.assertEqual(booking.status, before)
            if booking.status.is_terminal:
                for any_target in STATUSES:
                    self.assertFalse(can_transition(booking.status, any_target))
                break


if __name__ == "__main__":
    unittest.main()
