"""Education app (normal schools) link.

A person can be a pupil in an NGO school (Education app) and later a trainee in
SkillTech. The Trainee keeps a link to their Education Student so both records
can be seen together. Admissions, fees and grades stay in each app.
"""

import frappe
from frappe import _
from frappe.utils import cstr

from skilltech_integrations.partners import active, settings


def _digits(s):
	return "".join(ch for ch in cstr(s) if ch.isdigit())[-9:]


def find_matches(t):
	"""Candidate Education Students for a Trainee, best first."""
	found, seen = [], set()

	def add(rows, reason):
		for r in rows:
			if r.name not in seen:
				seen.add(r.name)
				r.reason = reason
				found.append(r)

	fields = ["name", "student_name", "date_of_birth", "student_email_id", "student_mobile_number"]
	if t.email:
		add(frappe.get_all("Student", filters={"student_email_id": t.email}, fields=fields, limit=5), _("same email"))
	if t.phone and _digits(t.phone):
		add(frappe.get_all("Student", filters={"student_mobile_number": ("like", "%" + _digits(t.phone))}, fields=fields, limit=5), _("same phone"))
	if t.first_name and t.last_name and t.date_of_birth:
		add(frappe.get_all("Student", filters={"first_name": t.first_name, "last_name": t.last_name, "date_of_birth": t.date_of_birth},
			fields=fields, limit=5), _("same name and date of birth"))
	return found


def on_trainee_insert(doc, method=None):
	if not active("education") or not settings().education_auto_match or doc.get("education_student"):
		return
	matches = find_matches(doc)
	# link only when exactly one strong match; otherwise staff choose on the form
	if len(matches) == 1 and matches[0].reason != _("same phone"):
		doc.db_set("education_student", matches[0].name, update_modified=False)


@frappe.whitelist()
def education_matches(trainee):
	t = frappe.get_doc("Trainee", trainee)
	t.check_permission("read")
	if not active("education"):
		return []
	return find_matches(t)


@frappe.whitelist(methods=["POST"])
def link_education_student(trainee, student):
	t = frappe.get_doc("Trainee", trainee)
	t.check_permission("write")
	if not active("education"):
		frappe.throw(_("The Education link is not active on this site."))
	if not frappe.db.exists("Student", student):
		frappe.throw(_("Education Student {0} not found.").format(student))
	other = frappe.db.get_value("Trainee", {"education_student": student, "name": ("!=", trainee)}, "name")
	if other:
		frappe.throw(_("Education Student {0} is already linked to Trainee {1}.").format(student, other))
	t.db_set("education_student", student)
	return student


@frappe.whitelist()
def school_history(trainee):
	"""What the Education app knows about this person (for the Trainee form)."""
	t = frappe.get_doc("Trainee", trainee)
	t.check_permission("read")
	if not active("education") or not t.get("education_student"):
		return {}
	s = frappe.db.get_value("Student", t.education_student, ["name", "student_name", "joining_date", "date_of_leaving", "enabled"], as_dict=True)
	programs = []
	if frappe.db.exists("DocType", "Program Enrollment"):
		programs = frappe.get_all("Program Enrollment", filters={"student": t.education_student, "docstatus": ("<", 2)},
			fields=["program", "academic_year", "enrollment_date"], order_by="enrollment_date desc")
	return {"student": s, "programs": programs}
