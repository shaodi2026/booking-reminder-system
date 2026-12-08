import unittest
from datetime import timedelta

from booking_reminder.risk import RiskLevel, assess_all, assess_risk, high_risk_bookings
from booking_reminder.state import BookingStatus
from helpers import BASE, make_booking

NOW = BASE - timedelta(days=1)


class TestRisk(unittest.TestCase):
    def test_clean_confirmed_booking_is_low(self):
        booking = make_booking(
            created_at=BASE - timedelta(days=10), status=BookingStatus.CONFIRMED
        )
        result = assess_risk(booking, NOW)
        self.assertEqual(result.score, 0)
        self.assertEqual(result.level, RiskLevel.LOW)

    def test_history_points(self):
        for history, expected in [(1, 25), (2, 45), (3, 60), (7, 60)]:
            booking = make_booking(
                history_no_shows=history,
                created_at=BASE - timedelta(days=10),
                status=BookingStatus.CONFIRMED,
            )
            with self.subTest(history=history):
                self.assertEqual(assess_risk(booking, NOW).score, expected)

    def test_pending_and_short_lead_add_points(self):
        booking = make_booking(
            history_no_shows=2,
            created_at=BASE - timedelta(hours=1),
            status=BookingStatus.PENDING,
        )
        # 45 history + 20 lead (<2h) + 20 pending + 10 (pending, start in 12h)
        result = assess_risk(booking, BASE - timedelta(hours=12))
        self.assertEqual(result.score, 95)
        self.assertEqual(result.level, RiskLevel.HIGH)

    def test_score_capped_at_100(self):
        booking = make_booking(
            history_no_shows=5,
            created_at=BASE - timedelta(minutes=30),
            status=BookingStatus.PENDING,
        )
        result = assess_risk(booking, BASE - timedelta(hours=1))
        self.assertEqual(result.score, 100)

    def test_terminal_booking_scores_zero(self):
        booking = make_booking(
            history_no_shows=5, status=BookingStatus.NO_SHOW
        )
        result = assess_risk(booking, NOW)
        self.assertEqual(result.score, 0)
        self.assertEqual(result.level, RiskLevel.LOW)

    def test_medium_threshold(self):
        booking = make_booking(
            history_no_shows=1,
            created_at=BASE - timedelta(days=10),
            status=BookingStatus.PENDING,
        )
        # 25 + 20 pending + 10 (start in 12h, still pending) = 55
        result = assess_risk(booking, BASE - timedelta(hours=12))
        self.assertEqual(result.score, 55)
        self.assertEqual(result.level, RiskLevel.MEDIUM)

    def test_high_risk_listing_sorted(self):
        low = make_booking("LOW", status=BookingStatus.CONFIRMED, created_at=BASE - timedelta(days=10))
        high = make_booking("HIGH", history_no_shows=3, created_at=BASE - timedelta(days=10))
        mid = make_booking("MID", history_no_shows=2, created_at=BASE - timedelta(days=10), status=BookingStatus.CONFIRMED)
        results = assess_all([low, high, mid], NOW)
        self.assertEqual([r.booking_id for r in results], ["HIGH", "MID", "LOW"])
        flagged = high_risk_bookings([low, high, mid], NOW)
        self.assertEqual([r.booking_id for r in flagged], ["HIGH"])


if __name__ == "__main__":
    unittest.main()
