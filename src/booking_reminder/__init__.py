"""booking-reminder-system: booking import, scheduling, reminders,
no-show risk scoring, confirmation state tracking and daily reports.

Zero-dependency, Python 3.11+.
"""

from .importer import import_csv_file, parse_csv_text
from .models import Booking
from .reminders import (
    Reminder,
    ReminderTier,
    build_reminder_schedule,
    due_reminders,
    next_reminder,
    reminders_for_booking,
    upcoming_reminders,
)
from .report import DailyReport, generate_daily_report, render_text
from .risk import RiskAssessment, RiskLevel, assess_all, assess_risk, high_risk_bookings
from .scheduler import (
    Conflict,
    bookings_for_resource,
    bookings_on,
    conflicts_for,
    find_conflicts,
    is_slot_free,
)
from .state import (
    ALLOWED_TRANSITIONS,
    BookingStatus,
    InvalidTransitionError,
    allowed_targets,
    can_transition,
)

__version__ = "0.1.0"

__all__ = [
    "ALLOWED_TRANSITIONS",
    "Booking",
    "BookingStatus",
    "Conflict",
    "DailyReport",
    "InvalidTransitionError",
    "Reminder",
    "ReminderTier",
    "RiskAssessment",
    "RiskLevel",
    "__version__",
    "allowed_targets",
    "assess_all",
    "assess_risk",
    "bookings_for_resource",
    "bookings_on",
    "build_reminder_schedule",
    "can_transition",
    "conflicts_for",
    "due_reminders",
    "find_conflicts",
    "generate_daily_report",
    "high_risk_bookings",
    "import_csv_file",
    "is_slot_free",
    "next_reminder",
    "parse_csv_text",
    "reminders_for_booking",
    "render_text",
    "upcoming_reminders",
]
