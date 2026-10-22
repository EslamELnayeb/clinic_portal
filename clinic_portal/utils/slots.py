"""Slot arithmetic. Times are integer minutes after midnight. Pure python, no frappe import."""

from __future__ import annotations

from datetime import time, timedelta


def to_minutes(value) -> int:
	"""timedelta / time / 'HH:MM[:SS]' -> minutes after midnight."""
	if isinstance(value, timedelta):
		return int(value.total_seconds() // 60)
	if isinstance(value, time):
		return value.hour * 60 + value.minute
	parts = str(value).split(":")
	return int(parts[0]) * 60 + int(parts[1])


def fmt(minutes: int) -> str:
	return f"{minutes // 60:02d}:{minutes % 60:02d}"


def overlaps(a_start: int, a_end: int, b_start: int, b_end: int) -> bool:
	return a_start < b_end and a_end > b_start


def free_slots(candidates, busy, not_before: int | None = None) -> list[dict]:
	"""Filter candidate slots.

	:param candidates: iterable of (start, end) minutes, as produced by the doctor's schedule
	:param busy: iterable of (start, end) minutes (appointments, time off)
	:param not_before: drop slots that start before this minute (lead time for today)
	"""
	busy = list(busy)
	result = []
	seen = set()
	for start, end in sorted(candidates):
		if start in seen:
			continue
		if not_before is not None and start < not_before:
			continue
		if any(overlaps(start, end, b_start, b_end) for b_start, b_end in busy):
			continue
		seen.add(start)
		result.append({"time": fmt(start), "end": fmt(end)})
	return result
