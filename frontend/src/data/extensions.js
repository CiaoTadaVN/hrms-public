import { reactive } from "vue"
import { frappeRequest } from "frappe-ui"

const devState = reactive({
	extensions: null,
	pending: null,
})

function readBootExtensions() {
	const bootExt = window.frappe?.boot?.hrms_ui_extensions
	if (bootExt && typeof bootExt === "object" && Object.keys(bootExt).length > 0) {
		return bootExt
	}
	return devState.extensions || bootExt || {}
}

export function getExtensions() {
	return readBootExtensions()
}

export async function loadExtensions() {
	const bootExt = window.frappe?.boot?.hrms_ui_extensions
	if (bootExt && typeof bootExt === "object" && Object.keys(bootExt).length > 0) {
		return bootExt
	}
	if (devState.extensions) {
		return devState.extensions
	}
	if (import.meta.env.DEV) {
		const methodPath =
			window.frappe?.boot?.hrms_ui_extensions_method ||
			import.meta.env.VITE_HRMS_EXTENSIONS_METHOD
		if (!methodPath) {
			return readBootExtensions()
		}
		if (!devState.pending) {
			devState.pending = frappeRequest({
				url: `/api/method/${methodPath}`,
			})
				.then((res) => {
					const data = res?.message ?? res ?? {}
					const normalized = data && typeof data === "object" ? data : {}
					devState.extensions = normalized
					if (!window.frappe) window.frappe = {}
					if (!window.frappe.boot) window.frappe.boot = {}
					window.frappe.boot.hrms_ui_extensions = normalized
					return normalized
				})
				.catch(() => ({}))
				.finally(() => {
					devState.pending = null
				})
		}
		return devState.pending
	}
	return readBootExtensions()
}

export function getExtensionMethod(group, key, fallback = "") {
	if (!group || !key) return fallback
	const ext = getExtensions()
	return ext?.[group]?.[key] || fallback
}

export function isModuleHidden(moduleName) {
	if (!moduleName) return false
	const hidden = getExtensions()?.hidden_modules
	return Array.isArray(hidden) && hidden.includes(moduleName)
}
