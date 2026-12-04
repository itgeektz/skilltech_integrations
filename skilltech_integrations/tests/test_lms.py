"""SkillTech cohorts and enrolments -> Frappe LMS batches. Skipped when LMS is not installed."""

import frappe

from skilltech.compat import get_test_case_class
from skilltech_integrations.tests.utils import make_org, make_trainee, set_settings, skip_unless

TestCase = get_test_case_class()


def make_course():
	name = frappe.db.get_value("LMS Course", {"title": "Test Electrical basics online"})
	if name:
		return name
	c = frappe.get_doc({"doctype": "LMS Course", "title": "Test Electrical basics online", "short_introduction": "Basics",
		"description": "<p>Basics</p>", "instructors": [{"instructor": "Administrator"}]})
	c.insert()
	return c.name


class TestLMSLink(TestCase):
	def setUp(self):
		skip_unless(self, "lms")
		frappe.set_user("Administrator")
		make_org()
		set_settings(enable_lms=1, lms_auto_enrol=1, lms_scores_as_cats=0)
		self.course = make_course()
		frappe.db.set_value("Trade Level", "Test Electrical-L1", "lms_course", self.course)

	def test_cohort_batch_enrolment_and_progress(self):
		coh = frappe.get_doc({"doctype": "Cohort", "cohort_name": "Test L1 online " + frappe.generate_hash(length=4),
			"trade_level": "Test Electrical-L1", "academic_year": "2099", "campus": "Test Kakuma", "capacity": 30}).insert()
		coh.reload()
		self.assertTrue(coh.lms_batch)
		batch = frappe.get_doc("LMS Batch", coh.lms_batch)
		self.assertEqual([c.course for c in batch.courses], [self.course])

		t = make_trainee("Wanjiru", email="wanjiru.integration@example.com")
		frappe.get_doc({"doctype": "Enrolment", "student": t.name, "cohort": coh.name, "status": "Enrolled",
			"prerequisite_override_reason": "Test"}).insert()
		user = frappe.db.get_value("Trainee", t.name, "user")
		self.assertTrue(user)
		self.assertTrue(frappe.db.exists("LMS Batch Enrollment", {"member": user, "batch": coh.lms_batch}))
		self.assertTrue(frappe.db.exists("LMS Enrollment", {"member": user, "course": self.course}))

		from skilltech_integrations.lms_link import import_quiz_scores_as_cat, learning_summary

		s = learning_summary(t.name)
		self.assertEqual(s["courses"][0]["course"], self.course)

		# LMS scores are NOT CATs unless the school switches it on
		self.assertRaises(frappe.ValidationError, import_quiz_scores_as_cat, coh.name)
		set_settings(lms_scores_as_cats=1)
		cat = frappe.get_doc("CAT Assessment", import_quiz_scores_as_cat(coh.name))
		self.assertEqual(cat.docstatus, 0)
		self.assertEqual([m.student for m in cat.marks], [t.name])

	def test_trainee_without_email_is_skipped_not_blocked(self):
		coh = frappe.get_doc({"doctype": "Cohort", "cohort_name": "Test L1 noemail " + frappe.generate_hash(length=4),
			"trade_level": "Test Electrical-L1", "academic_year": "2099", "campus": "Test Kakuma"}).insert()
		t = make_trainee("Kioko")
		e = frappe.get_doc({"doctype": "Enrolment", "student": t.name, "cohort": coh.name, "status": "Enrolled",
			"prerequisite_override_reason": "Test"}).insert()
		self.assertTrue(e.name)
		self.assertFalse(frappe.db.get_value("Trainee", t.name, "user"))
