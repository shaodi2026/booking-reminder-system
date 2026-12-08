"""Daily report generation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from .models import Booking
from .reminders import Reminder, due_reminders
from .risk import RiskAssessment, high_risk_bookings
from .scheduler import Conflict, bookings_on, find_conflicts
from .state import BookingStatus


@dataclass
class DailyReport:
    report_date: date
    generated_at: datetime
    todays_bookings: list[Booking]
    due: list[Reminder]
    high_risk: list[RiskAssessment]
    conflicts: list[Conflict]
    status_counts: dict[str, int]
    resource_counts: dict[str, int]
    pending_confirmation: list[Booking]

    @property
    def total_today(self) -> int:
        return len(self.todays_bookings)

    def to_dict(self) -> dict:
        return {
            "report_date": self.report_date.isoformat(),
            "generated_at": self.generated_at.isoformat(),
            "total_today": self.total_today,
            "status_counts": dict(self.status_counts),
            "resource_counts": dict(self.resource_counts),
            "todays_bookings": [b.booking_id for b in self.todays_bookings],
            "due_reminders": [
                {"booking_id": r.booking_id, "tier": r.tier.value}
                for r in self.due
            ],
            "high_risk": [
                {"booking_id": r.booking_id, "score": r.score}
                for r in self.high_risk
            ],
            "conflicts": [
                {"a": c.booking_a, "b": c.booking_b, "resource": c.resource_id}
                for c in self.conflicts
            ],
            "pending_confirmation": [
                b.booking_id for b in self.pending_confirmation
            ],
        }


def generate_daily_report(
    bookings: list[Booking], report_date: date, now: datetime
) -> DailyReport:
    todays = bookings_on(bookings, report_date)

    status_counts: dict[str, int] = {s.value: 0 for s in BookingStatus}
    for booking in todays:
        status_counts[booking.status.value] += 1

    resource_counts: dict[str, int] = {}
    for booking in todays:
        resource_counts[booking.resource_id] = (
            resource_counts.get(booking.resource_id, 0) + 1
        )
    resource_counts = dict(sorted(resource_counts.items()))

    pending = [
        b for b in todays if b.status is BookingStatus.PENDING
    ]

    return DailyReport(
        report_date=report_date,
        generated_at=now,
        todays_bookings=todays,
        due=due_reminders(bookings, now),
        high_risk=high_risk_bookings(todays, now),
        conflicts=find_conflicts(bookings),
        status_counts=status_counts,
        resource_counts=resource_counts,
        pending_confirmation=pending,
    )


def render_text(report: DailyReport, bookings: list[Booking]) -> str:
    """Render a plain-text daily report. ``bookings`` resolves names."""
    by_id = {b.booking_id: b for b in bookings}
    lines: list[str] = []
    lines.append(f"日报 {report.report_date.isoformat()}")
    lines.append(f"当日预约总数：{report.total_today}")
    counts = "，".join(
        f"{status}={count}"
        for status, count in report.status_counts.items()
        if count
    )
    lines.append(f"状态分布：{counts if counts else '无'}")
    resources = "，".join(
        f"{resource}={count}"
        for resource, count in report.resource_counts.items()
    )
    lines.append(f"资源分布：{resources if resources else '无'}")

    lines.append("当日预约清单：")
    if report.todays_bookings:
        for b in report.todays_bookings:
            lines.append(
                f"- {b.start.strftime('%H:%M')}-{b.end.strftime('%H:%M')} "
                f"{b.booking_id} {b.customer_name} {b.service} "
                f"[{b.resource_id}] {b.status.value}"
            )
    else:
        lines.append("- 无")

    lines.append(f"待发送提醒：{len(report.due)} 条")
    for r in report.due:
        lines.append(
            f"- {r.booking_id} {r.tier.label} "
            f"{r.remind_at.strftime('%Y-%m-%d %H:%M')} via {r.channel}"
        )

    lines.append(f"待确认：{len(report.pending_confirmation)} 条")
    for b in report.pending_confirmation:
        lines.append(f"- {b.booking_id} {b.customer_name}")

    lines.append(f"高爽约风险：{len(report.high_risk)} 条")
    for risk in report.high_risk:
        booking = by_id.get(risk.booking_id)
        name = booking.customer_name if booking else risk.booking_id
        lines.append(
            f"- {risk.booking_id} {name} 风险分 {risk.score} "
            f"（{'；'.join(risk.reasons)}）"
        )

    lines.append(f"时间冲突：{len(report.conflicts)} 组")
    for c in report.conflicts:
        lines.append(
            f"- {c.booking_a} 与 {c.booking_b} 在 {c.resource_id} "
            f"重叠 {c.overlap_minutes:.0f} 分钟"
        )
    return "\n".join(lines)
