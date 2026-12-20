import { reactive } from "vue"
import { frappeRequest } from "frappe-ui"

const VALID_METHOD_RE = /^[a-zA-Z_][a-zA-Z0-9_]*(\.[a-zA-Z_][a-zA-Z0-9_]*)+$/

const extState = reactive({
	extensions:
		window.frappe?.boot?.hrms_ui_extensions &&
		typeof window.frappe.boot.hrms_ui_extensions === "object" &&
		Object.keys(window.frappe.boot.hrms_ui_extensions).length > 0
			? window.frappe.boot.hrms_ui_extensions
			: null,
	pending: null,
})

function isValidMethodPath(path) {
	return typeof path === "string" && VALID_METHOD_RE.test(path.trim())
}

function readBootExtensions() {
	if (extState.extensions && Object.keys(extState.extensions).length > 0) {
		return extState.extensions
	}
	const bootExt = window.frappe?.boot?.hrms_ui_extensions
	if (bootExt && typeof bootExt === "object" && Object.keys(bootExt).length > 0) {
		return bootExt
	}
	return extState.extensions || bootExt || {}
}

export function getExtensions() {
	return readBootExtensions()
}

export async function refreshExtensions() {
	const methodPath =
		window.frappe?.boot?.hrms_ui_extensions_method ||
		(import.meta.env.DEV ? import.meta.env.VITE_HRMS_EXTENSIONS_METHOD : "")
	if (!isValidMethodPath(methodPath)) {
		return readBootExtensions()
	}
	const req = frappeRequest({
		url: `/api/method/${methodPath.trim()}`,
	})
		.then((res) => {
			const data = res?.message ?? res ?? {}
			const normalized = data && typeof data === "object" ? data : {}
			extState.extensions = normalized
			if (!window.frappe) window.frappe = {}
			if (!window.frappe.boot) window.frappe.boot = {}
			window.frappe.boot.hrms_ui_extensions = normalized
			return normalized
		})
		.catch(() => readBootExtensions())
		.finally(() => {
			if (extState.pending === req) {
				extState.pending = null
			}
		})
	extState.pending = req
	return req
}

export async function loadExtensions() {
	if (extState.pending) {
		return extState.pending
	}
	const existing = readBootExtensions()
	if (existing && Object.keys(existing).length > 0) {
		return existing
	}
	return refreshExtensions()
}

export function getExtensionMethod(group, key, fallback = "") {
	if (!group || !key) return fallback
	const ext = getExtensions()
	const value = ext?.[group]?.[key]
	if (isValidMethodPath(value)) {
		return value.trim()
	}
	return fallback
}

export function isModuleHidden(moduleName) {
	if (!moduleName) return false
	const hidden = getExtensions()?.hidden_modules
	return Array.isArray(hidden) && hidden.includes(moduleName)
}
