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
import { createResource, Autocomplete, debounce } from "frappe-ui"
import { ref, computed, watch, inject } from "vue"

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
const autocompleteRef = ref(null)
const searchText = ref("")
const selectedLabels = ref({})
const hasUserChanged = ref(false)
let loadedDoctype = ""
let loadedFiltersKey = ""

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
			const title = doc?.description?.split(",")?.[0]
			return {
				label: title && title !== doc.value ? `${title} : ${doc.value}` : doc.value,
				value: doc.value,
			}
		})
	},
})

const mergedOptions = computed(() => {
	const list = Array.isArray(options.data) ? options.data : []
	if (!props.modelValue) return list
	if (list.some((opt) => opt?.value === props.modelValue)) return list

	const cached = selectedLabels.value[props.modelValue]
	if (cached) {
		return [{ label: cached, value: props.modelValue }, ...list]
	}

	let title = !hasUserChanged.value ? props.displayLabel : ""
	if (!title && props.doctype === "Employee" && sessionEmployee?.data?.name === props.modelValue) {
		title = sessionEmployee.data.employee_name || sessionEmployee.data.first_name || ""
	}
	const label = title && title !== props.modelValue ? `${title} : ${props.modelValue}` : props.modelValue
	return [{ label, value: props.modelValue }, ...list]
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
