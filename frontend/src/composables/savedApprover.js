import { frappeRequest } from "frappe-ui"
import { computed, ref, watch } from "vue"

// The approver list holds only the current approvers of the employee. This keeps the approver
// stored on a saved document among the options, without changing the document.
export default function useSavedApprover(doc, formFields, fieldname, getLabel) {
	// only the id: a name stored on the document may be out of date, or read "You"
	const saved = ref("")
	// keyed by the approver asked about, so a late answer is not shown for another one
	const fullNames = ref({})
	// runs when the document is loaded, reloaded or saved, not when one of its fields is edited
	watch(doc, (value) => {
		saved.value = (value?.name && value[fieldname]) || ""
	})
	const missingApprover = computed(() => {
		const approver = saved.value
		const list = formFields.data?.find((field) => field.fieldname === fieldname)?.documentList
		if (!approver || !Array.isArray(list)) return ""
		return list.some((option) => option.value === approver) ? "" : approver
	})
	watch(missingApprover, async (approver) => {
		if (!approver) return
		try {
			// asked through the document, because not everyone may look up other users
			fullNames.value[approver] = await frappeRequest({
				url: "/api/method/hrms.api.get_saved_approver_name",
				method: "POST",
				params: { doctype: doc.value.doctype, docname: doc.value.name },
			})
		} catch {
			// the label stays the user id
		}
	})
	return (fields) => {
		const value = missingApprover.value
		if (!value) return fields
		const label = getLabel(value, fullNames.value[value])
		return fields.map((field) => {
			if (field.fieldname !== fieldname) return field
			return { ...field, documentList: [...field.documentList, { label, value }] }
		})
	}
}
