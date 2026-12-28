from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from hrms.api import get_expense_claim_summary


class TestExpenseClaimSummary(FrappeTestCase):
	def test_withdrawn_claims_are_not_pending(self):
		employee = f"EMP-{frappe.generate_hash(length=8)}"
		company = frappe.db.get_value("Company", {}, "name")
		for amount, state in ((100, "Pending"), (70, ""), (40, "Self Cancelled")):
			frappe.get_doc(
				{
					"doctype": "Expense Claim",
					"name": f"EC-{frappe.generate_hash(length=10)}",
					"employee": employee,
					"company": company,
					"approval_status": "Draft",
					"total_claimed_amount": amount,
					# a text column stands in for the state field of the site's workflow
					"remark": state,
				}
			).db_insert()

		with (
			patch("hrms.api.get_current_employee", return_value=employee),
			patch("hrms.api.get_workflow_state_field", return_value="remark"),
		):
			summary = get_expense_claim_summary()

		self.assertEqual(summary["total_pending_amount"], 170)
