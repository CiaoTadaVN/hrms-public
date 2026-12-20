<template>
	<div
		role="alert"
		data-testid="mob-device-banner"
		class="w-full rounded-lg border border-orange-300 bg-orange-50 p-4 flex flex-col gap-3"
	>
		<div class="flex items-start gap-2.5">
			<FeatherIcon name="smartphone" class="w-5 h-5 text-orange-600 shrink-0 mt-0.5" />
			<div class="flex flex-col gap-1">
				<div class="text-sm font-bold text-orange-900">
					{{ __("Attendance device not registered") }}
				</div>
				<div class="text-xs leading-relaxed text-orange-800">
					{{
						__(
							"Register this device and browser with an 8-character one-time code from your Branch Manager or HR before checking in."
						)
					}}
				</div>
			</div>
		</div>
		<Button
			variant="solid"
			data-testid="mob-device-register-btn"
			class="min-h-[44px] w-full sm:w-auto self-start bg-orange-600 hover:bg-orange-700 text-white text-sm font-semibold px-4"
			@click="$emit('register')"
		>
			{{ __("Register Now") }}
		</Button>
	</div>
</template>

<script setup>
import { inject } from "vue"
import { FeatherIcon } from "frappe-ui"

const __ = inject("$translate")

defineEmits(["register"])
</script>
