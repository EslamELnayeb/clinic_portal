"""Saudi mobile number helpers. Pure python (no frappe import) so they are unit-testable anywhere."""

from __future__ import annotations

import re

_MOBILE_RE = re.compile(r"^(?:\+?966|00966|0)?(5\d{8})$")
_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def normalize_mobile(value) -> str | None:
	"""Return the number as 05XXXXXXXX, or None if it is not a Saudi mobile.

	Accepts 05.., 5.., 9665.., +9665.., 009665.., spaces/dashes/brackets and Arabic-Indic digits.
	"""
	if value is None:
		return None
	digits = re.sub(r"[\s\-()]", "", str(value).translate(_ARABIC_DIGITS))
	match = _MOBILE_RE.match(digits)
	return f"0{match.group(1)}" if match else None


def mobile_variants(mobile: str) -> list[str]:
	"""All spellings of a normalized mobile that may be stored in Customer.cell_phone."""
	core = mobile[1:]  # 5XXXXXXXX
	return [f"0{core}", core, f"966{core}", f"+966{core}", f"00966{core}", f"+966 {core}"]
