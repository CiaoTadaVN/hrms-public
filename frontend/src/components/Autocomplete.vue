<template>
	<Combobox v-model="selectedValue" :multiple="multiple" nullable v-slot="{ open: isComboboxOpen }">
		<Popover class="w-full" v-model:show="showOptions" :popover-class="popoverClass" ref="rootRef">
			<template #target="{ open: openPopover, togglePopover }">
				<slot name="target" v-bind="{ open: openPopover, togglePopover }">
					<div class="w-full">
						<button
							class="flex h-7 w-full items-center justify-between gap-2 rounded bg-surface-gray-2 px-2 py-1 transition-colors hover:bg-surface-gray-3 border border-transparent focus:border-outline-gray-4 focus:outline-none focus:ring-2 focus:ring-outline-gray-3"
							:class="{ 'bg-surface-gray-3': isComboboxOpen }"
							@click="() => togglePopover()"
						>
							<div class="flex items-center overflow-hidden">
								<slot name="prefix" />
								<span class="truncate text-base leading-5 text-ink-gray-8" v-if="displayValue">
									{{ displayValue }}
								</span>
								<span class="text-base leading-5 text-ink-gray-4" v-else>
									{{ placeholder || "" }}
								</span>
							</div>
							<FeatherIcon name="chevron-down" class="h-4 w-4 text-ink-gray-5" aria-hidden="true" />
						</button>
					</div>
				</slot>
			</template>
			<template #body="{ isOpen, togglePopover }">
				<div v-show="isOpen">
					<div class="relative mt-1 rounded-lg bg-surface-modal text-base shadow-2xl" :class="bodyClasses">
						<ComboboxOptions
							class="max-h-[15rem] overflow-y-auto px-1.5 pb-1.5"
							:class="{ 'pt-1.5': hideSearch }"
							:data-testid="listTestId"
							static
						>
							<div
								v-if="!hideSearch"
								class="sticky top-0 z-10 flex items-stretch space-x-1.5 bg-surface-modal py-1.5"
							>
								<div class="relative w-full">
									<ComboboxInput
										ref="searchInput"
										class="form-input w-full focus:bg-surface-gray-3 hover:bg-surface-gray-4 text-ink-gray-8"
										type="text"
										:value="query"
										:data-testid="searchTestId"
										@change="query = $event.target.value"
										autocomplete="off"
										:placeholder="searchPlaceholder ?? __('Search')"
									/>
									<button class="absolute right-0 inline-flex h-7 w-7 items-center justify-center" @click="clearAll">
										<FeatherIcon name="x" class="w-4 text-ink-gray-8" />
									</button>
								</div>
							</div>
							<div v-for="group in groups" :key="group.key" v-show="group.items.length > 0">
								<div
									v-if="group.group && !group.hideLabel"
									class="sticky top-10 truncate bg-surface-modal px-2.5 py-1.5 text-sm font-medium text-ink-gray-5"
								>
									{{ group.group }}
								</div>
								<ComboboxOption
									as="template"
									v-for="(option, idx) in group.items.slice(0, 50)"
									:key="idx"
									:value="option"
									v-slot="{ active, selected }"
								>
									<li
										:class="[
											'flex cursor-pointer items-center justify-between rounded px-2.5 py-1.5 text-base',
											{ 'bg-surface-gray-3': active },
										]"
									>
										<div class="flex flex-1 gap-2 overflow-hidden items-center">
											<div v-if="$slots['item-prefix'] || multiple" class="flex flex-shrink-0">
												<slot name="item-prefix" v-bind="{ active, selected, option }">
													<FeatherIcon
														name="check"
														v-if="isOptionSelected(option)"
														class="h-4 w-4 text-ink-gray-7"
													/>
													<div v-else class="h-4 w-4" />
												</slot>
											</div>
											<span class="flex-1 truncate text-ink-gray-7">
												{{ getLabel(option) }}
											</span>
										</div>

										<div v-if="$slots['item-suffix'] || option?.description" class="ml-2 flex-shrink-0">
											<slot name="item-suffix" v-bind="{ active, selected, option }">
												<div v-if="option?.description" class="text-sm text-ink-gray-5">
													{{ option.description }}
												</div>
											</slot>
										</div>
									</li>
								</ComboboxOption>
							</div>
							<li v-if="groups.length == 0" class="rounded-md px-2.5 py-1.5 text-base text-ink-gray-5">
								{{ noResultsText ?? __("No results found") }}
							</li>
						</ComboboxOptions>

						<div v-if="$slots.footer || multiple" class="border-t p-1">
							<slot name="footer" v-bind="{ togglePopover }">
								<div v-if="multiple" class="flex items-center justify-end">
									<Button
										v-if="!areAllOptionsSelected"
										:label="selectAllLabel ?? __('Select All')"
										@click.stop="selectAll"
									/>
									<Button
										v-if="areAllOptionsSelected"
										:label="clearAllLabel ?? __('Clear All')"
										@click.stop="clearAll"
									/>
								</div>
							</slot>
						</div>
					</div>
				</div>
			</template>
		</Popover>
	</Combobox>
</template>

<script setup>
// Local copy of the frappe-ui 0.1.105 Autocomplete. The upstream component has "Search",
// "No results found", "Select All" and "Clear All" written into its template with no prop or
// slot to change them, so the texts (and the test ids) are props here. Keep the rest in step
// with upstream when frappe-ui is upgraded.
import { Combobox, ComboboxInput, ComboboxOption, ComboboxOptions } from "@headlessui/vue"
import { computed, inject, nextTick, ref, watch } from "vue"
import { Button, FeatherIcon, Popover } from "frappe-ui"

const props = defineProps({
	options: { type: Array, default: () => [] },
	modelValue: { type: [String, Number, Boolean, Object, Array], default: null },
	multiple: { type: Boolean, default: false },
	hideSearch: { type: Boolean, default: false },
	placeholder: String,
	bodyClasses: [String, Array],
	// Translated by default; pass a text only to word it differently on one screen.
	searchPlaceholder: String,
	noResultsText: String,
	selectAllLabel: String,
	clearAllLabel: String,
	searchTestId: String,
	listTestId: String,
	// Match "tran" with "Trần" (Vietnamese names are searched without accents).
	ignoreAccents: { type: Boolean, default: false },
	// Class for the floating list, e.g. to raise it above a sheet that sits over the page.
	popoverClass: [String, Array, Object],
})
const emit = defineEmits(["update:modelValue", "update:query"])

const __ = inject("$translate")

const searchInput = ref()
const showOptions = ref(false)
const query = ref("")

const isOption = (option) => typeof option === "object"
const isOptionGroup = (option) => typeof option === "object" && "items" in option && "group" in option

const normalizeText = (text) => {
	const lowered = String(text ?? "").toLowerCase()
	if (!props.ignoreAccents) return lowered
	return lowered
		.normalize("NFD")
		.replace(/[\u0300-\u036f]/g, "")
		.replace(/đ/g, "d")
}

const sanitizeOptions = (options) => {
	if (!options) return []
	// in case the options are just values, convert them to objects
	return options.map((option) => (isOption(option) ? option : { label: option.toString(), value: option }))
}

const filterOptions = (options) => {
	if (!query.value) return options
	const needle = normalizeText(query.value.trim())
	return options.filter((option) => {
		return normalizeText(option.label).includes(needle) || normalizeText(option.value).includes(needle)
	})
}

const groups = computed(() => {
	if (!props.options?.length) return []

	let groups
	if (isOptionGroup(props.options[0])) {
		groups = props.options
	} else {
		groups = [{ group: "", items: sanitizeOptions(props.options), hideLabel: false }]
	}

	return groups
		.map((group, i) => ({
			key: i,
			group: group.group,
			hideLabel: group.hideLabel,
			items: filterOptions(sanitizeOptions(group.items || [])),
		}))
		.filter((group) => group.items.length > 0)
})

const allOptions = computed(() => groups.value.flatMap((group) => group.items))

// The chosen option is looked up among all options, not the filtered ones, so its label stays
// on the closed control while the search box holds text that does not match it.
const everyOption = computed(() => {
	if (!props.options?.length) return []
	const raw = isOptionGroup(props.options[0]) ? props.options.flatMap((group) => group.items || []) : props.options
	return sanitizeOptions(raw)
})

const findOption = (option) => {
	if (!option) return option
	const value = isOption(option) ? option.value : option
	return everyOption.value.find((o) => o.value === value)
}

const selectedValue = computed({
	get() {
		if (!props.multiple) {
			return findOption(props.modelValue)
		}
		// in case of `multiple`, modelValue is an array of values
		// if the modelValue is a list of values, convert them to options
		const values = props.modelValue
		if (!values) return []
		return isOption(values[0]) ? values : values.map((v) => findOption(v))
	},
	set(val) {
		query.value = ""
		if (val && !props.multiple) showOptions.value = false
		emit("update:modelValue", val)
	},
})

const getLabel = (option) => {
	if (isOption(option)) {
		return option?.label || option?.value || "No label"
	}
	return option
}

const displayValue = computed(() => {
	if (!selectedValue.value) return ""
	if (!props.multiple) {
		return getLabel(selectedValue.value)
	}
	return selectedValue.value.map((v) => getLabel(v)).join(", ")
})

const isOptionSelected = (option) => {
	if (!selectedValue.value) return false
	const value = isOption(option) ? option.value : option
	if (!props.multiple) {
		return selectedValue.value === value
	}
	return selectedValue.value.find((v) => (isOption(v) ? v.value === value : v === value))
}

const areAllOptionsSelected = computed(() => {
	if (!props.multiple) return false
	return allOptions.value.length === selectedValue.value?.length
})

const selectAll = () => {
	selectedValue.value = allOptions.value
}

const clearAll = () => {
	selectedValue.value = props.multiple ? [] : undefined
}

watch(
	() => query.value,
	() => {
		emit("update:query", query.value)
	}
)

watch(
	() => showOptions.value,
	() => {
		if (showOptions.value) {
			nextTick(() => searchInput.value?.$el.focus())
		}
	}
)

const rootRef = ref()

const togglePopover = () => {
	showOptions.value = !showOptions.value
}

defineExpose({
	rootRef,
	togglePopover,
})
</script>
