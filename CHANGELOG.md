# Changelog

All notable changes to this project are documented here.
The format follows Keep a Changelog; versions follow Semantic Versioning.

## [0.1.0] - 2026-12-09

### Added

- CSV booking import with row-level validation (`importer`).
- Time-slot conflict detection per resource (`scheduler`).
- Reminder rhythm engine: 3 days / 1 day / 2 hours tiers, due and
  upcoming queues (`reminders`).
- Rule-based no-show risk scoring from history, lead time and
  confirmation state (`risk`).
- Confirmation state machine with illegal-transition rejection
  (`state`): pending -> confirmed -> completed / cancelled / no_show.
- Daily report generation with text rendering and dict export
  (`report`).
- Randomized oracle tests comparing every engine against
  brute-force reference implementations.
- Runnable demo in `examples/demo.py`.
