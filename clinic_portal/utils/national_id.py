"""Saudi National ID / Iqama helpers. Pure python (no frappe import) so they are unit-testable."""

from __future__ import annotations

import re

_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def normalize_id(value) -> str:
	"""Digits only (Arabic-Indic digits converted, spaces/dashes dropped). May still be invalid."""
	if value is None:
		return ""
	return re.sub(r"[^0-9]", "", str(value).translate(_ARABIC_DIGITS))


def is_valid_saudi_id(value: str) -> bool:
	"""10 digits, starts with 1 (citizen) or 2 (resident / Iqama), Luhn-style check digit."""
	if len(value) != 10 or not value.isdigit() or value[0] not in "12":
		return False
	total = 0
	for i, ch in enumerate(value):
		d = int(ch)
		if i % 2 == 0:
			d *= 2
			total += d // 10 + d % 10
		else:
			total += d
	return total % 10 == 0


def id_kind(value: str) -> str | None:
	return {"1": "National ID", "2": "Iqama"}.get(value[:1]) if is_valid_saudi_id(value) else None
