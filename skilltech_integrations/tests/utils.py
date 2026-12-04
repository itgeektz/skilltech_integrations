"""Shared test data. Reuses SkillTech's own organisation fixtures."""

import frappe
from frappe.utils import now_datetime, nowdate

ERP_COMPANY = "SkillTech Test KE"
ABBR = "STKT"


def skip_unless(test, app):
	if app not in frappe.get_installed_apps():
		test.skipTest(f"{app} is not installed on this site")


def set_settings(**values):
	s = frappe.get_doc("SkillTech Integration Settings")
	s.update(values)
	s.save(ignore_permissions=True)
	frappe.clear_document_cache("SkillTech Integration Settings", "SkillTech Integration Settings")


def make_org():
	from skilltech.tests.test_end_to_end import make_org as st_make_org

	return st_make_org()


def make_trainee(first, email=None, campus="Test Kakuma"):
	name = frappe.db.get_value("Trainee", {"first_name": first, "last_name": "Integration"})
	if name:
		return frappe.get_doc("Trainee", name)
	return frappe.get_doc({"doctype": "Trainee", "first_name": first, "last_name": "Integration", "campus": campus,
		"phone": "0722" + str(abs(hash(first)) % 1000000).zfill(6), "email": email, "date_of_birth": "2004-05-06",
		"gender": "Female"}).insert()


def prepare_erpnext():
	"""A KES company with a fiscal year and the accounts SkillTech posts to (test sites only)."""
	from frappe.desk.page.setup_wizard.setup_wizard import setup_complete

	year = now_datetime().year
	if not frappe.db.a_row_exists("Company"):
		# same as ERPNext's own before_tests, but a Kenyan shilling company
		setup_complete({
			"currency": "KES", "full_name": "Test User", "company_name": ERP_COMPANY, "timezone": "Africa/Nairobi",
			"company_abbr": ABBR, "industry": "Education", "country": "Kenya",
			"fy_start_date": f"{year}-01-01", "fy_end_date": f"{year}-12-31", "language": "english",
			"company_tagline": "Testing", "email": "test@skilltech.test", "password": "test", "chart_of_accounts": "Standard",
		})
	if not frappe.db.exists("Company", ERP_COMPANY):
		frappe.get_doc({"doctype": "Company", "company_name": ERP_COMPANY, "abbr": ABBR, "default_currency": "KES",
			"country": "Kenya", "create_chart_of_accounts_based_on": "Standard Template", "chart_of_accounts": "Standard"}).insert()
	if not frappe.db.get_value("Fiscal Year", {"year_start_date": ("<=", nowdate()), "year_end_date": (">=", nowdate())}):
		frappe.get_doc({"doctype": "Fiscal Year", "year": str(year), "year_start_date": f"{year}-01-01",
			"year_end_date": f"{year}-12-31"}).insert()
	bank_parent = frappe.db.get_value("Account", {"company": ERP_COMPANY, "account_type": "Bank", "is_group": 1}) or \
		frappe.db.get_value("Account", {"company": ERP_COMPANY, "account_name": "Bank Accounts", "is_group": 1})
	mpesa = frappe.db.get_value("Account", {"company": ERP_COMPANY, "account_name": "M-Pesa Paybill"})
	if not mpesa:
		mpesa = frappe.get_doc({"doctype": "Account", "account_name": "M-Pesa Paybill", "parent_account": bank_parent,
			"company": ERP_COMPANY, "account_type": "Bank", "account_currency": "KES"}).insert().name
	bank = frappe.db.get_value("Account", {"company": ERP_COMPANY, "account_name": "School Bank"})
	if not bank:
		bank = frappe.get_doc({"doctype": "Account", "account_name": "School Bank", "parent_account": bank_parent,
			"company": ERP_COMPANY, "account_type": "Bank", "account_currency": "KES"}).insert().name
	cash = frappe.db.get_value("Company", ERP_COMPANY, "default_cash_account") or \
		frappe.db.get_value("Account", {"company": ERP_COMPANY, "account_type": "Cash", "is_group": 0})
	income = frappe.db.get_value("Company", ERP_COMPANY, "default_income_account") or \
		frappe.db.get_value("Account", {"company": ERP_COMPANY, "root_type": "Income", "is_group": 0})
	make_org()
	sc = frappe.get_doc("School Company", "Test NGO Kenya")
	sc.update({"erpnext_company": ERP_COMPANY, "erpnext_income_account": income, "erpnext_mpesa_account": mpesa,
		"erpnext_cash_account": cash, "erpnext_bank_account": bank})
	sc.save()
	return frappe._dict(company=ERP_COMPANY, mpesa=mpesa, bank=bank, cash=cash, income=income)
