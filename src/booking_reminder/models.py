"""Core booking data model."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from .state import BookingStatus, ensure_transition


@dataclass
class Booking:
    booking_id: str
    customer_id: str
    customer_name: str
    service: str
    start: datetime
    end: datetime
    resource_id: str
    created_at: datetime
    history_no_shows: int = 0
    status: BookingStatus = BookingStatus.PENDING
    channel: str = "sms"
    confirmed_at: datetime | None = None

    def __post_init__(self) -> None:
        if not self.booking_id.strip():
            raise ValueError("booking_id must not be empty")
        if not self.customer_id.strip():
            raise ValueError("customer_id must not be empty")
        if not self.resource_id.strip():
            raise ValueError("resource_id must not be empty")
        if self.end <= self.start:
            raise ValueError(
                f"booking {self.booking_id}: end must be after start"
            )
        if self.history_no_shows < 0:
            raise ValueError("history_no_shows must be >= 0")
        if self.created_at > self.start:
            raise ValueError(
                f"booking {self.booking_id}: created_at must not be after start"
            )

    @property
    def duration_minutes(self) -> float:
        return (self.end - self.start).total_seconds() / 60.0

    @property
    def lead_time(self):
        """Time between booking creation and appointment start."""
        return self.start - self.created_at

    def transition_to(
        self, target: BookingStatus, at: datetime | None = None
    ) -> BookingStatus:
        """Move to ``target`` or raise InvalidTransitionError.

        ``at`` records the confirmation time when moving to CONFIRMED.
        Returns the previous status.
        """
        ensure_transition(self.status, target)
        previous = self.status
        self.status = target
        if target is BookingStatus.CONFIRMED:
            self.confirmed_at = at if at is not None else self.confirmed_at
        return previous

    def overlaps(self, other: "Booking") -> bool:
        """True when both bookings share a resource and time-overlap."""
        if self.resource_id != other.resource_id:
            return False
        return self.start < other.end and other.start < self.end
