"""SkillTech keeps working when partner links are off (the situation on sites without ERPNext / LMS / Education)."""

import frappe
from frappe.utils import nowdate

from skilltech.compat import get_test_case_class
from skilltech_integrations import partners
from skilltech_integrations.install import partner_fields
from skilltech_integrations.tests.utils import make_org, make_trainee, set_settings

TestCase = get_test_case_class()


class TestWithoutPartners(TestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		make_org()

	def tearDown(self):
		set_settings(enable_erpnext_accounting=1, enable_lms=1, enable_education=1)

	def test_fields_follow_installed_apps(self):
		for app, fields in partner_fields().items():
			for doctype, dfs in fields.items():
				exists = bool(frappe.db.exists("Custom Field", {"dt": doctype, "fieldname": dfs[0]["fieldname"]}))
				self.assertEqual(exists, partners.installed(app), f"{app} field on {doctype}")

	def test_fees_work_with_links_off(self):
		set_settings(enable_erpnext_accounting=0, enable_lms=0, enable_education=0)
		for app in partners.PARTNERS:
			self.assertFalse(partners.active(app))
		t = make_trainee("Baraka")
		fs = frappe.db.get_value("Fee Package", {"structure_name": "Test L1 fees"})
		inv = frappe.get_doc({"doctype": "Fee Invoice", "payer_type": "Student", "student": t.name, "fee_structure": fs,
			"campus": t.campus, "posting_date": nowdate()}).insert()
		inv.submit()
		p = frappe.get_doc({"doctype": "Fee Payment", "payer_type": "Student", "fee_invoice": inv.name, "payment_date": nowdate(),
			"channel": "Cash", "amount": 1000}).insert()
		p.submit()
		self.assertEqual(frappe.db.get_value("Fee Invoice", inv.name, "status"), "Partly Paid")
		self.assertFalse(frappe.db.get_value("Fee Invoice", inv.name, "erpnext_sales_invoice") if partners.installed("erpnext") else None)
