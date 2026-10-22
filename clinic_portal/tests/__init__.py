import unittest

import frappe


class FrappeTestCase(unittest.TestCase):
	"""Frappe 13 has no frappe.tests.utils.FrappeTestCase: same contract, roll back after each class."""

	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		frappe.db.rollback()

	@classmethod
	def tearDownClass(cls):
		frappe.db.rollback()
		super().tearDownClass()
