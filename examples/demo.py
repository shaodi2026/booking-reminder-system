"""Runnable demo for booking-reminder-system.

Run from the repository root:

    PYTHONPATH=src python3 examples/demo.py
"""

import sys
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from booking_reminder import (
    BookingStatus,
    InvalidTransitionError,
    assess_all,
    due_reminders,
    find_conflicts,
    generate_daily_report,
    parse_csv_text,
    render_text,
    upcoming_reminders,
)

CSV_TEXT = """booking_id,customer_id,customer_name,service,start,end,resource_id,created_at,history_no_shows,status,channel
B001,C01,张三,洗牙,2026-12-10T10:00:00,2026-12-10T10:40:00,room-a,2026-12-05T09:00:00,0,confirmed,sms
B002,C02,李四,种植咨询,2026-12-10T10:20:00,2026-12-10T11:00:00,room-a,2026-12-09T08:00:00,2,pending,wechat
B003,C03,王五,复查,2026-12-12T14:00:00,2026-12-12T14:30:00,room-b,2026-12-08T10:00:00,1,pending,sms
B004,C04,赵六,美容护理,2026-12-10T09:30:00,2026-12-10T10:00:00,room-b,2026-12-09T08:30:00,3,pending,phone
B005,C05,刘七,咨询,2026-12-13T11:00:00,2026-12-13T11:30:00,room-a,2026-12-06T09:00:00,0,confirmed,sms
"""

NOW = datetime(2026, 12, 9, 11, 0)


def main() -> None:
    bookings = parse_csv_text(CSV_TEXT)
    print(f"导入预约：{len(bookings)} 条")
    for b in bookings:
        print(
            f"- {b.booking_id} {b.customer_name} {b.service} "
            f"{b.start.strftime('%Y-%m-%d %H:%M')} [{b.resource_id}] {b.status.value}"
        )

    print()
    print("时间冲突检测：")
    conflicts = find_conflicts(bookings)
    if conflicts:
        for c in conflicts:
            print(
                f"- {c.booking_a} 与 {c.booking_b} 在 {c.resource_id} "
                f"重叠 {c.overlap_minutes:.0f} 分钟"
            )
    else:
        print("- 无冲突")

    print()
    print(f"当前时刻 {NOW.strftime('%Y-%m-%d %H:%M')} 待发送提醒：")
    due = due_reminders(bookings, NOW)
    for r in due:
        print(f"- [{r.tier.label}] {r.booking_id} {r.customer_name}：{r.message}")
    if not due:
        print("- 无")

    print()
    print("未来24小时提醒：")
    for r in upcoming_reminders(bookings, NOW, timedelta(hours=24)):
        print(
            f"- {r.remind_at.strftime('%Y-%m-%d %H:%M')} [{r.tier.label}] "
            f"{r.booking_id} {r.customer_name}"
        )

    print()
    print("爽约风险评分：")
    for risk in assess_all(bookings, NOW):
        print(f"- {risk.booking_id} {risk.level.value} {risk.score}分")

    print()
    print("确认状态流转：")
    by_id = {b.booking_id: b for b in bookings}
    by_id["B003"].transition_to(BookingStatus.CONFIRMED, at=NOW)
    print(f"- B003 pending -> confirmed 成功，当前状态 {by_id['B003'].status.value}")
    try:
        by_id["B004"].transition_to(BookingStatus.COMPLETED)
        print("- B004 pending -> completed 成功")
    except InvalidTransitionError as exc:
        print(f"- B004 pending -> completed 被拒绝：{exc}")

    print()
    report = generate_daily_report(bookings, date(2026, 12, 10), NOW)
    print(render_text(report, bookings))


if __name__ == "__main__":
    main()
