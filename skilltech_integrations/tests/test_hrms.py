"""Staff Member <-> HRMS Employee. Skipped when HRMS is not installed."""

import frappe
from frappe.utils import add_days, nowdate

from skilltech.compat import get_test_case_class
from skilltech_integrations.tests.utils import prepare_erpnext, set_settings, skip_unless

TestCase = get_test_case_class()


def make_staff(name, email):
	existing = frappe.db.get_value("Staff Member", {"email": email})
	if existing:
		return frappe.get_doc("Staff Member", existing)
	return frappe.get_doc({"doctype": "Staff Member", "full_name": name, "staff_type": "Teaching", "campus": "Test Kakuma",
		"email": email, "gender": "Female", "date_joined": "2025-01-06"}).insert()


class TestHRMSLink(TestCase):
	def setUp(self):
		skip_unless(self, "hrms")
		frappe.set_user("Administrator")
		self.acc = prepare_erpnext()
		set_settings(enable_hrms=1, hrms_auto_match=1, hrms_sync_left=1)

	def test_match_create_and_left_sync(self):
		email = "grace.hr.integration@example.com"
		emp = frappe.db.get_value("Employee", {"personal_email": email})
		if not emp:
			emp = frappe.get_doc({"doctype": "Employee", "first_name": "Grace", "last_name": "HR", "company": self.acc.company,
				"status": "Active", "gender": "Female", "date_of_birth": "1990-02-03", "date_of_joining": "2024-01-08",
				"personal_email": email}).insert().name
		s = make_staff("Grace HR", email)
		self.assertEqual(frappe.db.get_value("Staff Member", s.name, "employee"), emp)

		from skilltech_integrations.hrms_link import create_employee, hr_summary

		s2 = make_staff("Otieno Trainer", "otieno.hr.integration@example.com")
		emp2 = create_employee(s2.name, "1988-07-09")
		self.assertEqual(frappe.db.get_value("Employee", emp2, "company"), self.acc.company)
		self.assertEqual(frappe.db.get_value("Staff Member", s2.name, "employee"), emp2)
		self.assertEqual(hr_summary(s2.name)["employee"]["name"], emp2)

		e = frappe.get_doc("Employee", emp2)
		e.status = "Left"
		e.relieving_date = add_days(nowdate(), -1)
		e.save()
		self.assertEqual(frappe.db.get_value("Staff Member", s2.name, "status"), "Left")
