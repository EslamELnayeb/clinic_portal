import unittest

from clinic_portal.utils.phone import mobile_variants, normalize_mobile


class TestNormalizeMobile(unittest.TestCase):
	def test_accepts_saudi_formats(self):
		for raw in ("0535222751", "535222751", "966535222751", "+966 53 522 2751", "00966535222751",
		            "053-522-2751", "٠٥٣٥٢٢٢٧٥١"):
			self.assertEqual(normalize_mobile(raw), "0535222751", raw)

	def test_rejects_non_mobile(self):
		for raw in (None, "", "abc", "0135222751", "05352227", "05352227511", "+201001234567"):
			self.assertIsNone(normalize_mobile(raw), raw)

	def test_variants_cover_stored_formats(self):
		v = mobile_variants("0535222751")
		self.assertIn("0535222751", v)
		self.assertIn("535222751", v)
		self.assertIn("966535222751", v)
		self.assertIn("+966535222751", v)
