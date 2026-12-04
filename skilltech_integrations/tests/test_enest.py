"""Resource Issue -> enest_stock custody requests. Skipped when enest_stock is not installed."""

import frappe
from frappe.utils import nowdate

from skilltech.compat import get_test_case_class
from skilltech_integrations.tests.utils import ABBR, make_trainee, prepare_erpnext, set_settings, skip_unless

TestCase = get_test_case_class()


def warehouse(name, company):
	full = f"{name} - {ABBR}"
	if not frappe.db.exists("Warehouse", full):
		parent = frappe.db.get_value("Warehouse", {"company": company, "is_group": 1})
		frappe.get_doc({"doctype": "Warehouse", "warehouse_name": name, "company": company, "parent_warehouse": parent}).insert()
	return full


class TestEnestLink(TestCase):
	def setUp(self):
		skip_unless(self, "enest_stock")
		frappe.set_user("Administrator")
		self.acc = prepare_erpnext()
		set_settings(enable_enest_stock=1)

	def test_issue_and_return_custody(self):
		store = warehouse("STK Tool Store", self.acc.company)
		custody = warehouse("STK With Trainees", self.acc.company)
		if not frappe.db.exists("Item", "STK-MULTIMETER"):
			frappe.get_doc({"doctype": "Item", "item_code": "STK-MULTIMETER", "item_name": "Multimeter", "stock_uom": "Nos",
				"item_group": frappe.db.get_value("Item Group", {"is_group": 0}) or "All Item Groups", "is_stock_item": 1}).insert()
		frappe.db.set_value("Training Centre", "Test Kakuma", "custody_warehouse", custody)
		res = frappe.get_doc({"doctype": "Training Resource", "item_name": "Multimeter", "resource_type": "Tool", "campus": "Test Kakuma",
			"quantity": 5, "erpnext_item": "STK-MULTIMETER", "store_warehouse": store}).insert()
		t = make_trainee("Achieng", email="achieng.custody@example.com")
		t.create_portal_user()
		issue = frappe.get_doc({"doctype": "Resource Issue", "resource": res.name, "issued_to_type": "Student", "student": t.name,
			"quantity": 1, "issue_date": nowdate()}).insert()

		from skilltech_integrations.enest_link import create_custody_request, create_custody_return, custody_status

		req_name = create_custody_request(issue.name)
		req = frappe.get_doc("Movable Property Custody Request", req_name)
		self.assertEqual(req.docstatus, 0)  # draft: enest's workflow approves it
		self.assertEqual((req.source_warehouse, req.target_warehouse), (store, custody))
		self.assertEqual(req.received_by, frappe.db.get_value("Trainee", t.name, "user"))
		self.assertRaises(frappe.ValidationError, create_custody_return, issue.name)  # not received yet

		# simulate enest's workflow reaching "Received"
		req.workflow_state = "Received"
		req.submit()
		issue.reload()
		issue.returned = 1
		issue.return_condition = "Damaged"
		issue.return_date = nowdate()
		issue.save()
		ret = frappe.get_doc("Movable Property Custody Request", create_custody_return(issue.name))
		self.assertEqual(ret.is_return, 1)
		self.assertEqual(ret.items[0].condition_flag, "Damaged")
		self.assertEqual(custody_status(issue.name)["custody_request"]["state"], "Received")
