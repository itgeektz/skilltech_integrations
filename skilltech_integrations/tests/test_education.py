"""Trainee <-> Education Student link. Skipped when Education is not installed."""

import frappe

from skilltech.compat import get_test_case_class
from skilltech_integrations.tests.utils import make_org, make_trainee, set_settings, skip_unless

TestCase = get_test_case_class()


class TestEducationLink(TestCase):
	def setUp(self):
		skip_unless(self, "education")
		frappe.set_user("Administrator")
		make_org()
		set_settings(enable_education=1, education_auto_match=1)

	def test_auto_match_by_email_and_manual_link(self):
		email = "pendo.integration@example.com"
		if not frappe.db.exists("Student", {"student_email_id": email}):
			frappe.get_doc({"doctype": "Student", "first_name": "Pendo", "last_name": "Integration", "student_email_id": email,
				"date_of_birth": "2004-05-06"}).insert()
		stu = frappe.db.get_value("Student", {"student_email_id": email})
		t = make_trainee("Pendo", email=email)
		self.assertEqual(frappe.db.get_value("Trainee", t.name, "education_student"), stu)

		from skilltech_integrations.education_link import education_matches, link_education_student, school_history

		self.assertEqual(school_history(t.name)["student"]["name"], stu)
		other = make_trainee("Pendo2")
		self.assertRaises(frappe.ValidationError, link_education_student, other.name, stu)  # already linked
		self.assertEqual(education_matches(other.name), [])
