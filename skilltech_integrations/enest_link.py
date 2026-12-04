"""enest_stock (movable property custody) link.

SkillTech's Resource Issue records which trainee or staff member has a tool. enest_stock's
Movable Property Custody Request moves the same item between warehouses through its own
approval workflow. The link creates DRAFT custody requests from SkillTech, so enest's
approvals stay in charge; SkillTech never submits them.

Training Resource  -> ERPNext Item + store warehouse
Training Centre    -> custody warehouse (where items held by people of that centre are tracked)
Resource Issue     -> "Create custody request" (issue) and, once it is Received, "Create custody return"
"""

import frappe
from frappe import _
from frappe.utils import cint, flt, nowdate

from skilltech_integrations.partners import active

REQUEST = "Movable Property Custody Request"
CONDITION = {"Good": "Good", "Damaged": "Damaged", "Lost": "Missing"}


def _receiver(issue):
	if issue.issued_to_type == "Staff Member" and issue.staff_member:
		return frappe.db.get_value("Staff Member", issue.staff_member, "user")
	if issue.student:
		return frappe.db.get_value("Trainee", issue.student, "user")
	return None


def _context(issue):
	res = frappe.get_doc("Training Resource", issue.resource)
	missing = []
	if not res.get("erpnext_item"):
		missing.append(_("ERPNext Item on Training Resource {0}").format(res.name))
	if not res.get("store_warehouse"):
		missing.append(_("Store warehouse on Training Resource {0}").format(res.name))
	custody = frappe.db.get_value("Training Centre", issue.campus, "custody_warehouse") if issue.campus else None
	if not custody:
		missing.append(_("Custody warehouse on Training Centre {0}").format(issue.campus))
	company = frappe.db.get_value("School Company", issue.school_company, "erpnext_company") if issue.school_company else None
	if not company:
		missing.append(_("ERPNext Company on School Company {0}").format(issue.school_company))
	if missing:
		frappe.throw(_("Set these first:") + "<br>" + "<br>".join(missing))
	return res, custody, company


@frappe.whitelist(methods=["POST"])
def create_custody_request(resource_issue):
	if not active("enest_stock"):
		frappe.throw(_("The enest_stock link is not active on this site."))
	issue = frappe.get_doc("Resource Issue", resource_issue)
	issue.check_permission("write")
	if issue.get("custody_request"):
		return issue.custody_request
	res, custody, company = _context(issue)
	qty = flt(issue.quantity) or 1
	tag = res.get("serial_or_asset_no") if qty == 1 else None
	req = frappe.get_doc({
		"doctype": REQUEST,
		"company": company,
		"posting_date": issue.issue_date or nowdate(),
		"required_by": issue.due_date,
		"source_warehouse": res.store_warehouse,
		"target_warehouse": custody,
		"requested_by": frappe.session.user,
		"received_by": _receiver(issue),
		"items": [{"item_code": res.erpnext_item, "qty": qty, "unit_tag": tag}],
	})
	req.insert()
	issue.db_set("custody_request", req.name)
	return req.name


@frappe.whitelist(methods=["POST"])
def create_custody_return(resource_issue):
	if not active("enest_stock"):
		frappe.throw(_("The enest_stock link is not active on this site."))
	issue = frappe.get_doc("Resource Issue", resource_issue)
	issue.check_permission("write")
	if issue.get("custody_return"):
		return issue.custody_return
	if not issue.get("custody_request"):
		frappe.throw(_("Create the custody request first."))
	against = frappe.get_doc(REQUEST, issue.custody_request)
	if against.docstatus != 1:
		frappe.throw(_("Custody request {0} has not been received yet ({1}).").format(against.name, against.get("workflow_state") or _("draft")))
	condition = CONDITION.get(issue.return_condition or "Good", "Good")
	ret = frappe.get_doc({
		"doctype": REQUEST,
		"is_return": 1,
		"return_against": against.name,
		"company": against.company,
		"posting_date": issue.return_date or nowdate(),
		"source_warehouse": against.target_warehouse,
		"target_warehouse": against.source_warehouse,
		"requested_by": frappe.session.user,
		"received_by": against.requested_by,
		"items": [{"item_code": r.item_code, "qty": r.qty, "unit_tag": r.unit_tag, "condition_flag": condition} for r in against.items],
	})
	ret.insert()
	issue.db_set("custody_return", ret.name)
	return ret.name


@frappe.whitelist()
def custody_status(resource_issue):
	issue = frappe.get_doc("Resource Issue", resource_issue)
	issue.check_permission("read")
	if not active("enest_stock"):
		return {}
	out = {}
	for key in ("custody_request", "custody_return"):
		name = issue.get(key)
		if name and frappe.db.exists(REQUEST, name):
			d = frappe.db.get_value(REQUEST, name, ["name", "docstatus", "workflow_state"], as_dict=True)
			d.state = d.workflow_state or {0: _("Draft"), 1: _("Received"), 2: _("Cancelled")}[cint(d.docstatus)]
			out[key] = d
	return out
