"""Frappe LMS (online learning) link.

Trade Level.lms_course  ->  each Cohort of that level gets an LMS Batch with that course
Enrolment (Enrolled)    ->  the trainee (their own login) joins the batch and the course
Trainee form            ->  "Online learning" shows course progress and quiz results from LMS
Optional                ->  import LMS quiz results as a CAT (setting "LMS scores as CATs", off by default)
"""

import frappe
from frappe import _
from frappe.utils import add_days, flt, getdate, nowdate

from skilltech_integrations.partners import active, settings


def _course_for_level(trade_level):
	return frappe.db.get_value("Trade Level", trade_level, "lms_course") if trade_level else None


def ensure_batch(cohort_name):
	cohort = frappe.get_doc("Cohort", cohort_name)
	course = _course_for_level(cohort.trade_level)
	if not course:
		return None
	if cohort.get("lms_batch") and frappe.db.exists("LMS Batch", cohort.lms_batch):
		batch = frappe.get_doc("LMS Batch", cohort.lms_batch)
		if not any(c.course == course for c in batch.courses):
			batch.append("courses", {"course": course})
			batch.flags.ignore_permissions = True
			batch.save()
		return batch.name
	start = getdate(cohort.start_date or nowdate())
	end = getdate(cohort.end_date) if cohort.end_date else add_days(start, 365)
	text = _("{0} - {1} at {2}").format(cohort.cohort_name, cohort.trade_level, cohort.campus)
	batch = frappe.get_doc({
		"doctype": "LMS Batch",
		"title": cohort.cohort_name[:140],
		"start_date": start,
		"end_date": end,
		"start_time": "08:00:00",
		"end_time": "17:00:00",
		"description": text,
		"batch_details": "<p>{0}</p>".format(frappe.utils.escape_html(text)),
		"medium": "Offline",
		"published": 0,
		"seat_count": cohort.capacity or 0,
		"courses": [{"course": course}],
	})
	batch.flags.ignore_permissions = True
	batch.flags.ignore_mandatory = True
	batch.insert()
	cohort.db_set("lms_batch", batch.name, update_modified=False)
	return batch.name


def ensure_user(trainee):
	t = frappe.get_doc("Trainee", trainee)
	if t.user:
		user = t.user
	elif t.email:
		user = t.create_portal_user()
	else:
		return None
	for role in ("LMS Student",):
		if frappe.db.exists("Role", role) and role not in frappe.get_roles(user):
			frappe.get_doc("User", user).add_roles(role)
	return user


def enrol(trainee, cohort):
	batch = ensure_batch(cohort)
	if not batch:
		return None
	user = ensure_user(trainee)
	if not user:
		frappe.msgprint(_("{0} has no email address, so no online-learning login was created.").format(trainee), indicator="orange", alert=True)
		return None
	if not frappe.db.exists("LMS Batch Enrollment", {"member": user, "batch": batch}):
		be = frappe.get_doc({"doctype": "LMS Batch Enrollment", "member": user, "batch": batch})
		be.flags.ignore_permissions = True
		be.insert()
	for row in frappe.get_all("Batch Course", filters={"parent": batch, "parenttype": "LMS Batch"}, pluck="course"):
		if not frappe.db.exists("LMS Enrollment", {"member": user, "course": row}):
			e = frappe.get_doc({"doctype": "LMS Enrollment", "member": user, "course": row, "member_type": "Student",
				"role": "Member", "enrollment_from_batch": batch})
			e.flags.ignore_permissions = True
			e.insert()
	return batch


def on_cohort_update(doc, method=None):
	if active("lms") and _course_for_level(doc.trade_level):
		ensure_batch(doc.name)


def on_enrolment_change(doc, method=None):
	if not active("lms") or not settings().lms_auto_enrol or doc.status != "Enrolled":
		return
	if not _course_for_level(doc.trade_level):
		return
	enrol(doc.student, doc.cohort)


@frappe.whitelist()
def learning_summary(trainee):
	"""Course progress and quiz results for the Trainee form."""
	frappe.get_doc("Trainee", trainee).check_permission("read")
	if not active("lms"):
		return {"active": False}
	user = frappe.db.get_value("Trainee", trainee, "user")
	if not user:
		return {"active": True, "user": None, "courses": [], "quizzes": []}
	courses = frappe.get_all("LMS Enrollment", filters={"member": user}, fields=["course", "progress", "enrollment_from_batch"],
		order_by="creation desc")
	for c in courses:
		c.title = frappe.db.get_value("LMS Course", c.course, "title")
	quizzes = frappe.get_all("LMS Quiz Submission", filters={"member": user},
		fields=["quiz_title", "course", "score", "score_out_of", "percentage", "passing_percentage", "creation"], order_by="creation desc", limit=50)
	return {"active": True, "user": user, "courses": courses, "quizzes": quizzes}


@frappe.whitelist(methods=["POST"])
def import_quiz_scores_as_cat(cohort, term="Term 1"):
	"""Only when the setting 'LMS scores as CATs' is on: one draft CAT with each trainee's average quiz %."""
	if not active("lms"):
		frappe.throw(_("LMS is not active on this site."))
	if not settings().lms_scores_as_cats:
		frappe.throw(_("Importing LMS scores as CATs is switched off in SkillTech Integration Settings."))
	c = frappe.get_doc("Cohort", cohort)
	c.check_permission("write")
	course = _course_for_level(c.trade_level)
	cat = frappe.new_doc("CAT Assessment")
	cat.update({"cohort": cohort, "term": term, "unit_code": "LMS", "max_marks": 100,
		"cat_no": (frappe.db.count("CAT Assessment", {"cohort": cohort, "term": term}) or 0) + 1})
	for e in frappe.get_all("Enrolment", filters={"cohort": cohort, "status": "Enrolled"}, fields=["name", "student", "student_name"], order_by="student_name asc"):
		user = frappe.db.get_value("Trainee", e.student, "user")
		scores = frappe.get_all("LMS Quiz Submission", filters={"member": user, "course": course}, pluck="percentage") if user else []
		cat.append("marks", {"student": e.student, "student_name": e.student_name, "enrolment": e.name,
			"marks": round(sum(flt(s) for s in scores) / len(scores), 1) if scores else 0, "absent": 0 if scores else 1})
	cat.insert()
	return cat.name
