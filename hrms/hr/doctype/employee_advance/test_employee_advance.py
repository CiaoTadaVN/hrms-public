# Copyright (c) 2017, Frappe Technologies Pvt. Ltd. and Contributors
# See license.txt

import frappe
from frappe.desk.form.load import run_onload
from frappe.tests.utils import FrappeTestCase, change_settings
from frappe.utils import add_days, flt, getdate, nowdate

import erpnext
from erpnext.accounts.doctype.account.test_account import create_account
from erpnext.setup.doctype.employee.test_employee import make_employee

from hrms.hr.doctype.employee_advance.employee_advance import (
	EmployeeAdvanceOverPayment,
	can_edit_accounting_fields,
	create_return_through_additional_salary,
	get_advance_currency,
	make_bank_entry,
	make_return_entry,
)
from hrms.hr.doctype.expense_claim.expense_claim import get_advances, get_allocation_amount
from hrms.hr.doctype.expense_claim.test_expense_claim import (
	get_payable_account,
	make_expense_claim,
)
from hrms.payroll.doctype.salary_component.test_salary_component import create_salary_component
from hrms.payroll.doctype.salary_structure.test_salary_structure import make_salary_structure


class TestEmployeeAdvance(FrappeTestCase):
	def setUp(self):
		frappe.db.delete("Employee Advance")
		self.update_company_in_fiscal_year()
		frappe.db.set_value("Account", "Employee Advances - _TC", "account_type", "Receivable")
		frappe.db.set_value("Account", "_Test Employee Advance - _TC", "account_type", "Receivable")

	def tearDown(self):
		frappe.set_value(
			"Company", "_Test Company", "default_employee_advance_account", "Employee Advances - _TC"
		)

	def test_paid_amount_and_status(self):
		employee_name = make_employee("_T@employee.advance", "_Test Company")
		advance = make_employee_advance(employee_name)

		journal_entry = make_journal_entry_for_advance(advance)
		journal_entry.submit()

		advance.reload()

		self.assertEqual(advance.paid_amount, 1000)
		self.assertEqual(advance.status, "Paid")

		# try making over payment
		journal_entry1 = make_journal_entry_for_advance(advance)
		self.assertRaises(EmployeeAdvanceOverPayment, journal_entry1.submit)

	def test_paid_amount_on_pe_cancellation(self):
		employee_name = make_employee("_T@employee.advance", "_Test Company")
		advance = make_employee_advance(employee_name)

		journal_entry = make_journal_entry_for_advance(advance)
		journal_entry.submit()

		advance.reload()

		self.assertEqual(advance.paid_amount, 1000)
		self.assertEqual(advance.status, "Paid")

		journal_entry.cancel()
		advance.reload()

		self.assertEqual(advance.paid_amount, 0)
		self.assertEqual(advance.status, "Unpaid")

		advance.cancel()
		advance.reload()
		self.assertEqual(advance.status, "Cancelled")

	def test_claimed_status(self):
		# CLAIMED Status check, full amount claimed
		payable_account = get_payable_account("_Test Company")
		claim = make_expense_claim(
			payable_account, 1000, 1000, "_Test Company", "Travel Expenses - _TC", do_not_submit=True
		)

		advance = make_employee_advance(claim.employee)
		journal_entry = make_journal_entry_for_advance(advance)
		journal_entry.submit()

		claim = get_advances_for_claim(claim, advance.name)
		claim.save()
		claim.submit()

		advance.reload()
		self.assertEqual(advance.claimed_amount, 1000)
		self.assertEqual(advance.status, "Claimed")

		# advance should not be shown in claims
		advances = get_advances(claim.employee)
		advances = [entry.name for entry in advances]
		self.assertTrue(advance.name not in advances)

		# cancel claim; status should be Paid
		claim.cancel()
		advance.reload()
		self.assertEqual(advance.claimed_amount, 0)
		self.assertEqual(advance.status, "Paid")

	def test_partly_claimed_and_returned_status(self):
		payable_account = get_payable_account("_Test Company")
		claim = make_expense_claim(
			payable_account, 1000, 1000, "_Test Company", "Travel Expenses - _TC", do_not_submit=True
		)

		advance = make_employee_advance(claim.employee)
		journal_entry = make_journal_entry_for_advance(advance)
		journal_entry.submit()

		# PARTLY CLAIMED AND RETURNED status check
		# 500 Claimed, 500 Returned
		claim = make_expense_claim(
			payable_account, 500, 500, "_Test Company", "Travel Expenses - _TC", do_not_submit=True
		)

		advance = make_employee_advance(claim.employee)
		journal_entry = make_journal_entry_for_advance(advance)
		journal_entry.submit()

		claim = get_advances_for_claim(claim, advance.name, amount=500)
		claim.save()
		claim.submit()

		advance.reload()
		self.assertEqual(advance.claimed_amount, 500)
		self.assertEqual(advance.status, "Paid")

		entry = make_return_entry(
			employee=advance.employee,
			company=advance.company,
			employee_advance_name=advance.name,
			return_amount=flt(advance.paid_amount - advance.claimed_amount),
			advance_account=advance.advance_account,
			mode_of_payment=advance.mode_of_payment,
			currency=advance.currency,
			exchange_rate=advance.exchange_rate,
		)

		entry = frappe.get_doc(entry)
		entry.insert()
		entry.submit()

		advance.reload()
		self.assertEqual(advance.return_amount, 500)
		self.assertEqual(advance.status, "Partly Claimed and Returned")

		# advance should not be shown in claims
		advances = get_advances(claim.employee)
		advances = [entry.name for entry in advances]
		self.assertTrue(advance.name not in advances)

		# Cancel return entry; status should change to PAID
		entry.cancel()
		advance.reload()
		self.assertEqual(advance.return_amount, 0)
		self.assertEqual(advance.status, "Paid")

		# advance should be shown in claims
		advances = get_advances(claim.employee)
		advances = [entry.name for entry in advances]
		self.assertTrue(advance.name in advances)

	def test_repay_unclaimed_amount_from_salary(self):
		employee_name = make_employee("_T@employee.advance", "_Test Company")
		advance = make_employee_advance(employee_name, {"repay_unclaimed_amount_from_salary": 1})
		journal_entry = make_journal_entry_for_advance(advance)
		journal_entry.submit()

		args = {"type": "Deduction"}
		create_salary_component("Advance Salary - Deduction", **args)
		make_salary_structure(
			"Test Additional Salary for Advance Return",
			"Monthly",
			employee=employee_name,
			company="_Test Company",
		)

		# additional salary for 700 first
		advance.reload()
		additional_salary = create_return_through_additional_salary(advance)
		additional_salary.salary_component = "Advance Salary - Deduction"
		additional_salary.payroll_date = nowdate()
		additional_salary.amount = 700
		additional_salary.insert()
		additional_salary.submit()

		advance.reload()
		self.assertEqual(advance.return_amount, 700)

		# additional salary for remaining 300
		additional_salary = create_return_through_additional_salary(advance)
		additional_salary.salary_component = "Advance Salary - Deduction"
		additional_salary.payroll_date = nowdate()
		additional_salary.amount = 300
		additional_salary.insert()
		additional_salary.submit()

		advance.reload()
		self.assertEqual(advance.return_amount, 1000)
		self.assertEqual(advance.status, "Returned")

		# update advance return amount on additional salary cancellation
		additional_salary.cancel()
		advance.reload()
		self.assertEqual(advance.return_amount, 700)
		self.assertEqual(advance.status, "Paid")

	def test_payment_entry_against_advance(self):
		employee_name = make_employee("_T@employee.advance", "_Test Company")
		advance = make_employee_advance(employee_name)

		pe = make_payment_entry(advance, 700)
		advance.reload()
		self.assertEqual(advance.status, "Unpaid")
		self.assertEqual(advance.paid_amount, 700)

		pe = make_payment_entry(advance, 300)
		advance.reload()
		self.assertEqual(advance.status, "Paid")
		self.assertEqual(advance.paid_amount, 1000)

		pe.cancel()
		advance.reload()
		self.assertEqual(advance.status, "Unpaid")
		self.assertEqual(advance.paid_amount, 700)

	def test_precision(self):
		employee_name = make_employee("_T@employee.advance", "_Test Company")
		advance = make_employee_advance(employee_name)
		journal_entry = make_journal_entry_for_advance(advance)
		journal_entry.submit()

		# PARTLY CLAIMED AND RETURNED
		payable_account = get_payable_account("_Test Company")
		claim = make_expense_claim(
			payable_account, 650.35, 619.34, "_Test Company", "Travel Expenses - _TC", do_not_submit=True
		)

		claim = get_advances_for_claim(claim, advance.name, amount=619.34)
		claim.save()
		claim.submit()

		advance.reload()
		self.assertEqual(advance.status, "Paid")

		entry = make_return_entry(
			employee=advance.employee,
			company=advance.company,
			employee_advance_name=advance.name,
			return_amount=advance.paid_amount - advance.claimed_amount,
			advance_account=advance.advance_account,
			mode_of_payment=advance.mode_of_payment,
			currency=advance.currency,
			exchange_rate=advance.exchange_rate,
		)

		entry = frappe.get_doc(entry)
		entry.insert()
		entry.submit()

		advance.reload()
		# precision is respected
		self.assertEqual(advance.return_amount, 380.66)
		self.assertEqual(advance.status, "Partly Claimed and Returned")

	def test_pending_amount(self):
		employee_name = make_employee("_T@employee.advance", "_Test Company")

		advance1 = make_employee_advance(employee_name)
		make_payment_entry(advance1, 500)

		advance2 = make_employee_advance(employee_name)
		# 1000 - 500
		self.assertEqual(advance2.pending_amount, 500)
		make_payment_entry(advance2, 700)

		advance3 = make_employee_advance(employee_name)
		# (1000 - 500) + (1000 - 700)
		self.assertEqual(advance3.pending_amount, 800)

	@change_settings("HR Settings", {"unlink_payment_on_cancellation_of_employee_advance": True})
	def test_unlink_payment_entries(self):
		employee_name = make_employee("_T@employee.advance", "_Test Company")
		self.assertTrue(frappe.db.exists("Employee", employee_name))

		advance = make_employee_advance(employee_name)
		self.assertTrue(advance)

		advance_payment = make_payment_entry(advance, 1000)
		self.assertTrue(advance_payment)
		self.assertEqual(advance_payment.total_allocated_amount, 1000)

		advance.reload()
		advance.cancel()
		advance_payment.reload()
		self.assertEqual(advance_payment.unallocated_amount, 1000)
		self.assertEqual(advance_payment.references, [])

	def test_employee_advance_when_different_company_currency(self):
		employee = make_employee("test_adv_in_company_currency@example.com", "_Test Company")

		account = create_account(
			account_name="Employee Advance (USD)",
			parent_account="Accounts Receivable - _TC",
			company="_Test Company",
			account_currency="USD",
			account_type="Receivable",
		)

		frappe.db.set_value("Company", "_Test Company", "default_employee_advance_account", account)

		advance = make_employee_advance(employee, {"currency": "USD", "exchange_rate": 80})
		make_payment_entry(advance, 1000)
		advance.reload()

		self.assertEqual(advance.status, "Paid")
		self.assertEqual(advance.paid_amount, 1000)

	def test_employee_advance_when_different_account_currency(self):
		employee = make_employee("test_adv_in_account_currency@example.com", "_Test Company")
		account = create_account(
			account_name="Employee Advance (USD)",
			parent_account="Accounts Receivable - _TC",
			company="_Test Company",
			account_currency="USD",
			account_type="Receivable",
		)

		frappe.db.set_value("Company", "_Test Company", "default_employee_advance_account", account)
		advance = make_employee_advance(employee, {"currency": "INR", "exchange_rate": 1})
		make_payment_entry(advance, 1000)
		advance.reload()

		self.assertEqual(advance.status, "Paid")
		self.assertEqual(advance.paid_amount, 1000)

	def test_employee_advance_when_different_advance_currency(self):
		employee = make_employee("test_adv_in_advance_currency@example.com", "_Test Company")

		advance = make_employee_advance(employee, {"currency": "USD", "exchange_rate": 80})
		frappe.db.set_value(
			"Company", "_Test Company", "default_employee_advance_account", "_Test Employee Advance - _TC"
		)
		make_payment_entry(advance)

		advance.reload()

		self.assertEqual(advance.status, "Paid")
		self.assertEqual(advance.paid_amount, 1000)

	def test_advance_amount_must_be_greater_than_zero(self):
		employee_name = make_employee("Test_zero_amount@employee.advance", "_Test Company")
		for amount in (0, -100):
			self.assertRaises(
				frappe.ValidationError, make_employee_advance, employee_name, {"advance_amount": amount}
			)

	def update_company_in_fiscal_year(self):
		fy_entries = frappe.get_all("Fiscal Year")
		for fy_entry in fy_entries:
			fiscal_year = frappe.get_doc("Fiscal Year", fy_entry.name)
			company_list = [fy_c.company for fy_c in fiscal_year.companies if fy_c.company]
			if "_Test Company" not in company_list:
				fiscal_year.append("companies", {"company": "_Test Company"})
				fiscal_year.save()

	def test_return_entry_is_built_from_the_advance(self):
		employee_name = make_employee("_T@employee.advance", "_Test Company")
		advance = make_employee_advance(employee_name)
		make_payment_entry(advance)
		args = {
			"employee": advance.employee,
			"company": "_Test Company 1",
			"employee_advance_name": advance.name,
			"return_amount": advance.advance_amount,
			"advance_account": "Cash - _TC1",
			"currency": advance.currency,
			"exchange_rate": 1,
		}

		with self.set_user(self.make_user("advance-desk-user@example.com", "Desk User")):
			self.assertRaises(frappe.PermissionError, make_return_entry, **args)

		self.assertRaises(frappe.ValidationError, make_return_entry, **args, bank_account="Cash - _TC1")

		entry = make_return_entry(**args)
		self.assertEqual(entry.company, "_Test Company")
		self.assertEqual(entry.accounts[0].account, advance.advance_account)

	def make_user(self, email, role):
		user = frappe.new_doc("User")
		user.email = email
		user.first_name = email.split("@")[0]
		user.send_welcome_email = 0
		user.append("roles", {"role": role})
		return user.insert().name


def make_journal_entry_for_advance(advance):
	journal_entry = frappe.get_doc(make_bank_entry("Employee Advance", advance.name))
	journal_entry.cheque_no = "123123"
	journal_entry.cheque_date = nowdate()
	journal_entry.save()

	return journal_entry


def make_payment_entry(advance, amount=None):
	from hrms.overrides.employee_payment_entry import get_payment_entry_for_employee

	payment_entry = get_payment_entry_for_employee(advance.doctype, advance.name)

	payment_entry.reference_no = "1"
	payment_entry.reference_date = nowdate()
	if amount:
		payment_entry.references[0].allocated_amount = amount
	payment_entry.submit()
	return payment_entry


def make_employee_advance(employee_name, args=None):
	doc = frappe.new_doc("Employee Advance")
	doc.employee = employee_name
	doc.company = "_Test Company"
	doc.purpose = "For site visit"
	doc.currency = erpnext.get_company_currency("_Test company")
	doc.exchange_rate = 1
	doc.advance_amount = 1000
	doc.posting_date = nowdate()
	doc.advance_account = "_Test Employee Advance - _TC"

	if args:
		doc.update(args)

	doc.insert()
	doc.submit()

	return doc


def get_advances_for_claim(claim, advance_name, amount=None):
	advances = get_advances(claim.employee, advance_name)

	for entry in advances:
		if amount:
			allocated_amount = amount
		else:
			allocated_amount = get_allocation_amount(
				paid_amount=entry.paid_amount,
				claimed_amount=entry.claimed_amount,
				return_amount=entry.return_amount,
			)

		claim.append(
			"advances",
			{
				"employee_advance": entry.name,
				"posting_date": entry.posting_date,
				"advance_account": entry.advance_account,
				"advance_paid": entry.paid_amount,
				"return_amount": entry.return_amount,
				"unclaimed_amount": entry.paid_amount - entry.claimed_amount,
				"allocated_amount": allocated_amount,
			},
		)

	return claim


class TestEmployeeAdvanceAccountingAccess(FrappeTestCase):
	"""Only accounting roles, and users whose role can submit an advance, set its accounting fields."""

	def setUp(self):
		self.company, self.default_account = frappe.db.get_value(
			"Company",
			{"default_employee_advance_account": ("is", "set")},
			["name", "default_employee_advance_account"],
		)
		self.currency = erpnext.get_company_currency(self.company)
		self.past_date = getdate(add_days(nowdate(), -30))

		self.staff, self.staff_employee = self.make_persona("staff")
		self.accountant, self.accountant_employee = self.make_persona("accountant", "Accountant")
		self.approver, self.approver_employee = self.make_persona("approver", "Expense Approver")
		if frappe.db.has_column("User", "custom_access_mode"):
			# with branch permissions, a user without a branch is otherwise limited to self-service rights
			frappe.db.set_value("User", self.approver, "custom_access_mode", "Company Wide")

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback()

	def make_persona(self, label, role=None):
		user = f"advance-{label}@example.com"
		employee = make_employee(user, company=self.company)
		if role:
			frappe.get_doc("User", user).add_roles(role)
		return user, employee

	def new_advance(self, employee, **values):
		return frappe.get_doc(
			{
				"doctype": "Employee Advance",
				"employee": employee,
				"company": self.company,
				"purpose": "For site visit",
				"currency": self.currency,
				"exchange_rate": 1,
				"advance_amount": 1000,
				"posting_date": self.past_date,
				**values,
			}
		)

	def test_staff_insert_is_dated_today_on_the_company_advance_account(self):
		other_account = frappe.db.get_value(
			"Account",
			{
				"company": self.company,
				"root_type": "Asset",
				"is_group": 0,
				"account_currency": self.currency,
				"name": ("!=", self.default_account),
			},
		)
		frappe.set_user(self.staff)

		advance = self.new_advance(self.staff_employee, advance_account=other_account)
		advance.insert(ignore_permissions=True)
		advance.reload()

		self.assertEqual(advance.posting_date, getdate(nowdate()))
		self.assertEqual(advance.advance_account, self.default_account)

	def test_staff_update_keeps_the_stored_date(self):
		advance = self.new_advance(self.staff_employee).insert()
		frappe.set_user(self.staff)

		advance.posting_date = nowdate()
		advance.purpose = "For client visit"
		advance.save(ignore_permissions=True)
		advance.reload()

		self.assertEqual(advance.posting_date, self.past_date)
		self.assertEqual(advance.purpose, "For client visit")

	def test_accountant_and_expense_approver_keep_a_past_date(self):
		for user, employee in (
			(self.accountant, self.accountant_employee),
			(self.approver, self.approver_employee),
		):
			with self.subTest(user=user):
				frappe.set_user(user)
				advance = self.new_advance(employee)
				advance.insert(ignore_permissions=True)
				advance.reload()
				run_onload(advance)

				self.assertEqual(advance.posting_date, self.past_date)
				self.assertTrue(advance.get("__onload").can_edit_accounting_fields)

	def test_only_accounting_personas_can_edit_accounting_fields(self):
		for user, expected in ((self.staff, False), (self.accountant, True), (self.approver, True)):
			with self.subTest(user=user):
				frappe.set_user(user)
				self.assertIs(can_edit_accounting_fields(), expected)

	def test_submit_share_does_not_open_accounting_fields(self):
		advance = self.new_advance(self.staff_employee).insert()
		frappe.share.add("Employee Advance", advance.name, self.staff, write=1, submit=1)
		frappe.set_user(self.staff)

		# the share grants submit on the document, which is not accounting access
		self.assertTrue(frappe.has_permission("Employee Advance", "submit", advance.name))
		self.assertFalse(can_edit_accounting_fields(advance.name))
		self.assertFalse(can_edit_accounting_fields())

		run_onload(advance)
		self.assertFalse(advance.get("__onload").can_edit_accounting_fields)

		advance.posting_date = nowdate()
		advance.save(ignore_permissions=True)
		advance.reload()
		self.assertEqual(advance.posting_date, self.past_date)

	def test_currency_without_a_submitted_assignment_is_the_company_currency(self):
		frappe.set_user(self.staff)

		self.assertEqual(get_advance_currency(self.staff_employee), self.currency)

	def test_currency_comes_from_the_latest_submitted_assignment(self):
		for currency, from_date, docstatus in (
			("EUR", "2020-01-01", 1),
			("USD", "2021-01-01", 1),
			("EUR", "2022-01-01", 0),
		):
			frappe.get_doc(
				{
					"doctype": "Salary Structure Assignment",
					"name": f"advance-assignment-{from_date}",
					"employee": self.staff_employee,
					"company": self.company,
					"currency": currency,
					"from_date": from_date,
					"docstatus": docstatus,
				}
			).db_insert()
		frappe.set_user(self.staff)

		self.assertEqual(get_advance_currency(self.staff_employee), "USD")

	def test_currency_lookup_needs_create_permission(self):
		frappe.set_user("Guest")

		self.assertRaises(frappe.PermissionError, get_advance_currency, self.staff_employee)
