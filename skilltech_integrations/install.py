"""Add / remove the partner-specific fields on SkillTech forms.

Fields that link to ERPNext, LMS or Education DocTypes exist only on sites where
that app is installed, so SkillTech keeps working without any of them.
"""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from skilltech_integrations.partners import PARTNERS, installed

MARK = "skilltech_integrations"  # stored in Custom Field.module-like tag (description prefix) to find our fields


def _ro(fieldname, label, options, insert_after, **kw):
	d = {"fieldname": fieldname, "label": label, "fieldtype": "Link", "options": options, "insert_after": insert_after,
		"read_only": 1, "no_copy": 1, "translatable": 0}
	d.update(kw)
	return d


def partner_fields():
	return {
		"erpnext": {
			"School Company": [
				{"fieldname": "erpnext_section", "label": "ERPNext accounting", "fieldtype": "Section Break", "insert_after": "address", "collapsible": 0},
				{"fieldname": "erpnext_company", "label": "ERPNext Company", "fieldtype": "Link", "options": "Company", "insert_after": "erpnext_section",
					"description": "Its default currency must be the same as this company's currency"},
				{"fieldname": "erpnext_income_account", "label": "Fee income account", "fieldtype": "Link", "options": "Account", "insert_after": "erpnext_company"},
				{"fieldname": "erpnext_cost_center", "label": "Cost center", "fieldtype": "Link", "options": "Cost Center", "insert_after": "erpnext_income_account"},
				{"fieldname": "erpnext_column", "fieldtype": "Column Break", "insert_after": "erpnext_cost_center"},
				{"fieldname": "erpnext_mpesa_account", "label": "M-Pesa / mobile money account", "fieldtype": "Link", "options": "Account", "insert_after": "erpnext_column"},
				{"fieldname": "erpnext_cash_account", "label": "Cash account", "fieldtype": "Link", "options": "Account", "insert_after": "erpnext_mpesa_account"},
				{"fieldname": "erpnext_bank_account", "label": "Bank account", "fieldtype": "Link", "options": "Account", "insert_after": "erpnext_cash_account"},
			],
			"Trainee": [_ro("erpnext_customer", "ERPNext Customer", "Customer", "exit_reason")],
			"Applicant": [_ro("erpnext_customer", "ERPNext Customer", "Customer", "duplicate_reason")],
			"Sponsor": [_ro("erpnext_customer", "ERPNext Customer", "Customer", "grant_reference")],
			"Fee Invoice": [
				_ro("erpnext_sales_invoice", "ERPNext Sales Invoice", "Sales Invoice", "base_grand_total", allow_on_submit=1),
				_ro("erpnext_sponsor_invoice", "ERPNext Sponsor Invoice", "Sales Invoice", "erpnext_sales_invoice", allow_on_submit=1),
			],
			"Fee Payment": [_ro("erpnext_payment_entry", "ERPNext Payment Entry", "Payment Entry", "receipt_sent", allow_on_submit=1)],
		},
		"lms": {
			"Trade Level": [
				{"fieldname": "lms_section", "label": "Online learning (LMS)", "fieldtype": "Section Break", "insert_after": "min_attendance_pct"},
				{"fieldname": "lms_course", "label": "LMS Course", "fieldtype": "Link", "options": "LMS Course", "insert_after": "lms_section",
					"description": "Trainees of this level are enrolled in this online course"},
			],
			"Cohort": [_ro("lms_batch", "LMS Batch", "LMS Batch", "end_date")],
		},
		"hrms": {
			"Staff Member": [
				{"fieldname": "employee", "label": "HR Employee", "fieldtype": "Link", "options": "Employee",
					"insert_after": "user", "no_copy": 1, "description": "Same person's Employee record in HRMS"},
			],
		},
		"enest_stock": {
			"Training Resource": [
				{"fieldname": "stock_section", "label": "Stock and custody (enest_stock)", "fieldtype": "Section Break", "insert_after": "serial_or_asset_no"},
				{"fieldname": "erpnext_item", "label": "ERPNext Item", "fieldtype": "Link", "options": "Item", "insert_after": "stock_section"},
				{"fieldname": "store_warehouse", "label": "Store warehouse", "fieldtype": "Link", "options": "Warehouse", "insert_after": "erpnext_item",
					"description": "Where the item is kept when nobody has it"},
			],
			"Training Centre": [
				{"fieldname": "custody_warehouse", "label": "Custody warehouse (enest_stock)", "fieldtype": "Link", "options": "Warehouse",
					"insert_after": "campus_manager", "description": "Tracks items held by trainees and staff of this centre"},
			],
			"Resource Issue": [
				_ro("custody_request", "Custody request", "Movable Property Custody Request", "return_condition"),
				_ro("custody_return", "Custody return", "Movable Property Custody Request", "custody_request"),
			],
		},
		"education": {
			"Trainee": [
				{"fieldname": "education_student", "label": "Education Student", "fieldtype": "Link", "options": "Student",
					"insert_after": "exit_reason", "no_copy": 1,
					"description": "Same person's record in the Education app (normal school)"},
			],
		},
	}


def before_install():
	from skilltech.install import check_name_clashes

	check_name_clashes("skilltech_integrations")


def sync_partner_fields():
	"""Create fields for installed partners, remove fields of partners that are gone."""
	for app, fields in partner_fields().items():
		if installed(app):
			create_custom_fields(fields, update=True)
		else:
			remove_fields(fields)


def remove_fields(fields):
	for doctype, dfs in fields.items():
		for df in dfs:
			name = frappe.db.get_value("Custom Field", {"dt": doctype, "fieldname": df["fieldname"]})
			if name:
				frappe.delete_doc("Custom Field", name, ignore_permissions=True, force=True)


def after_app_install(app_name):
	if app_name in PARTNERS:
		create_custom_fields(partner_fields()[app_name], update=True)


def before_app_uninstall(app_name):
	if app_name in PARTNERS:
		remove_fields(partner_fields()[app_name])
