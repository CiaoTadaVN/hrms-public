<template>
	<ion-page>
		<ion-content :fullscreen="true">
			<FormView
				v-if="formFields.data"
				ref="formView"
				doctype="Expense Claim"
				v-model="expenseClaim"
				:isSubmittable="true"
				:fields="visibleFields"
				:id="props.id"
				:tabbedView="true"
				:tabs="tabs"
				:showAttachmentView="true"
				@validateForm="validateForm"
			>
				<!-- Child Tables -->
				<template #expenses="{ isFormReadOnly }">
					<ExpensesTable
						v-model:expenseClaim="expenseClaim"
						:currency="currency"
						:isReadOnly="isReadOnly || isFormReadOnly"
						:showAccountingFields="showAccountingFields"
						@addExpenseItem="addExpenseItem"
						@updateExpenseItem="updateExpenseItem"
						@deleteExpenseItem="deleteExpenseItem"
					/>
				</template>

				<template #taxes="{ isFormReadOnly }">
					<ExpenseTaxesTable
						v-if="showAccountingFields"
						v-model:expenseClaim="expenseClaim"
						:currency="currency"
						:isReadOnly="isReadOnly || isFormReadOnly"
						@addExpenseTax="addExpenseTax"
						@updateExpenseTax="updateExpenseTax"
						@deleteExpenseTax="deleteExpenseTax"
					/>
				</template>

				<template #advances="{ isFormReadOnly }">
					<ExpenseAdvancesTable
						v-model:expenseClaim="expenseClaim"
						:currency="currency"
						:isReadOnly="isReadOnly || isFormReadOnly"
					/>
				</template>
			</FormView>
		</ion-content>
	</ion-page>
</template>

<script setup>
import { IonPage, IonContent } from "@ionic/vue"
import { createResource } from "frappe-ui"
import { computed, ref, watch, inject } from "vue"

import FormView from "@/components/FormView.vue"
import ExpensesTable from "@/components/ExpensesTable.vue"
import ExpenseTaxesTable from "@/components/ExpenseTaxesTable.vue"
import ExpenseAdvancesTable from "@/components/ExpenseAdvancesTable.vue"

import useSavedApprover from "@/composables/savedApprover"
import useWorkflow from "@/composables/workflow"
import { getCompanyCurrency } from "@/data/currencies"


const dayjs = inject("$dayjs")

const today = dayjs().format("YYYY-MM-DD")
const isReadOnly = ref(false)

const sessionEmployee = inject("$employee")
const currEmployee = ref(sessionEmployee.data.name)
const employeeCompany = ref(sessionEmployee.data.company)

const props = defineProps({
	id: {
		type: String,
		required: false,
	},
})

const tabs = [
	{ name: "Expenses", lastField: "taxes" },
	{ name: "Advances", lastField: "advances" },
	{ name: "Totals", lastField: "cost_center" },
]

// object to store form data
const expenseClaim = ref({
	employee: currEmployee,
	company: employeeCompany,
})

const currency = computed(() => getCompanyCurrency(expenseClaim.value.company))

// get form fields
const formFields = createResource({
	url: "hrms.api.get_doctype_fields",
	params: { doctype: "Expense Claim" },
	transform(data) {
		let fields = getFilteredFields(data)

		return fields.map((field) => {
			if (field.fieldname === "posting_date") field.default = today
			return applyFilters(field)
		})
	},
	onSuccess(_data) {
		expenseApproverDetails.reload()
		companyDetails.reload()
	},
})
formFields.reload()
const withSavedApprover = useSavedApprover(
	expenseClaim,
	formFields,
	"expense_approver",
	getApproverLabel
)

// resources
const submitPermission = createResource({
	url: "hrms.api.has_submit_permission",
	params: { doctype: "Expense Claim", docname: props.id || "" },
	auto: true,
})

// accounting fields are only for users who can submit the claim, by role or because it is shared with them
const showAccountingFields = computed(() => Boolean(submitPermission.data))

const workflow = useWorkflow("Expense Claim")

// hide instead of removing: FormView splits the tabs by the position of each tab's last field
const visibleFields = computed(() => {
	let fields = withSavedApprover(formFields.data)
	// under a workflow the header shows the claim's state, which approval_status only follows once it is decided
	if (workflow.getWorkflowStateField()) {
		fields = fields.map((field) =>
			field.fieldname === "approval_status" ? { ...field, hidden: true } : field
		)
	}
	if (showAccountingFields.value) return fields

	const first = fields.findIndex((field) => field.fieldname === "accounting_details")
	const last = fields.findIndex((field) => field.fieldname === "cost_center")
	if (first === -1) return fields
	return fields.map((field, idx) =>
		idx >= first && idx <= last ? { ...field, hidden: true } : field
	)
})

const formView = ref(null)

const advances = createResource({
	url: "hrms.hr.doctype.expense_claim.expense_claim.get_advances",
	params: { employee: currEmployee.value },
	auto: !props.id,
	onSuccess(data) {
		if (
			props.id &&
			(expenseClaim.value.docstatus !== 0 ||
				(expenseClaim.value.workflow_state && expenseClaim.value.workflow_state !== "Draft"))
		) {
			return
		}
		// listing the open advances on a saved claim is not a user edit
		if (props.id && formView.value) {
			formView.value.updateWithoutDirty(() => setAdvances(data))
		} else {
			setAdvances(data)
		}
	},
})

const expenseApproverDetails = createResource({
	url: "hrms.api.get_expense_approval_details",
	params: { employee: currEmployee.value },
	onSuccess(data) {
		setExpenseApprover(data)
	},
})

const companyDetails = createResource({
	url: "hrms.api.get_company_cost_center_and_expense_account",
	params: { company: expenseClaim.value.company },
	onSuccess(data) {
		// a saved claim keeps its stored cost center and payable account
		if (props.id) return
		expenseClaim.value.cost_center = data?.cost_center
		expenseClaim.value.payable_account =
			data?.default_expense_claim_payable_account
	},
})

// form scripts
watch(
	() => expenseClaim.value.employee,
	(employee_id) => {
		if (props.id && employee_id !== currEmployee.value) {
			// if employee is not the current user, set form as read only
			setFormReadOnly()
		}
		currEmployee.value = employee_id
		expenseApproverDetails.fetch({ employee: currEmployee.value })
	}
)
watch(
	() => expenseClaim.value.company,
	(company) => {
		employeeCompany.value = company
		companyDetails.fetch({ company: employeeCompany.value })
	}
)
watch(
	() => props.id && expenseClaim.value.expenses,
	(_) => {
		// Open advances are listed for the viewer's own draft only. A colleague's advances are not open
		// to everyone who can open the claim, and that claim keeps the rows it was saved with.
		if (
			expenseClaim.value.docstatus === 0 &&
			expenseClaim.value.employee === sessionEmployee.data.name &&
			(!expenseClaim.value.workflow_state || expenseClaim.value.workflow_state === "Draft")
		) {
			advances.fetch({ employee: expenseClaim.value.employee })
		}
	}
)

watch(
	() => expenseClaim.value.advances,
	(_value) => {
		selectSavedAdvances()
		if (props.id && expenseClaim.value.docstatus !== 0) return
		calculateTotalAdvance()
	},
	{ deep: true }
)

watch(
	() => expenseClaim.value.cost_center,
	() => {
		if (props.id && expenseClaim.value.docstatus !== 0) return
		expenseClaim?.value?.expenses?.forEach((expense) => {
			if (!expense.cost_center) expense.cost_center = expenseClaim.value.cost_center
		})
	}
)

// helper functions
function selectSavedAdvances() {
	// Only a saved row has a name. It is in use until the user unticks it, and saving keeps ticked rows only.
	expenseClaim.value.advances?.forEach((advance) => {
		if (advance.name && advance.selected === undefined) advance.selected = true
	})
}

function setAdvances(data) {
	if (!props.id) expenseClaim.value.advances = []

	data.forEach((advance) => {
		if (
			props.id &&
			expenseClaim.value.advances?.some(
				(entry) => entry.employee_advance === advance.name
			)
		)
			return

		expenseClaim.value.advances?.push({
			employee_advance: advance.name,
			purpose: advance.purpose,
			posting_date: advance.posting_date,
			advance_account: advance.advance_account,
			advance_paid: advance.paid_amount,
			unclaimed_amount: advance.paid_amount - advance.claimed_amount,
			allocated_amount: 0,
		})
	})
}

function getFilteredFields(fields) {
	// reduce noise from the form view by excluding unnecessary fields
	// eg: employee and other details can be fetched from the session user
	const excludeFields = [
		"naming_series",
		"task",
		"taxes_and_charges_sb",
		"advance_payments_sb",
	]
	const extraFields = [
		"employee",
		"employee_name",
		"department",
		"company",
		"remark",
		"is_paid",
		"mode_of_payment",
		"clearance_date",
		"approval_status",
	]

	if (!props.id) excludeFields.push(...extraFields)

	return fields.filter((field) => !excludeFields.includes(field.fieldname))
}

function applyFilters(field) {
	if (field.fieldname === "payable_account") {
		field.linkFilters = {
			report_type: "Balance Sheet",
			account_type: "Payable",
			company: expenseClaim.value.company,
			is_group: 0,
		}
	} else if (field.fieldname === "cost_center") {
		field.linkFilters = {
			company: expenseClaim.value.company,
			is_group: 0,
		}
	} else if (field.fieldname === "project") {
		field.linkFilters = {
			company: expenseClaim.value.company,
		}
	}

	return field
}

function getApproverLabel(approver, fullName) {
	return fullName ? `${approver} : ${fullName}` : approver
}

function setExpenseApprover(data) {
	const expense_approver = formFields.data?.find(
		(field) => field.fieldname === "expense_approver"
	)
	expense_approver.reqd = data?.is_mandatory
	expense_approver.documentList = data?.department_approvers.map(
		(approver) => ({
			label: getApproverLabel(approver.name, approver.full_name),
			value: approver.name,
		})
	)

	// a saved claim keeps the approver it was filed with
	if (!props.id && !expenseClaim.value.expense_approver) {
		expenseClaim.value.expense_approver = data?.expense_approver
		expenseClaim.value.expense_approver_name = data?.expense_approver_name
	}
}

function addExpenseItem(item) {
	if (!expenseClaim.value.expenses) expenseClaim.value.expenses = []
	expenseClaim.value.expenses.push(item)
	calculateTotals()
	calculateTaxes()
	allocateAdvanceAmount()
}

function updateExpenseItem(item, idx) {
	expenseClaim.value.expenses[idx] = item
	calculateTotals()
	calculateTaxes()
	allocateAdvanceAmount()
}

function deleteExpenseItem(idx) {
	expenseClaim.value.expenses.splice(idx, 1)
	calculateTotals()
	calculateTaxes()
	allocateAdvanceAmount()
}

function addExpenseTax(item) {
	if (!expenseClaim.value.taxes) expenseClaim.value.taxes = []
	expenseClaim.value.taxes.push(item)
	calculateTaxes()
	allocateAdvanceAmount()
}

function updateExpenseTax(item, idx) {
	expenseClaim.value.taxes[idx] = item
	calculateTaxes()
	allocateAdvanceAmount()
}

function deleteExpenseTax(idx) {
	expenseClaim.value.taxes.splice(idx, 1)
	calculateTaxes()
	allocateAdvanceAmount()
}

function calculateTotals() {
	let total_claimed_amount = 0
	let total_sanctioned_amount = 0

	expenseClaim.value?.expenses?.forEach((item) => {
		total_claimed_amount += parseFloat(item.amount)
		total_sanctioned_amount += parseFloat(item.sanctioned_amount)
	})

	expenseClaim.value.total_claimed_amount = total_claimed_amount
	expenseClaim.value.total_sanctioned_amount = total_sanctioned_amount
	calculateGrandTotal()
}

function calculateTaxes() {
	let total_taxes_and_charges = 0

	expenseClaim.value?.taxes?.forEach((item) => {
		if (item.rate) {
			item.tax_amount =
				parseFloat(expenseClaim.value.total_sanctioned_amount) *
				parseFloat(item.rate / 100)
		}

		item.total =
			parseFloat(item.tax_amount) +
			parseFloat(expenseClaim.value.total_sanctioned_amount)
		total_taxes_and_charges += parseFloat(item.tax_amount)
	})
	expenseClaim.value.total_taxes_and_charges = total_taxes_and_charges
	calculateGrandTotal()
}

function calculateGrandTotal() {
	expenseClaim.value.grand_total =
		parseFloat(expenseClaim.value.total_sanctioned_amount || 0) +
		parseFloat(expenseClaim.value.total_taxes_and_charges || 0) -
		parseFloat(expenseClaim.value.total_advance_amount || 0)
}

function allocateAdvanceAmount() {
	// allocate reqd advance amount
	let amount_to_be_allocated =
		parseFloat(expenseClaim.value.total_sanctioned_amount) +
		parseFloat(expenseClaim.value.total_taxes_and_charges)
	let total_advance_amount = 0

	expenseClaim?.value?.advances?.forEach((advance) => {
		if (amount_to_be_allocated >= parseFloat(advance.unclaimed_amount)) {
			advance.allocated_amount = parseFloat(advance.unclaimed_amount)
			amount_to_be_allocated -= parseFloat(advance.allocated_amount)
		} else {
			advance.allocated_amount = amount_to_be_allocated
			amount_to_be_allocated = 0
		}

		advance.selected = advance.allocated_amount > 0 ? true : false
		total_advance_amount += parseFloat(advance.allocated_amount)
	})
	expenseClaim.value.total_advance_amount = total_advance_amount
	calculateGrandTotal()
}

function calculateTotalAdvance() {
	// update total advance amount as per user selection & edited values
	let total_advance_amount = 0

	expenseClaim?.value?.advances?.forEach((advance) => {
		if (advance.selected) {
			total_advance_amount += parseFloat(advance.allocated_amount)
		}
	})
	expenseClaim.value.total_advance_amount = total_advance_amount
	calculateGrandTotal()
}

function setFormReadOnly() {
	if (props.id && expenseClaim.value.expense_approver !== currEmployee.value) return
	formFields.data.map((field) => (field.read_only = true))
	isReadOnly.value = true
}

function validateForm() {
	// set selected advances
	if (!expenseClaim?.value?.advances) return

	expenseClaim.value.advances = expenseClaim?.value?.advances?.filter(
		(advance) => advance.selected
	)
	expenseClaim?.value?.expenses?.forEach((expense) => {
		if (!expense.cost_center) expense.cost_center = expenseClaim.value.cost_center
	})
}
</script>
