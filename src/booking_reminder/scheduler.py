"""Scheduling and time-slot conflict detection.

Only active bookings (PENDING or CONFIRMED) occupy a resource.
Two active bookings conflict when they share a ``resource_id`` and
their [start, end) intervals overlap. Back-to-back bookings
(one ends exactly when the next starts) do not conflict.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from .models import Booking


@dataclass(frozen=True)
class Conflict:
    booking_a: str
    booking_b: str
    resource_id: str
    overlap_start: datetime
    overlap_end: datetime

    @property
    def overlap_minutes(self) -> float:
        return (self.overlap_end - self.overlap_start).total_seconds() / 60.0


def _active(bookings: list[Booking]) -> list[Booking]:
    return [b for b in bookings if b.status.is_active]


def find_conflicts(bookings: list[Booking]) -> list[Conflict]:
    """Return every conflicting pair, in a deterministic order.

    Pairs are emitted with booking_a < booking_b by sort key
    (resource_id, start, booking_id), and the result list is sorted
    by (resource_id, overlap_start, booking_a, booking_b).
    """
    active = sorted(
        _active(bookings), key=lambda b: (b.resource_id, b.start, b.booking_id)
    )
    conflicts: list[Conflict] = []
    for i, first in enumerate(active):
        for second in active[i + 1 :]:
            if second.resource_id != first.resource_id:
                break  # sorted by resource: no later match for first
            if second.start >= first.end:
                break  # sorted by start within resource: no later overlap
            overlap_start = max(first.start, second.start)
            overlap_end = min(first.end, second.end)
            if overlap_start < overlap_end:
                conflicts.append(
                    Conflict(
                        booking_a=first.booking_id,
                        booking_b=second.booking_id,
                        resource_id=first.resource_id,
                        overlap_start=overlap_start,
                        overlap_end=overlap_end,
                    )
                )
    conflicts.sort(
        key=lambda c: (c.resource_id, c.overlap_start, c.booking_a, c.booking_b)
    )
    return conflicts


def conflicts_for(booking: Booking, bookings: list[Booking]) -> list[Booking]:
    """Active bookings (excluding itself) that conflict with ``booking``."""
    if not booking.status.is_active:
        return []
    result = [
        other
        for other in bookings
        if other.booking_id != booking.booking_id
        and other.status.is_active
        and booking.overlaps(other)
    ]
    result.sort(key=lambda b: (b.start, b.booking_id))
    return result


def is_slot_free(
    resource_id: str,
    start: datetime,
    end: datetime,
    bookings: list[Booking],
    exclude_booking_id: str | None = None,
) -> bool:
    """True when no active booking on the resource overlaps [start, end)."""
    if end <= start:
        raise ValueError("end must be after start")
    for other in bookings:
        if other.resource_id != resource_id or not other.status.is_active:
            continue
        if exclude_booking_id is not None and other.booking_id == exclude_booking_id:
            continue
        if start < other.end and other.start < end:
            return False
    return True


def bookings_on(bookings: list[Booking], day) -> list[Booking]:
    """Bookings starting on ``day`` (a date), sorted by start then id."""
    result = [b for b in bookings if b.start.date() == day]
    result.sort(key=lambda b: (b.start, b.booking_id))
    return result


def bookings_for_resource(
    bookings: list[Booking], resource_id: str
) -> list[Booking]:
    result = [b for b in bookings if b.resource_id == resource_id]
    result.sort(key=lambda b: (b.start, b.booking_id))
    return result
