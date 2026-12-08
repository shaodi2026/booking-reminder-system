"""Confirmation state machine for bookings.

States:
    PENDING   -- awaiting customer confirmation
    CONFIRMED -- customer confirmed they will attend
    COMPLETED -- appointment happened (terminal)
    CANCELLED -- appointment cancelled (terminal)
    NO_SHOW   -- customer did not attend (terminal)

Legal transitions:
    PENDING   -> CONFIRMED, CANCELLED, NO_SHOW
    CONFIRMED -> COMPLETED, CANCELLED, NO_SHOW

Every other transition (including same-state and any move out of a
terminal state) is illegal and raises InvalidTransitionError.
"""

from __future__ import annotations

from enum import Enum


class BookingStatus(Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    NO_SHOW = "no_show"

    @classmethod
    def from_value(cls, value: str) -> "BookingStatus":
        normalized = value.strip().lower()
        for member in cls:
            if member.value == normalized or member.name.lower() == normalized:
                return member
        raise ValueError(f"unknown booking status: {value!r}")

    @property
    def is_terminal(self) -> bool:
        return self in TERMINAL_STATES

    @property
    def is_active(self) -> bool:
        """Active bookings still occupy a slot and receive reminders."""
        return self in (BookingStatus.PENDING, BookingStatus.CONFIRMED)


TERMINAL_STATES = frozenset(
    {BookingStatus.COMPLETED, BookingStatus.CANCELLED, BookingStatus.NO_SHOW}
)

ALLOWED_TRANSITIONS: dict[BookingStatus, frozenset[BookingStatus]] = {
    BookingStatus.PENDING: frozenset(
        {BookingStatus.CONFIRMED, BookingStatus.CANCELLED, BookingStatus.NO_SHOW}
    ),
    BookingStatus.CONFIRMED: frozenset(
        {BookingStatus.COMPLETED, BookingStatus.CANCELLED, BookingStatus.NO_SHOW}
    ),
    BookingStatus.COMPLETED: frozenset(),
    BookingStatus.CANCELLED: frozenset(),
    BookingStatus.NO_SHOW: frozenset(),
}


class InvalidTransitionError(ValueError):
    """Raised when a booking status transition is not allowed."""

    def __init__(self, current: BookingStatus, target: BookingStatus) -> None:
        self.current = current
        self.target = target
        super().__init__(
            f"illegal booking transition: {current.value} -> {target.value}"
        )


def can_transition(current: BookingStatus, target: BookingStatus) -> bool:
    return target in ALLOWED_TRANSITIONS[current]


def allowed_targets(current: BookingStatus) -> tuple[BookingStatus, ...]:
    """Return legal targets from ``current`` in a stable order."""
    return tuple(sorted(ALLOWED_TRANSITIONS[current], key=lambda s: s.value))


def ensure_transition(current: BookingStatus, target: BookingStatus) -> None:
    if not can_transition(current, target):
        raise InvalidTransitionError(current, target)
