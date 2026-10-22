import frappe
from frappe import _


def throttle(bucket: str, identity: str, limit: int, seconds: int):
	"""Fixed-window counter in redis. Unlike frappe's @rate_limit it works on a value we have
	already normalized (e.g. the mobile number, so '+966..' and '05..' share one bucket)."""
	key = frappe.cache().make_key(f"clinic_portal:rl:{bucket}:{identity}")
	count = frappe.cache().incrby(key, 1)
	if count == 1:
		frappe.cache().expire(key, seconds)
	if count > limit:
		frappe.throw(
			_("Too many requests. Please try again in a few minutes."), frappe.RateLimitExceededError
		)
