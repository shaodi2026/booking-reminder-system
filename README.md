# booking-reminder-system

零依赖 Python 3.11+ 预约提醒系统：CSV 预约导入与时间段冲突检测、提前 3 天 / 1 天 / 2 小时三档提醒调度、基于规则的爽约风险评分、确认状态机跟踪、每日日报生成。适合作为本地门店预约运营的自动化内核，也可作为 AI 自动化服务交付给诊所、美容、健身、培训等预约型商家。

## 使用场景

- 诊所 / 牙科 / 医美：患者预约后自动分档提醒，提前识别高爽约风险患者并人工跟进，减少空椅率。
- 美容美发 / 健身私教 / 培训机构：同一房间、同一教练的时间冲突在导入时即被检出，避免双重预订。
- 上门服务 / 维修预约：每日早上生成日报（当日清单、待提醒、待确认、高风险名单），前台按单跟进。
- 自动化服务商：把本包作为预约提醒流水线的核心引擎，外接短信、微信、邮件发送通道做成可售卖的服务。

## 功能

- 预约导入与排程：CSV 导入（逐行校验、重复 ID 拒绝、错误带行号），按资源（房间 / 人员 / 设备）检测时间段冲突，首尾相接不算冲突。
- 提醒节奏引擎：每个有效预约生成提前 3 天、1 天、2 小时三档提醒；临近预约才下单的自动跳过已过档位；提供待发送队列与未来窗口查询。
- 爽约风险标记：按历史爽约次数、预约提前量、是否已确认、临近开始仍未确认四项规则打分（0-100），输出 low / medium / high 及逐项原因。
- 确认状态跟踪：待确认 -> 已确认 -> 已完成 / 已取消 / 爽约 状态机，非法流转（如待确认直接完成、终态再流转）一律拒绝并抛错。
- 日报生成：当日预约汇总、状态与资源分布、待发送提醒清单、待确认名单、高风险名单、冲突清单，可渲染为纯文本或导出 dict。

## 安装

要求 Python 3.11 或更高版本，无第三方依赖。

```bash
git clone <your-repo-url>
cd booking-reminder-system
pip install .
```

不安装也可以直接用源码运行：

```bash
PYTHONPATH=src python3 examples/demo.py
```

## 快速开始

CSV 表头（列顺序可变，多余列忽略）：

```csv
booking_id,customer_id,customer_name,service,start,end,resource_id,created_at,history_no_shows,status,channel
B001,C01,张三,洗牙,2026-12-10T10:00:00,2026-12-10T10:40:00,room-a,2026-12-05T09:00:00,0,pending,sms
```

必填列：booking_id、customer_id、customer_name、service、start、end、resource_id、created_at。时间使用 ISO 8601 格式。history_no_shows、status、channel 可选，默认分别为 0、pending、sms。

```python
from datetime import date, datetime

from booking_reminder import (
    BookingStatus,
    due_reminders,
    find_conflicts,
    generate_daily_report,
    parse_csv_text,
    render_text,
)

bookings = parse_csv_text(csv_text)
now = datetime(2026, 12, 9, 11, 0)

conflicts = find_conflicts(bookings)          # 时间冲突
queue = due_reminders(bookings, now)          # 当前待发送提醒队列
bookings[0].transition_to(BookingStatus.CONFIRMED, at=now)

report = generate_daily_report(bookings, date(2026, 12, 10), now)
print(render_text(report, bookings))
```

## 真实示例

以下为 `PYTHONPATH=src python3 examples/demo.py` 的实际运行输出（固定示例数据，输出可复现）：

```text
导入预约：5 条
- B004 赵六 美容护理 2026-12-10 09:30 [room-b] pending
- B001 张三 洗牙 2026-12-10 10:00 [room-a] confirmed
- B002 李四 种植咨询 2026-12-10 10:20 [room-a] pending
- B003 王五 复查 2026-12-12 14:00 [room-b] pending
- B005 刘七 咨询 2026-12-13 11:00 [room-a] confirmed

时间冲突检测：
- B001 与 B002 在 room-a 重叠 20 分钟

当前时刻 2026-12-09 11:00 待发送提醒：
- [提前3天] B001 张三：张三，提醒您：洗牙预约时间为 2026-12-10 10:00（room-a），如需改期请提前联系。
- [提前1天] B004 赵六：赵六，提醒您：美容护理预约时间为 2026-12-10 09:30（room-b），如需改期请提前联系。
- [提前1天] B001 张三：张三，提醒您：洗牙预约时间为 2026-12-10 10:00（room-a），如需改期请提前联系。
- [提前1天] B002 李四：李四，提醒您：种植咨询预约时间为 2026-12-10 10:20（room-a），如需改期请提前联系。

未来24小时提醒：
- 2026-12-09 14:00 [提前3天] B003 王五
- 2026-12-10 07:30 [提前2小时] B004 赵六
- 2026-12-10 08:00 [提前2小时] B001 张三
- 2026-12-10 08:20 [提前2小时] B002 李四
- 2026-12-10 11:00 [提前3天] B005 刘七

爽约风险评分：
- B004 high 95分
- B002 high 80分
- B003 medium 45分
- B001 low 0分
- B005 low 0分

确认状态流转：
- B003 pending -> confirmed 成功，当前状态 confirmed
- B004 pending -> completed 被拒绝：illegal booking transition: pending -> completed

日报 2026-12-10
当日预约总数：3
状态分布：pending=2，confirmed=1
资源分布：room-a=2，room-b=1
当日预约清单：
- 09:30-10:00 B004 赵六 美容护理 [room-b] pending
- 10:00-10:40 B001 张三 洗牙 [room-a] confirmed
- 10:20-11:00 B002 李四 种植咨询 [room-a] pending
待发送提醒：4 条
- B001 提前3天 2026-12-07 10:00 via sms
- B004 提前1天 2026-12-09 09:30 via phone
- B001 提前1天 2026-12-09 10:00 via sms
- B002 提前1天 2026-12-09 10:20 via wechat
待确认：2 条
- B004 赵六
- B002 李四
高爽约风险：2 条
- B004 赵六 风险分 95 （历史爽约 3 次（+60）；预约提前量较短（+5）；尚未确认预约（+20）；距开始不足24小时仍未确认（+10））
- B002 李四 风险分 80 （历史爽约 2 次（+45）；预约提前量较短（+5）；尚未确认预约（+20）；距开始不足24小时仍未确认（+10））
时间冲突：1 组
- B001 与 B002 在 room-a 重叠 20 分钟
```

## 模块结构

```text
src/booking_reminder/
  models.py     Booking 数据模型与校验
  state.py      确认状态机（合法流转表、非法流转拒绝）
  importer.py   CSV 导入与逐行校验
  scheduler.py  冲突检测、空档查询、按日/按资源筛选
  reminders.py  三档提醒调度（待发送队列、未来窗口）
  risk.py       爽约风险规则评分
  report.py     日报生成与文本渲染
tests/          unittest 测试，含随机对照测试（与暴力参考实现逐项对照）
examples/       可直接运行的 demo
```

## 测试

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

测试覆盖状态机、导入校验、冲突检测、提醒窗口、风险评分边界、日报内容，并包含随机对照测试：用固定种子随机生成预约，冲突 / 提醒 / 风险 / 状态机四个引擎逐项与独立编写的暴力参考实现对照。

## 限制

- 纯内存计算，无持久化；进程重启后需重新导入数据，生产使用请自行加数据库层。
- 只生成待发送提醒队列，不内置短信、微信、邮件发送通道；发送由调用方对接。
- 时间按调用方传入的 datetime 原样计算，不做时区转换；跨时区业务请统一传入带时区的时间或在入口归一化。
- 冲突模型为单资源时间重叠，不处理多资源组合约束（如同时占用房间与设备）与缓冲时间规则。
- 爽约风险为透明规则评分，不是机器学习模型；阈值与权重为经验值，上线前应按自身历史数据校准。
- 提醒去重依赖调用方记录已发送档位；本包每次按当前时刻重算待发送队列。

## 变现对接（AI 自动化服务）

- 服务打包：以本包为引擎，为诊所、美容、健身等商家提供“预约提醒 + 爽约防控”自动化服务，按开通费 + 月度运维收费；本包负责排程、提醒节奏、风险名单与日报，商家只需提供预约导出。
- 通道对接：在调用层接短信服务商、微信模板消息或邮件 API，把 due_reminders 队列逐条发送，并把客户回复的确认结果写回状态机，形成闭环。
- 渠道售卖：可将本包连同部署脚本、CSV 模板、日报模板做成数字产品，在 Fiverr、Gumroad 等平台以自动化搭建服务或模板包形式出售。
- 增值升级：高风险名单人工跟进话术、日报自动推送到商家群、爽约率月度复盘报表，都可在本包输出之上叠加收费服务。
- 注意：收益取决于商家真实预约量与执行情况，本包不承诺具体收入或爽约率下降幅度。

## 路线图

- 持久化层：SQLite 存储预约与已发送提醒记录，支持增量导入与去重。
- 通道适配器：短信、微信模板消息、邮件三类发送适配器与失败重试。
- 日历同步：导出 ICS / 对接主流日历双向同步。
- 多资源约束：组合资源占用与服务间缓冲时间规则。
- 风险模型升级：在规则分基础上接入历史数据校准权重。
- 服务化：提供 REST API 与定时任务入口，便于部署为常驻服务。

## License

MIT，见 LICENSE 文件。
