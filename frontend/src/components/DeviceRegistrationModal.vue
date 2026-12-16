<template>
	<div
		v-if="modelValue"
		role="dialog"
		aria-modal="true"
		data-testid="mob-device-modal"
		class="fixed inset-0 z-[10010] bg-gray-900/50 flex items-center justify-center p-4"
		@click.self="closeModal"
	>
		<div class="bg-white rounded-xl w-full max-w-sm p-5 shadow-xl flex flex-col gap-3">
			<div class="flex items-center justify-between gap-2">
				<h3 class="text-base font-bold text-gray-900">
					{{ __("Attendance device setup") }}
				</h3>
				<button
					type="button"
					data-testid="mob-device-close-icon"
					class="min-h-[44px] min-w-[44px] flex items-center justify-center rounded-lg text-gray-500 hover:bg-gray-100"
					:aria-label="__('Close')"
					@click="closeModal"
				>
					<FeatherIcon name="x" class="w-5 h-5" />
				</button>
			</div>

			<p class="text-xs text-gray-600 leading-relaxed">
				{{
					__(
						"Register this device and browser with an 8-character one-time code from your Branch Manager or HR before checking in."
					)
				}}
			</p>

			<input
				ref="codeInput"
				v-model="code"
				type="text"
				autocomplete="one-time-code"
				autocapitalize="characters"
				maxlength="8"
				data-testid="mob-device-code-input"
				:disabled="submitting || succeeded"
				:placeholder="__('Enter 8-character code')"
				class="w-full min-h-[44px] px-3 py-2.5 text-lg font-mono tracking-[0.25em] uppercase placeholder:normal-case placeholder:tracking-normal placeholder:font-sans placeholder:text-sm text-center border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-gray-900"
				@keyup.enter="submitCode"
			/>

			<p
				v-if="feedbackMessage"
				data-testid="mob-device-message"
				aria-live="polite"
				class="text-xs font-medium min-h-[18px]"
				:class="succeeded ? 'text-green-600' : 'text-red-600'"
			>
				{{ feedbackMessage }}
			</p>

			<div class="flex items-center justify-end gap-2 pt-1">
				<Button
					variant="outline"
					data-testid="mob-device-close-btn"
					class="min-h-[44px] px-4"
					@click="closeModal"
				>
					{{ __("Close") }}
				</Button>
				<Button
					variant="solid"
					data-testid="mob-device-submit-btn"
					class="min-h-[44px] px-4"
					:loading="submitting"
					:disabled="!canSubmit"
					@click="submitCode"
				>
					{{ __("Register") }}
				</Button>
			</div>
		</div>
	</div>
</template>

<script setup>
import { computed, inject, nextTick, onBeforeUnmount, ref, watch } from "vue"
import { FeatherIcon, frappeRequest, toast } from "frappe-ui"

const __ = inject("$translate")

const props = defineProps({
	modelValue: {
		type: Boolean,
		default: false,
	},
	registerMethod: {
		type: String,
		default: "",
	},
})

const emit = defineEmits(["update:modelValue", "registered"])

const codeInput = ref(null)
const code = ref("")
const submitting = ref(false)
const succeeded = ref(false)
const feedbackMessage = ref("")
const lastSubmittedCode = ref("")
let closeTimer = null
let submitSeq = 0
let isUnmounted = false

const normalizedCode = computed(() =>
	String(code.value || "")
		.toUpperCase()
		.replace(/[^A-Z0-9]/g, "")
		.slice(0, 8)
)

const canSubmit = computed(
	() => Boolean(props.registerMethod) && normalizedCode.value.length > 0 && !submitting.value && !succeeded.value
)

watch(
	() => props.modelValue,
	(isOpen) => {
		submitSeq += 1
		clearCloseTimer()
		if (isOpen) {
			code.value = ""
			feedbackMessage.value = ""
			succeeded.value = false
			submitting.value = false
			lastSubmittedCode.value = ""
			nextTick(() => codeInput.value?.focus())
		}
	}
)

watch(code, (raw) => {
	const clean = String(raw || "")
		.toUpperCase()
		.replace(/[^A-Z0-9]/g, "")
		.slice(0, 8)
	if (clean !== raw) {
		code.value = clean
		return
	}
	if (clean.length === 8 && !submitting.value && !succeeded.value && clean !== lastSubmittedCode.value) {
		submitCode()
	}
})

onBeforeUnmount(() => {
	isUnmounted = true
	submitSeq += 1
	clearCloseTimer()
})

function clearCloseTimer() {
	if (closeTimer) {
		clearTimeout(closeTimer)
		closeTimer = null
	}
}

function closeModal() {
	clearCloseTimer()
	emit("update:modelValue", false)
}

async function submitCode() {
	const otp = normalizedCode.value
	if (!otp || !props.registerMethod || submitting.value || succeeded.value) return

	const seq = ++submitSeq
	submitting.value = true
	lastSubmittedCode.value = otp
	feedbackMessage.value = ""

	try {
		const res = await frappeRequest({
			url: `/api/method/${props.registerMethod}`,
			method: "POST",
			params: { otp },
		})
		// frappeRequest already unwraps Frappe's top-level { message } envelope.
		const result = res && typeof res === "object" ? res : {}
		if (result.ok) {
			if (!isUnmounted) {
				emit("registered", result)
			}
			if (seq !== submitSeq || isUnmounted) return
			succeeded.value = true
			feedbackMessage.value =
				result.message || __("This device and browser are now registered.")
			toast({
				title: __("Success"),
				text: feedbackMessage.value,
				icon: "check-circle",
				position: "bottom-center",
				iconClasses: "text-green-500",
			})
			closeTimer = setTimeout(() => {
				closeModal()
			}, 600)
		} else {
			if (seq !== submitSeq || isUnmounted) return
			feedbackMessage.value =
				result.message || __("Could not register. Please try again.")
		}
	} catch (error) {
		if (seq !== submitSeq || isUnmounted) return
		feedbackMessage.value =
			error?.messages?.[0] || __("Could not connect to the server. Please try again.")
	} finally {
		if (seq === submitSeq && !isUnmounted) {
			submitting.value = false
		}
	}
}
</script>
