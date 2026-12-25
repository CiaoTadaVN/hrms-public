import { call } from "frappe-ui"

// the advance screens expose accounting data, so only users who may edit it can open them
async function guardAccountingAccess(to) {
	try {
		const allowed = await call(
			"hrms.hr.doctype.employee_advance.employee_advance.can_edit_accounting_fields",
			{ docname: to.params.id || "" }
		)
		if (allowed) return
	} catch (error) {
		console.error("Failed to check Employee Advance access", error)
	}
	return { name: "Home", replace: true }
}

const routes = [
	{
		name: "EmployeeAdvanceListView",
		path: "/employee-advances",
		beforeEnter: guardAccountingAccess,
		component: () => import("@/views/employee_advance/List.vue"),
	},
	{
		name: "EmployeeAdvanceFormView",
		path: "/employee-advances/new",
		beforeEnter: guardAccountingAccess,
		component: () => import("@/views/employee_advance/Form.vue"),
	},
	{
		name: "EmployeeAdvanceDetailView",
		path: "/employee-advances/:id",
		props: true,
		beforeEnter: guardAccountingAccess,
		component: () => import("@/views/employee_advance/Form.vue"),
	},
]

export default routes
