<template>
	<div class="flex p-1 bg-gray-200 rounded">
		<button
			v-for="button in buttons"
			:key="button.key ?? button.label ?? button"
			class="min-h-[44px] px-4 py-2 transition-all rounded-[7px] flex-auto font-medium text-sm sm:text-base"
			:class="
				modelValue === (button.key ?? button.label ?? button)
					? 'bg-white drop-shadow text-gray-900'
					: 'text-gray-600'
			"
			@click="$emit('update:modelValue', button.key ?? button.label ?? button)"
		>
			{{ button.label ?? __(button) }}
		</button>
	</div>
</template>

<script setup>
const props = defineProps({
	buttons: {
		type: Array,
		required: true,
	},
	modelValue: {
		type: String,
	},
})

defineEmits(["update:modelValue"])
</script>
