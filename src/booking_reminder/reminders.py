"""Reminder rhythm engine: 3 days / 1 day / 2 hours before start.

For every active booking three reminders are scheduled at
``start - 3d``, ``start - 1d`` and ``start - 2h``. A reminder is
*due* at ``now`` when ``remind_at <= now < start`` and its booking is
still active. Reminders whose slot already passed before the booking
was created (remind_at < created_at) are skipped, because the
customer booked too late for that tier.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum

from .models import Booking


class ReminderTier(Enum):
    THREE_DAYS = "3d"
    ONE_DAY = "1d"
    TWO_HOURS = "2h"

    @property
    def offset(self) -> timedelta:
        return _OFFSETS[self]

    @property
    def label(self) -> str:
        return _LABELS[self]


_OFFSETS = {
    ReminderTier.THREE_DAYS: timedelta(days=3),
    ReminderTier.ONE_DAY: timedelta(days=1),
    ReminderTier.TWO_HOURS: timedelta(hours=2),
}

_LABELS = {
    ReminderTier.THREE_DAYS: "提前3天",
    ReminderTier.ONE_DAY: "提前1天",
    ReminderTier.TWO_HOURS: "提前2小时",
}

TIERS: tuple[ReminderTier, ...] = (
    ReminderTier.THREE_DAYS,
    ReminderTier.ONE_DAY,
    ReminderTier.TWO_HOURS,
)


@dataclass(frozen=True)
class Reminder:
    booking_id: str
    customer_id: str
    customer_name: str
    tier: ReminderTier
    remind_at: datetime
    appointment_start: datetime
    channel: str
    message: str


def build_message(booking: Booking, tier: ReminderTier) -> str:
    start_text = booking.start.strftime("%Y-%m-%d %H:%M")
    if tier is ReminderTier.TWO_HOURS:
        return (
            f"{booking.customer_name}，您预约的{booking.service}"
            f"将于 {start_text} 开始（{booking.resource_id}），请提前到场。"
        )
    return (
        f"{booking.customer_name}，提醒您：{booking.service}"
        f"预约时间为 {start_text}（{booking.resource_id}），"
        f"如需改期请提前联系。"
    )


def reminders_for_booking(booking: Booking) -> list[Reminder]:
    """All scheduled reminders for one booking (empty if not active)."""
    if not booking.status.is_active:
        return []
    result: list[Reminder] = []
    for tier in TIERS:
        remind_at = booking.start - tier.offset
        if remind_at < booking.created_at:
            continue
        result.append(
            Reminder(
                booking_id=booking.booking_id,
                customer_id=booking.customer_id,
                customer_name=booking.customer_name,
                tier=tier,
                remind_at=remind_at,
                appointment_start=booking.start,
                channel=booking.channel,
                message=build_message(booking, tier),
            )
        )
    return result


def build_reminder_schedule(bookings: list[Booking]) -> list[Reminder]:
    """Full reminder queue for all active bookings, sorted by time."""
    schedule: list[Reminder] = []
    for booking in bookings:
        schedule.extend(reminders_for_booking(booking))
    schedule.sort(key=lambda r: (r.remind_at, r.booking_id, r.tier.value))
    return schedule


def due_reminders(bookings: list[Booking], now: datetime) -> list[Reminder]:
    """Reminders that should be sent at ``now`` (remind_at <= now < start)."""
    result = [
        r
        for r in build_reminder_schedule(bookings)
        if r.remind_at <= now < r.appointment_start
    ]
    result.sort(key=lambda r: (r.remind_at, r.booking_id, r.tier.value))
    return result


def upcoming_reminders(
    bookings: list[Booking], now: datetime, horizon: timedelta
) -> list[Reminder]:
    """Reminders scheduled in (now, now + horizon]."""
    if horizon < timedelta(0):
        raise ValueError("horizon must not be negative")
    result = [
        r
        for r in build_reminder_schedule(bookings)
        if now < r.remind_at <= now + horizon
    ]
    result.sort(key=lambda r: (r.remind_at, r.booking_id, r.tier.value))
    return result


def next_reminder(bookings: list[Booking], now: datetime) -> Reminder | None:
    """The earliest future reminder after ``now``, or None."""
    upcoming = [r for r in build_reminder_schedule(bookings) if r.remind_at > now]
    if not upcoming:
        return None
    return min(upcoming, key=lambda r: (r.remind_at, r.booking_id, r.tier.value))
