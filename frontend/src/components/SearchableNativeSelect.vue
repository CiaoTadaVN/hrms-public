<template>
	<div class="flex flex-col gap-1">
		<input
			v-model="query"
			type="search"
			:data-testid="searchTestId"
			:placeholder="searchPlaceholder"
			:disabled="disabled"
			class="min-h-[40px] w-full rounded-lg border border-gray-300 px-3 text-sm text-gray-900 bg-white"
		/>
		<select
			:id="selectId || undefined"
			:value="modelValue"
			:data-testid="selectTestId"
			:disabled="disabled"
			class="min-h-[44px] w-full rounded-lg border border-gray-300 px-3 text-sm text-gray-900 bg-white"
			@change="$emit('update:modelValue', $event.target.value)"
		>
			<option v-if="placeholderOption !== ''" value="">{{ placeholderOption }}</option>
			<option v-for="opt in renderedOptions" :key="opt.value" :value="opt.value">
				{{ opt.label }}
			</option>
		</select>
		<span
			v-if="normQuery && !hasMatches"
			:data-testid="emptyTestId"
			class="text-xs text-gray-500"
		>
			{{ emptyMessage }}
		</span>
	</div>
</template>

<script setup>
import { computed, ref, watch } from "vue"
import { normalizeViText } from "@/utils/vietnameseSearch"

const props = defineProps({
	modelValue: { type: String, default: "" },
	options: { type: Array, default: () => [] },
	placeholderOption: { type: String, default: "" },
	searchPlaceholder: { type: String, default: "" },
	emptyMessage: { type: String, default: "" },
	selectTestId: { type: String, default: undefined },
	searchTestId: { type: String, default: undefined },
	emptyTestId: { type: String, default: undefined },
	selectId: { type: String, default: "" },
	disabled: { type: Boolean, default: false },
	resetKey: { type: [String, Number, Boolean], default: "" },
})

defineEmits(["update:modelValue"])

const query = ref("")

watch(
	() => props.resetKey,
	() => {
		query.value = ""
	}
)

const normQuery = computed(() => normalizeViText(query.value))

const matchState = computed(() => {
	const list = Array.isArray(props.options) ? props.options : []
	const q = normQuery.value
	if (!q) {
		return { renderedOptions: list, hasMatches: list.length > 0 }
	}
	const matched = list.filter((opt) =>
		normalizeViText(opt.searchText || opt.label || opt.value).includes(q)
	)
	const result = matched.slice()
	if (props.modelValue && !result.some((opt) => opt.value === props.modelValue)) {
		const selected = list.find((opt) => opt.value === props.modelValue) || {
			value: props.modelValue,
			label: props.modelValue,
		}
		result.unshift(selected)
	}
	return { renderedOptions: result, hasMatches: matched.length > 0 }
})

const renderedOptions = computed(() => matchState.value.renderedOptions)
const hasMatches = computed(() => matchState.value.hasMatches)
</script>
