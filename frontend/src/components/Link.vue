<template>
	<div class="hrms-link-touch">
		<Autocomplete
			ref="autocompleteRef"
			size="sm"
			v-model="value"
			:placeholder="__('Select {0}', [__(doctype)])"
			:options="mergedOptions"
			:class="disabled ? 'pointer-events-none' : ''"
			:disabled="disabled"
			@update:query="handleQueryUpdate"
		/>
	</div>
</template>

<script setup>
import { createResource, debounce } from "frappe-ui"
import { ref, computed, watch, inject } from "vue"

import Autocomplete from "@/components/Autocomplete.vue"

const props = defineProps({
	doctype: {
		type: String,
		required: true,
	},
	modelValue: {
		type: String,
		required: false,
		default: "",
	},
	displayLabel: {
		type: String,
		required: false,
		default: "",
	},
	filters: {
		type: Object,
		default: {},
	},
	disabled: {
		type: Boolean,
		default: false,
	},
})

const emit = defineEmits(["update:modelValue"])

const sessionEmployee = inject("$employee", null)
const __ = inject("$translate")
const autocompleteRef = ref(null)
const searchText = ref("")
const selectedLabels = ref({})
const hasUserChanged = ref(false)
let loadedDoctype = ""
let loadedFiltersKey = ""

// Records of these types are named in English; show their translated name as the label.
const TRANSLATED_NAME_DOCTYPES = ["Expense Claim Type"]

function formatOptionLabel(title, optionValue) {
	const cleanTitle = typeof title === "string" ? title.trim() : ""
	if (!cleanTitle || cleanTitle === optionValue) {
		return TRANSLATED_NAME_DOCTYPES.includes(props.doctype) ? __(optionValue) : optionValue
	}
	if (optionValue && cleanTitle.endsWith(`: ${optionValue}`)) return cleanTitle
	return `${cleanTitle} : ${optionValue}`
}

watch(
	() => props.displayLabel,
	() => {
		hasUserChanged.value = false
	}
)

const value = computed({
	get: () => props.modelValue,
	set: (val) => {
		hasUserChanged.value = true
		if (val && typeof val === "object" && val.value !== undefined) {
			if (val.label) selectedLabels.value[val.value] = val.label
			emit("update:modelValue", val.value || "")
		} else {
			emit("update:modelValue", val || "")
		}
	},
})

const options = createResource({
	url: "frappe.desk.search.search_link",
	params: {
		doctype: props.doctype,
		txt: searchText.value,
		filters: props.filters,
	},
	method: "POST",
	transform: (data) => {
		return (data || []).map((doc) => {
			const rawLabel = typeof doc?.label === "string" ? doc.label.trim() : ""
			const rawDesc = typeof doc?.description === "string" ? doc.description.split(",")?.[0]?.trim() : ""
			const title =
				(rawLabel && rawLabel !== doc.value ? rawLabel : "") ||
				(rawDesc && rawDesc !== doc.value ? rawDesc : "")
			return {
				label: formatOptionLabel(title, doc.value),
				value: doc.value,
			}
		})
	},
})

const fallbackLabel = computed(() => {
	if (!props.modelValue) return ""

	const cached = selectedLabels.value[props.modelValue]
	if (cached && cached !== props.modelValue) return cached

	let title = !hasUserChanged.value ? props.displayLabel : ""
	if (!title && props.doctype === "Employee" && sessionEmployee?.data?.name === props.modelValue) {
		title = sessionEmployee.data.employee_name || sessionEmployee.data.first_name || ""
	}
	return formatOptionLabel(title, props.modelValue)
})

const mergedOptions = computed(() => {
	const list = Array.isArray(options.data) ? options.data : []
	if (!props.modelValue) return list

	const existingIdx = list.findIndex((opt) => opt?.value === props.modelValue)
	if (existingIdx !== -1) {
		const existing = list[existingIdx]
		if (existing?.label && existing.label !== props.modelValue) {
			return list
		}
		if (fallbackLabel.value && fallbackLabel.value !== props.modelValue) {
			return list.map((opt, idx) =>
				idx === existingIdx ? { ...opt, label: fallbackLabel.value } : opt
			)
		}
		return list
	}

	return [{ label: fallbackLabel.value || props.modelValue, value: props.modelValue }, ...list]
})

const reloadOptions = (searchTextVal) => {
	loadedDoctype = props.doctype
	loadedFiltersKey = JSON.stringify(props.filters || {})
	options.update({
		params: {
			txt: searchTextVal,
			doctype: props.doctype,
			filters: props.filters,
		},
	})
	options.reload()
}

const handleQueryUpdate = debounce((newQuery) => {
	if (props.disabled) return
	const val = newQuery || ""

	if (val === "" && props.modelValue) return

	if (searchText.value === val) return
	searchText.value = val
	reloadOptions(val)
}, 300)

watch(
	[() => props.doctype, () => props.disabled, () => JSON.stringify(props.filters || {})],
	([doctype, disabled, filtersKey]) => {
		if (!doctype) return
		if (doctype !== loadedDoctype) {
			searchText.value = ""
			options.reset?.()
		}
		if (disabled) return
		if (
			doctype === loadedDoctype &&
			filtersKey === loadedFiltersKey &&
			(Array.isArray(options.data) || options.loading)
		) {
			return
		}
		reloadOptions("")
	},
	{ immediate: true }
)
</script>
