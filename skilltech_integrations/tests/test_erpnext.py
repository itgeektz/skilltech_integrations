"""SkillTech fees -> ERPNext accounts. Skipped when ERPNext is not installed."""

import frappe
from frappe.utils import flt, nowdate

from skilltech.compat import get_test_case_class
from skilltech_integrations.tests.utils import make_trainee, prepare_erpnext, set_settings, skip_unless

TestCase = get_test_case_class()


def make_invoice(trainee, sponsor=None, sponsor_amount=0, discount=0):
	fs = frappe.db.get_value("Fee Package", {"structure_name": "Test L1 fees"})
	inv = frappe.get_doc({"doctype": "Fee Invoice", "payer_type": "Student", "student": trainee.name, "fee_structure": fs,
		"campus": trainee.campus, "posting_date": nowdate(), "sponsor": sponsor, "sponsor_amount": sponsor_amount,
		"discount_amount": discount, "discount_reason": "Test" if discount else None})
	inv.insert()
	inv.submit()
	return inv.reload()


def pay(inv, amount, channel):
	p = frappe.get_doc({"doctype": "Fee Payment", "payer_type": "Student", "fee_invoice": inv.name, "payment_date": nowdate(),
		"channel": channel, "amount": amount, "reference": "T" + frappe.generate_hash(length=8).upper()})
	p.insert()
	p.submit()
	return p.reload()


class TestERPNextAccounting(TestCase):
	def setUp(self):
		skip_unless(self, "erpnext")
		frappe.set_user("Administrator")
		self.acc = prepare_erpnext()
		set_settings(enable_erpnext_accounting=1, post_sponsor_invoices=1)

	def test_invoice_payment_and_cancel(self):
		t = make_trainee("Neema")
		inv = make_invoice(t, discount=1000)
		self.assertTrue(inv.erpnext_sales_invoice)
		si = frappe.get_doc("Sales Invoice", inv.erpnext_sales_invoice)
		self.assertEqual(si.docstatus, 1)
		self.assertEqual(si.company, self.acc.company)
		self.assertEqual(si.currency, "KES")
		self.assertAlmostEqual(flt(si.grand_total), flt(inv.grand_total), places=2)
		self.assertEqual(len(si.payment_schedule), len(inv.instalments))
		self.assertEqual(frappe.db.get_value("Trainee", t.name, "erpnext_customer"), si.customer)

		p = pay(inv, 5000, "M-Pesa Paybill / Till")
		pe = frappe.get_doc("Payment Entry", p.erpnext_payment_entry)
		self.assertEqual(pe.paid_to, self.acc.mpesa)
		self.assertEqual(flt(pe.paid_amount), 5000)
		self.assertEqual(pe.references[0].reference_name, si.name)
		self.assertAlmostEqual(flt(frappe.db.get_value("Sales Invoice", si.name, "outstanding_amount")), flt(inv.grand_total) - 5000, places=2)

		cash = pay(inv, 2000, "Cash")
		self.assertEqual(frappe.db.get_value("Payment Entry", cash.erpnext_payment_entry, "paid_to"), self.acc.cash)

		# cancelling in SkillTech cancels in ERPNext
		frappe.get_doc("Fee Payment", cash.name).cancel()
		self.assertEqual(frappe.db.get_value("Payment Entry", cash.erpnext_payment_entry, "docstatus"), 2)
		frappe.get_doc("Fee Payment", p.name).cancel()
		frappe.get_doc("Fee Invoice", inv.name).cancel()
		self.assertEqual(frappe.db.get_value("Sales Invoice", si.name, "docstatus"), 2)

	def test_sponsor_split(self):
		if not frappe.db.exists("Sponsor", "Test Foundation"):
			frappe.get_doc({"doctype": "Sponsor", "sponsor_name": "Test Foundation"}).insert()
		t = make_trainee("Imani")
		inv = make_invoice(t, sponsor="Test Foundation", sponsor_amount=10000)
		si = frappe.get_doc("Sales Invoice", inv.erpnext_sales_invoice)
		ssi = frappe.get_doc("Sales Invoice", inv.erpnext_sponsor_invoice)
		self.assertAlmostEqual(flt(si.grand_total), flt(inv.grand_total), places=2)
		self.assertAlmostEqual(flt(ssi.grand_total), 10000, places=2)
		self.assertNotEqual(si.customer, ssi.customer)
		sp = pay(inv, 10000, "Sponsor")
		pe = frappe.get_doc("Payment Entry", sp.erpnext_payment_entry)
		self.assertEqual(pe.party, ssi.customer)
		self.assertEqual(pe.paid_to, self.acc.bank)

	def test_off_switch_and_catch_up(self):
		set_settings(enable_erpnext_accounting=0)
		t = make_trainee("Faraja")
		inv = make_invoice(t)
		self.assertFalse(inv.get("erpnext_sales_invoice"))
		set_settings(enable_erpnext_accounting=1)
		from skilltech_integrations.erpnext_link import post_missing

		res = post_missing(from_date=nowdate())
		self.assertGreaterEqual(res["invoices"], 1)
		self.assertTrue(frappe.db.get_value("Fee Invoice", inv.name, "erpnext_sales_invoice"))

	def test_unmapped_company_is_not_posted_then_caught_up(self):
		"""ERPNext installed only for HRMS: SkillTech fees must keep working until accounting is mapped."""
		frappe.db.set_value("School Company", "Test NGO Kenya", "erpnext_company", None)
		t = make_trainee("Zuri")
		inv = make_invoice(t)
		p = pay(inv, 3000, "Cash")
		self.assertFalse(inv.get("erpnext_sales_invoice"))
		self.assertFalse(p.get("erpnext_payment_entry"))
		self.acc = prepare_erpnext()  # maps the company again
		from skilltech_integrations.erpnext_link import post_missing

		res = post_missing(from_date=nowdate())
		self.assertGreaterEqual(res["invoices"], 1)
		self.assertGreaterEqual(res["payments"], 1)
		self.assertTrue(frappe.db.get_value("Fee Payment", p.name, "erpnext_payment_entry"))

	def test_currency_mismatch_is_blocked(self):
		usd = frappe.db.get_value("Company", {"default_currency": ("!=", "KES")})
		if not usd:
			usd = frappe.get_doc({"doctype": "Company", "company_name": "SkillTech Test USD", "abbr": "STKU",
				"default_currency": "USD", "country": "United States", "chart_of_accounts": "Standard",
				"create_chart_of_accounts_based_on": "Standard Template"}).insert().name
		frappe.db.set_value("School Company", "Test NGO Kenya", "erpnext_company", usd)
		t = make_trainee("Tumaini")
		self.assertRaises(frappe.ValidationError, make_invoice, t)
