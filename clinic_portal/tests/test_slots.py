import unittest
from datetime import time, timedelta

from clinic_portal.utils.slots import fmt, free_slots, overlaps, to_minutes


class TestSlots(unittest.TestCase):
	def test_to_minutes(self):
		self.assertEqual(to_minutes(timedelta(hours=16, minutes=30)), 990)
		self.assertEqual(to_minutes(time(9, 15)), 555)
		self.assertEqual(to_minutes("08:05:00"), 485)
		self.assertEqual(fmt(990), "16:30")

	def test_overlap_edges(self):
		self.assertTrue(overlaps(600, 630, 615, 645))
		self.assertFalse(overlaps(600, 630, 630, 660))  # back-to-back is fine
		self.assertTrue(overlaps(600, 690, 620, 640))  # contained

	def test_free_slots(self):
		candidates = [(960, 990), (990, 1020), (1020, 1050), (1050, 1080)]
		busy = [(990, 1050)]  # a 60-min appointment at 16:30
		self.assertEqual([s["time"] for s in free_slots(candidates, busy)], ["16:00", "17:30"])

	def test_lead_time_and_dedupe(self):
		candidates = [(960, 990), (960, 990), (990, 1020)]
		self.assertEqual([s["time"] for s in free_slots(candidates, [], not_before=970)], ["16:30"])
		self.assertEqual(len(free_slots(candidates, [])), 2)

	def test_time_off_blocks(self):
		candidates = [(840, 870), (870, 900), (1380, 1410)]
		self.assertEqual(free_slots(candidates, [(840, 1380)]), [{"time": "23:00", "end": "23:30"}])
