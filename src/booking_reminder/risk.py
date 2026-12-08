"""No-show risk scoring from transparent rules.

Score components (capped at 100):
    history no-shows: 0 -> 0, 1 -> 25, 2 -> 45, >=3 -> 60
    booking lead time (start - created_at):
        < 2h -> 20, < 1d -> 12, < 3d -> 5, otherwise 0
    not yet confirmed (status PENDING) -> 20
    still pending close to start:
        start within 2h -> +15, within 24h -> +10

Levels: score >= 60 HIGH, >= 35 MEDIUM, otherwise LOW.
Terminal bookings score 0 with level LOW (risk no longer applies).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum

from .models import Booking
from .state import BookingStatus


class RiskLevel(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


@dataclass(frozen=True)
class RiskAssessment:
    booking_id: str
    score: int
    level: RiskLevel
    reasons: tuple[str, ...]


HIGH_THRESHOLD = 60
MEDIUM_THRESHOLD = 35


def _history_points(history_no_shows: int) -> int:
    if history_no_shows <= 0:
        return 0
    if history_no_shows == 1:
        return 25
    if history_no_shows == 2:
        return 45
    return 60


def _lead_time_points(lead: timedelta) -> int:
    if lead < timedelta(hours=2):
        return 20
    if lead < timedelta(days=1):
        return 12
    if lead < timedelta(days=3):
        return 5
    return 0


def level_for_score(score: int) -> RiskLevel:
    if score >= HIGH_THRESHOLD:
        return RiskLevel.HIGH
    if score >= MEDIUM_THRESHOLD:
        return RiskLevel.MEDIUM
    return RiskLevel.LOW


def assess_risk(booking: Booking, now: datetime) -> RiskAssessment:
    if booking.status.is_terminal:
        return RiskAssessment(
            booking_id=booking.booking_id,
            score=0,
            level=RiskLevel.LOW,
            reasons=("预约已结束，爽约风险不再适用",),
        )

    reasons: list[str] = []
    score = 0

    history_points = _history_points(booking.history_no_shows)
    if history_points:
        score += history_points
        reasons.append(
            f"历史爽约 {booking.history_no_shows} 次（+{history_points}）"
        )

    lead_points = _lead_time_points(booking.lead_time)
    if lead_points:
        score += lead_points
        reasons.append(f"预约提前量较短（+{lead_points}）")

    if booking.status is BookingStatus.PENDING:
        score += 20
        reasons.append("尚未确认预约（+20）")
        until_start = booking.start - now
        if timedelta(0) <= until_start < timedelta(hours=2):
            score += 15
            reasons.append("距开始不足2小时仍未确认（+15）")
        elif timedelta(0) <= until_start < timedelta(hours=24):
            score += 10
            reasons.append("距开始不足24小时仍未确认（+10）")

    score = min(score, 100)
    if not reasons:
        reasons.append("无明显风险因素")
    return RiskAssessment(
        booking_id=booking.booking_id,
        score=score,
        level=level_for_score(score),
        reasons=tuple(reasons),
    )


def assess_all(
    bookings: list[Booking], now: datetime
) -> list[RiskAssessment]:
    """Assess every booking, sorted by score desc then booking_id."""
    results = [assess_risk(b, now) for b in bookings]
    results.sort(key=lambda r: (-r.score, r.booking_id))
    return results


def high_risk_bookings(
    bookings: list[Booking], now: datetime, threshold: int = HIGH_THRESHOLD
) -> list[RiskAssessment]:
    """Active bookings scoring at or above ``threshold``."""
    results = [
        r
        for r in assess_all(bookings, now)
        if r.score >= threshold
    ]
    return results
