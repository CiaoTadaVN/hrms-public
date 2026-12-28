import { createResource, toast } from "frappe-ui"
import { computed } from "vue"
import { userResource } from "@/data/user"
import { translate as __ } from "@/plugins/translationsPlugin"

export default function useWorkflow(doctype) {
	const workflowDoc = createResource({
		url: "hrms.api.get_workflow",
		params: { doctype: doctype },
		cache: ["hrms:workflow", doctype],
	})
	workflowDoc.reload()

	const hasWorkflow = computed(() => {
		const workflowData = workflowDoc?.data
		return Boolean(Object.keys(workflowData || {}).length > 0)
	})

	const getWorkflowStateField = () => {
		// NOTE: checkbox labelled 'Don't Override Status' is named override_status hence the inverted logic
		return !workflowDoc.data?.override_status
			? workflowDoc.data?.workflow_state_field
			: ""
	}

	const getDefaultState = (docstatus) => {
		return workflowDoc.data?.states.find(
			(state) => state.doc_status == docstatus
		)
	}

	const getTransitions = async (doc) => {
		const transitions = createResource({
			url: "frappe.model.workflow.get_transitions",
			params: { doc: doc },
			transform: (data) => {
				const user = userResource?.data?.name
				const isSelfApproval = user !== "Administrator" && user == doc.owner

				const actions = data
					.filter(
						(transition) => transition.allow_self_approval || !isSelfApproval
					)
					.map((transition) => transition.action)

				// the server returns one transition for each allowed role the user has
				return [...new Set(actions)]
			},
		})

		return await transitions.reload()
	}

	const getDocumentStateRoles = (state) => {
		return workflowDoc.data?.states
			.filter((s) => s.state == state)
			.map((s) => s.allow_edit)
	}

	const isReadOnly = (doc) => {
		const state_fieldname = workflowDoc.data?.workflow_state_field
		if (!state_fieldname) return false

		const state = doc[state_fieldname] || getDefaultState(doc.docstatus)

		const roles = getDocumentStateRoles(state)
		return !roles.some((role) => userResource.data.roles.includes(role))
	}

	// The Expense Claim workflow ends at the decision, so a decided claim keeps the stock Cancel button.
	// A workflow that can still move the claim from its state offers its own actions instead.
	const keepsStockCancel = (doc) => {
		if (doctype !== "Expense Claim" || doc?.docstatus !== 1 || !hasWorkflow.value) return false
		const state = doc[workflowDoc.data.workflow_state_field]
		return !workflowDoc.data.transitions.some((transition) => transition.state === state)
	}

	const applyWorkflow = async (doc, action) => {
		const translatedAction = __(action, null, doctype)
		const applyWorkflow = createResource({
			url: "frappe.model.workflow.apply_workflow",
			params: { doc: doc, action: action },
			onSuccess() {
				toast({
					title: __("Success"),
					text: __("Workflow action '{0}' applied successfully", [translatedAction]),
					icon: "check-circle",
					position: "bottom-center",
					iconClasses: "text-green-500",
				})
			},
			onError() {
				toast({
					title: __("Error"),
					text: __("Error applying workflow action: {0}", [translatedAction]),
					icon: "alert-circle",
					position: "bottom-center",
					iconClasses: "text-red-500",
				})
				console.log(`Error applying workflow action: ${action}`)
			},
		})
		await applyWorkflow.reload()
	}

	return {
		hasWorkflow,
		workflowDoc,
		getWorkflowStateField,
		getTransitions,
		getDocumentStateRoles,
		isReadOnly,
		keepsStockCancel,
		applyWorkflow,
	}
}
