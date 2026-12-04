"""HRMS (Frappe HR) link.

SkillTech's Staff Member stays the school's view of a trainer or worker (trades taught,
timetable hours, centre). HRMS's Employee stays the HR record (contract, leave,
attendance, payroll). The link connects them:

Staff Member.employee   <-> Employee (auto-matched by email, or created from the Staff Member)
Employee status "Left"  ->  Staff Member status "Left" (HR is the source of truth for employment)
Staff Member form       ->  "HR record" panel: status, department, designation, leave this year
"""

import frappe
from frappe import _
from frappe.utils import getdate, nowdate

from skilltech_integrations.partners import active, settings

GENDER_MAP = {"Female": "Female", "Male": "Male", "Other": "Other", "Prefer not to say": "Prefer not to say"}


def find_employee(staff):
	email = (staff.get("email") or "").strip()
	if staff.get("user"):
		emp = frappe.db.get_value("Employee", {"user_id": staff.user}, "name")
		if emp:
			return emp
	if email:
		for f in ("company_email", "personal_email", "prefered_email"):
			emp = frappe.db.get_value("Employee", {f: email}, "name")
			if emp:
				return emp
	return None


def on_staff_insert(doc, method=None):
	if not active("hrms") or not settings().hrms_auto_match or doc.get("employee"):
		return
	emp = find_employee(doc)
	if emp and not frappe.db.get_value("Staff Member", {"employee": emp, "name": ("!=", doc.name)}):
		doc.db_set("employee", emp, update_modified=False)


def on_employee_update(doc, method=None):
	"""HR marks someone as Left -> the Staff Member follows."""
	if not active("hrms") or not settings().hrms_sync_left:
		return
	if doc.status != "Left" or not doc.has_value_changed("status"):
		return
	for name in frappe.get_all("Staff Member", filters={"employee": doc.name, "status": ("!=", "Left")}, pluck="name"):
		frappe.db.set_value("Staff Member", name, "status", "Left")


def _gender(value):
	g = GENDER_MAP.get(value or "")
	if g and frappe.db.exists("Gender", g):
		return g
	return frappe.db.get_value("Gender", {}, "name", order_by="name asc")


@frappe.whitelist(methods=["POST"])
def create_employee(staff_member, date_of_birth):
	"""Create the HR Employee from a Staff Member (HR completes the rest in HRMS)."""
	if not active("hrms"):
		frappe.throw(_("The HRMS link is not active on this site."))
	s = frappe.get_doc("Staff Member", staff_member)
	s.check_permission("write")
	if s.get("employee"):
		return s.employee
	company = frappe.db.get_value("School Company", s.school_company, "erpnext_company") if s.school_company else None
	if not company:
		frappe.throw(_("Set the ERPNext Company on School Company {0} first (ERPNext accounting section).").format(s.school_company))
	parts = (s.full_name or "").split()
	emp = frappe.get_doc({
		"doctype": "Employee",
		"first_name": parts[0] if parts else s.name,
		"last_name": " ".join(parts[1:]) or None,
		"company": company,
		"status": "Active",
		"gender": _gender(s.gender),
		"date_of_birth": getdate(date_of_birth),
		"date_of_joining": getdate(s.date_joined or nowdate()),
		"user_id": s.user or None,
		"personal_email": s.email or None,
		"cell_number": s.phone or None,
	})
	emp.insert()
	s.db_set("employee", emp.name)
	return emp.name


@frappe.whitelist()
def hr_summary(staff_member):
	s = frappe.get_doc("Staff Member", staff_member)
	s.check_permission("read")
	if not active("hrms") or not s.get("employee"):
		return {}
	e = frappe.db.get_value("Employee", s.employee, ["name", "employee_name", "status", "department", "designation", "date_of_joining"], as_dict=True)
	if not e:
		return {}
	year_start = getdate(nowdate()).replace(month=1, day=1)
	leave_days = 0
	if frappe.db.exists("DocType", "Leave Application"):
		rows = frappe.get_all("Leave Application", filters={"employee": s.employee, "status": "Approved", "docstatus": 1,
			"from_date": (">=", year_start)}, fields=["total_leave_days"])
		leave_days = sum(r.total_leave_days or 0 for r in rows)
	return {"employee": e, "leave_days_this_year": leave_days}
