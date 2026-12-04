"""Post SkillTech fees to ERPNext accounts.

Fee Invoice (submit)  -> ERPNext Sales Invoice for the payer (instalments become the payment schedule)
                         + a separate Sales Invoice to the Sponsor for the sponsored part
Fee Payment (submit)  -> ERPNext Payment Entry against that Sales Invoice
                         (M-Pesa -> M-Pesa account, Cash -> cash account, Bank -> bank account)
Cancel on either side -> the ERPNext document is cancelled too.

Posting happens in the same transaction: if ERPNext rejects it, the SkillTech
document is not submitted, so the two never disagree.
"""

import frappe
from frappe import _
from frappe.utils import flt, getdate, nowdate

from skilltech_integrations.partners import active, settings

ITEM_PREFIX = "STK-"
MOBILE_CHANNELS = ("M-Pesa Paybill / Till", "M-Pesa STK Push", "Airtel Money", "MTN MoMo", "Other mobile money")


# ------------------------------------------------------------------ setup helpers
def is_mapped(school_company):
	"""School Companies without an ERPNext Company are simply not posted (e.g. ERPNext installed only for HRMS)."""
	return bool(school_company and frappe.db.get_value("School Company", school_company, "erpnext_company"))


def company_map(school_company):
	sc = frappe.get_doc("School Company", school_company)
	m = frappe._dict(
		company=sc.get("erpnext_company"),
		income_account=sc.get("erpnext_income_account"),
		cost_center=sc.get("erpnext_cost_center"),
		mpesa_account=sc.get("erpnext_mpesa_account"),
		cash_account=sc.get("erpnext_cash_account"),
		bank_account=sc.get("erpnext_bank_account"),
		currency=sc.currency,
	)
	if not m.company:
		frappe.throw(_("Set the ERPNext Company on School Company {0} (ERPNext accounting section), or switch off ERPNext accounting in SkillTech Integration Settings.").format(school_company))
	company_currency = frappe.get_cached_value("Company", m.company, "default_currency")
	if company_currency != m.currency:
		frappe.throw(_("ERPNext Company {0} uses {1} but School Company {2} bills in {3}. Use an ERPNext company with the same currency.").format(
			m.company, company_currency, school_company, m.currency))
	if not m.income_account:
		m.income_account = frappe.get_cached_value("Company", m.company, "default_income_account")
	if not m.cost_center:
		m.cost_center = frappe.get_cached_value("Company", m.company, "cost_center")
	if not m.income_account:
		frappe.throw(_("Set a fee income account on School Company {0}.").format(school_company))
	return m


def _first_existing(doctype, *names):
	for n in names:
		if n and frappe.db.exists(doctype, n):
			return n
	return frappe.db.get_value(doctype, {"is_group": 1}, "name", order_by="lft asc") if frappe.get_meta(doctype).has_field("is_group") else None


def ensure_customer(name, customer_type="Individual"):
	s = settings()
	existing = frappe.db.get_value("Customer", {"customer_name": name}, "name")
	if existing:
		return existing
	c = frappe.get_doc({
		"doctype": "Customer",
		"customer_name": name,
		"customer_type": customer_type,
		"customer_group": _first_existing("Customer Group", s.erpnext_customer_group, "Individual", "All Customer Groups"),
		"territory": _first_existing("Territory", s.erpnext_territory, "All Territories"),
	})
	c.flags.ignore_permissions = True
	c.insert()
	return c.name


def customer_for_invoice(inv):
	"""Customer of the payer, created once and remembered on the Trainee / Applicant."""
	if inv.student:
		cust = frappe.db.get_value("Trainee", inv.student, "erpnext_customer")
		if not cust and inv.applicant:
			cust = frappe.db.get_value("Applicant", inv.applicant, "erpnext_customer")
		if not cust:
			cust = ensure_customer("{0} ({1})".format(inv.payer_name, inv.student))
		frappe.db.set_value("Trainee", inv.student, "erpnext_customer", cust, update_modified=False)
		return cust
	cust = frappe.db.get_value("Applicant", inv.applicant, "erpnext_customer")
	if not cust:
		cust = ensure_customer("{0} ({1})".format(inv.payer_name, inv.applicant))
		frappe.db.set_value("Applicant", inv.applicant, "erpnext_customer", cust, update_modified=False)
	return cust


def ensure_item(component):
	code = ITEM_PREFIX + frappe.scrub(component).upper().replace("_", "-")[:120]
	if frappe.db.exists("Item", code):
		return code
	s = settings()
	uom = "Nos" if frappe.db.exists("UOM", "Nos") else None
	if not uom:
		frappe.get_doc({"doctype": "UOM", "uom_name": "Nos"}).insert(ignore_permissions=True)
		uom = "Nos"
	it = frappe.get_doc({
		"doctype": "Item",
		"item_code": code,
		"item_name": component[:140],
		"item_group": _first_existing("Item Group", s.erpnext_item_group, "Services", "All Item Groups"),
		"stock_uom": uom,
		"is_stock_item": 0,
		"include_item_in_manufacturing": 0,
		"description": _("SkillTech fee component: {0}").format(component),
	})
	it.flags.ignore_permissions = True
	it.insert()
	return code


def ensure_mode_of_payment(name, mop_type, company, account):
	if not frappe.db.exists("Mode of Payment", name):
		frappe.get_doc({"doctype": "Mode of Payment", "mode_of_payment": name, "type": mop_type}).insert(ignore_permissions=True)
	mop = frappe.get_doc("Mode of Payment", name)
	if account and not any(a.company == company for a in mop.accounts):
		mop.append("accounts", {"company": company, "default_account": account})
		mop.flags.ignore_permissions = True
		mop.save()
	return name


# ------------------------------------------------------------------ invoices
def _sales_invoice(company, customer, posting_date, currency, lines, m, remarks, schedule=None, discount=0):
	si = frappe.new_doc("Sales Invoice")
	si.update({
		"company": company,
		"customer": customer,
		"posting_date": posting_date,
		"set_posting_time": 1,
		"currency": currency,
		"conversion_rate": 1,
		"disable_rounded_total": 1,
		"remarks": remarks,
	})
	for desc, amount in lines:
		if flt(amount) <= 0:
			continue
		si.append("items", {"item_code": ensure_item(desc), "qty": 1, "rate": flt(amount), "income_account": m.income_account,
			"cost_center": m.cost_center})
	if discount:
		si.apply_discount_on = "Grand Total"
		si.discount_amount = flt(discount)
	if schedule:
		si.due_date = max(r["due_date"] for r in schedule)
		for r in schedule:
			si.append("payment_schedule", r)
	else:
		si.due_date = posting_date
	si.flags.ignore_permissions = True
	si.set_missing_values()
	si.insert()
	si.submit()
	return si


def on_fee_invoice_submit(doc, method=None):
	if not active("erpnext") or not is_mapped(doc.school_company):
		return
	m = company_map(doc.school_company)
	posting = getdate(doc.posting_date)
	lines = [(r.component, r.amount) for r in doc.items]
	sponsored = flt(doc.sponsor_amount) if doc.sponsor and settings().post_sponsor_invoices else 0
	total = flt(doc.grand_total)
	schedule = []
	if total > 0 and doc.instalments:
		amounts = [flt(r.amount) for r in doc.instalments if flt(r.amount) > 0]
		dues = [max(getdate(r.due_date or posting), posting) for r in doc.instalments if flt(r.amount) > 0]
		running = 0.0
		for i, (amt, due) in enumerate(zip(amounts, dues)):
			portion = round(amt * 100.0 / total, 6) if i < len(amounts) - 1 else round(100 - running, 6)
			running += portion
			schedule.append({"due_date": due, "invoice_portion": portion, "payment_amount": amt})
	si = _sales_invoice(m.company, customer_for_invoice(doc), posting, doc.currency, lines, m,
		_("SkillTech {0}").format(doc.name), schedule, discount=flt(doc.discount_amount) + flt(doc.sponsor_amount))
	if abs(flt(si.grand_total) - total) > 0.01:
		frappe.throw(_("ERPNext total {0} differs from the fee invoice total {1}.").format(si.grand_total, total))
	doc.db_set("erpnext_sales_invoice", si.name)
	if sponsored > 0:
		sponsor_customer = frappe.db.get_value("Sponsor", doc.sponsor, "erpnext_customer") or ensure_customer(doc.sponsor, "Company")
		frappe.db.set_value("Sponsor", doc.sponsor, "erpnext_customer", sponsor_customer, update_modified=False)
		ssi = _sales_invoice(m.company, sponsor_customer, posting, doc.currency, [(_("Sponsored fees"), sponsored)], m,
			_("SkillTech {0} - sponsored part for {1}").format(doc.name, doc.payer_name))
		doc.db_set("erpnext_sponsor_invoice", ssi.name)


def _cancel(doctype, name):
	if name and frappe.db.get_value(doctype, name, "docstatus") == 1:
		d = frappe.get_doc(doctype, name)
		d.flags.ignore_permissions = True
		d.cancel()


def on_fee_invoice_cancel(doc, method=None):
	if not active("erpnext"):
		return
	_cancel("Sales Invoice", doc.get("erpnext_sponsor_invoice"))
	_cancel("Sales Invoice", doc.get("erpnext_sales_invoice"))


# ------------------------------------------------------------------ payments
def account_for_channel(channel, m):
	if channel in MOBILE_CHANNELS:
		return "M-Pesa" if channel.startswith("M-Pesa") else channel, "Phone", m.mpesa_account or m.bank_account
	if channel == "Cash":
		return "Cash", "Cash", m.cash_account
	if channel == "Bank transfer":
		return "Bank Transfer", "Bank", m.bank_account
	return None, None, None


def on_fee_payment_submit(doc, method=None):
	if not active("erpnext"):
		return
	inv = frappe.get_doc("Fee Invoice", doc.fee_invoice)
	if not is_mapped(inv.school_company):
		return
	target_si = (doc.channel == "Sponsor" and inv.get("erpnext_sponsor_invoice")) or inv.get("erpnext_sales_invoice")
	if doc.channel == "Waiver":
		frappe.msgprint(_("Waivers are not posted to ERPNext. Create a Credit Note there if your accountant needs one."), indicator="orange")
		return
	if not target_si:
		if not inv.get("erpnext_sales_invoice"):
			return  # invoice was not posted (company mapped later): post_missing handles both in order
		frappe.throw(_("Fee Invoice {0} has no ERPNext Sales Invoice yet. Use 'Post missing to ERPNext' in SkillTech Integration Settings.").format(inv.name))
	m = company_map(inv.school_company)
	mop_name, mop_type, account = account_for_channel(doc.channel, m)
	if doc.channel == "Sponsor":
		mop_name, mop_type, account = "Bank Transfer", "Bank", m.bank_account
	if not account:
		frappe.throw(_("Set the {0} account on School Company {1} (ERPNext accounting section).").format(
			{"Phone": _("M-Pesa / mobile money"), "Cash": _("cash"), "Bank": _("bank")}.get(mop_type, _("payment")), inv.school_company))
	ensure_mode_of_payment(mop_name, mop_type, m.company, account)
	si = frappe.get_doc("Sales Invoice", target_si)
	amount = flt(doc.amount)
	pe = frappe.new_doc("Payment Entry")
	pe.update({
		"payment_type": "Receive",
		"company": m.company,
		"posting_date": doc.payment_date,
		"mode_of_payment": mop_name,
		"party_type": "Customer",
		"party": si.customer,
		"paid_from": si.debit_to,
		"paid_from_account_currency": frappe.get_cached_value("Account", si.debit_to, "account_currency"),
		"paid_to": account,
		"paid_to_account_currency": frappe.get_cached_value("Account", account, "account_currency"),
		"paid_amount": amount,
		"received_amount": amount,
		"source_exchange_rate": 1,
		"target_exchange_rate": 1,
		"reference_no": doc.reference or doc.name,
		"reference_date": doc.payment_date,
		"remarks": _("SkillTech {0} for {1} ({2})").format(doc.name, doc.payer_name, doc.fee_invoice),
	})
	outstanding = flt(frappe.db.get_value("Sales Invoice", si.name, "outstanding_amount"))
	alloc = min(amount, outstanding)
	if alloc > 0:
		pe.append("references", {"reference_doctype": "Sales Invoice", "reference_name": si.name, "allocated_amount": alloc,
			"total_amount": si.grand_total, "outstanding_amount": outstanding})
	pe.flags.ignore_permissions = True
	pe.setup_party_account_field()
	pe.set_missing_values()
	pe.insert()
	pe.submit()
	doc.db_set("erpnext_payment_entry", pe.name)


def on_fee_payment_cancel(doc, method=None):
	if not active("erpnext"):
		return
	_cancel("Payment Entry", doc.get("erpnext_payment_entry"))


# ------------------------------------------------------------------ trainee created from applicant
def on_trainee_insert(doc, method=None):
	if not active("erpnext") or not doc.applicant:
		return
	cust = frappe.db.get_value("Applicant", doc.applicant, "erpnext_customer")
	if cust:
		doc.db_set("erpnext_customer", cust, update_modified=False)


# ------------------------------------------------------------------ catch-up for documents made before the link was on
@frappe.whitelist(methods=["POST"])
def post_missing(from_date=None):
	frappe.only_for(("System Manager", "SkillTech Admin", "SkillTech Accountant"))
	if not active("erpnext"):
		frappe.throw(_("ERPNext accounting is not enabled."))
	posted = {"invoices": 0, "payments": 0, "errors": []}
	f = {"docstatus": 1, "erpnext_sales_invoice": ("in", ["", None])}
	if from_date:
		f["posting_date"] = (">=", from_date)
	for name in frappe.get_all("Fee Invoice", filters=f, pluck="name", order_by="posting_date asc"):
		frappe.db.savepoint("stk_post")
		try:
			inv = frappe.get_doc("Fee Invoice", name)
			on_fee_invoice_submit(inv)
			if inv.get("erpnext_sales_invoice"):
				posted["invoices"] += 1
		except Exception as e:
			frappe.db.rollback(save_point="stk_post")
			frappe.clear_last_message()
			posted["errors"].append("{0}: {1}".format(name, frappe.utils.strip_html(str(e))))
	pf = {"docstatus": 1, "erpnext_payment_entry": ("in", ["", None]), "channel": ("!=", "Waiver")}
	if from_date:
		pf["payment_date"] = (">=", from_date)
	for name in frappe.get_all("Fee Payment", filters=pf, pluck="name", order_by="payment_date asc"):
		frappe.db.savepoint("stk_post")
		try:
			pay = frappe.get_doc("Fee Payment", name)
			on_fee_payment_submit(pay)
			if pay.get("erpnext_payment_entry"):
				posted["payments"] += 1
		except Exception as e:
			frappe.db.rollback(save_point="stk_post")
			frappe.clear_last_message()
			posted["errors"].append("{0}: {1}".format(name, frappe.utils.strip_html(str(e))))
	return posted
