"""Shared test helpers."""

from datetime import datetime, timedelta

from booking_reminder.models import Booking
from booking_reminder.state import BookingStatus

BASE = datetime(2026, 12, 10, 10, 0)


def make_booking(
    booking_id="B1",
    start=BASE,
    minutes=30,
    resource_id="room-a",
    created_at=None,
    history_no_shows=0,
    status=BookingStatus.PENDING,
    customer_name="张三",
    service="洗牙",
    channel="sms",
):
    if created_at is None:
        created_at = start - timedelta(days=5)
    return Booking(
        booking_id=booking_id,
        customer_id=f"C-{booking_id}",
        customer_name=customer_name,
        service=service,
        start=start,
        end=start + timedelta(minutes=minutes),
        resource_id=resource_id,
        created_at=created_at,
        history_no_shows=history_no_shows,
        status=status,
        channel=channel,
    )
