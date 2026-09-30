import unittest

from clinic_portal.utils.national_id import id_kind, is_valid_saudi_id, normalize_id


def make_id(prefix9: str) -> str:
	"""Append the check digit to a 9-digit prefix (test helper, mirrors is_valid_saudi_id)."""
	for d in "0123456789":
		if is_valid_saudi_id(prefix9 + d):
			return prefix9 + d
	raise ValueError(prefix9)


class TestNationalId(unittest.TestCase):
	def test_normalize(self):
		self.assertEqual(normalize_id(" 1012 345-678 "), "1012345678")
		self.assertEqual(normalize_id("١٠١٢٣٤٥٦٧٨"), "1012345678")
		self.assertEqual(normalize_id(None), "")

	def test_checksum(self):
		citizen, resident = make_id("101234567"), make_id("212345678")
		self.assertTrue(is_valid_saudi_id(citizen))
		self.assertEqual(id_kind(citizen), "National ID")
		self.assertEqual(id_kind(resident), "Iqama")
		# every other last digit must fail
		for d in "0123456789":
			if citizen[-1] != d:
				self.assertFalse(is_valid_saudi_id(citizen[:-1] + d))

	def test_rejects_bad_shapes(self):
		for bad in ("", "00", "301234567", "3012345678", "10123456789", "10123456a8"):
			self.assertFalse(is_valid_saudi_id(bad), bad)
