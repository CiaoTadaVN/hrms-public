from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from hrms.api import get_filters

ROLE = "Expense Approver"


class TestTeamRequestFilters(FrappeTestCase):
	def test_unsent_claims_are_not_listed(self):
		listed = get_listed_states(
			"Expense Claim",
			states={"Draft": 0, "Pending": 0, "Approved": 1},
			transitions=[("Draft", "Pending"), ("Pending", "Approved")],
		)

		self.assertEqual(listed, {"Pending"})

	def test_claims_waiting_at_any_approval_level_are_listed(self):
		listed = get_listed_states(
			"Expense Claim",
			states={"Draft": 0, "Pending Manager": 0, "Pending Finance": 0, "Approved": 1},
			transitions=[
				("Draft", "Pending Manager"),
				("Pending Manager", "Pending Finance"),
				("Pending Finance", "Approved"),
			],
		)

		self.assertEqual(listed, {"Pending Manager", "Pending Finance"})

	def test_drafts_that_can_be_approved_directly_are_listed(self):
		listed = get_listed_states(
			"Expense Claim",
			states={"Draft": 0, "Approved": 1},
			transitions=[("Draft", "Approved")],
		)

		self.assertEqual(listed, {"Draft"})

	def test_other_request_types_keep_their_first_state(self):
		listed = get_listed_states(
			"Leave Application",
			states={"Draft": 0, "Pending": 0, "Approved": 1},
			transitions=[("Draft", "Pending"), ("Pending", "Approved")],
		)

		self.assertEqual(listed, {"Draft", "Pending"})

	def test_empty_workflow_states_do_not_error(self):
		listed = get_listed_states("Expense Claim", states={}, transitions=[])
		self.assertEqual(listed, set())


def get_listed_states(doctype: str, states: dict[str, int], transitions: list[tuple[str, str]]) -> set[str]:
	"""Workflow states in the team list of a user who is allowed to take every transition."""
	workflow = frappe._dict(
		workflow_state_field="workflow_state",
		# Workflow Document State stores doc_status as text
		states=[
			frappe._dict(state=state, doc_status=str(doc_status)) for state, doc_status in states.items()
		],
		transitions=[
			frappe._dict(state=state, next_state=next_state, allowed=ROLE)
			for state, next_state in transitions
		],
	)

	with (
		patch("hrms.api.get_workflow", return_value=workflow),
		patch("frappe.get_roles", return_value=[ROLE]),
	):
		filters = get_filters(doctype, "EMP-1", "a@example.com", for_approval=True)

	operator, listed = filters["workflow_state"]
	assert operator == "in"
	return set(listed)
