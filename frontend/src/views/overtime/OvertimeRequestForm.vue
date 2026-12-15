<template>
	<ion-page>
		<ion-header class="ion-no-border bg-white shadow-sm border-b">
			<div class="w-full sm:max-w-xl sm:mx-auto flex flex-row py-3 px-3 items-center gap-1">
				<button
					type="button"
					class="min-h-[44px] min-w-[44px] flex items-center justify-center rounded-lg text-gray-700 hover:bg-gray-100"
					:aria-label="__('Back')"
					data-testid="mob-ot-back-btn"
					@click="goBack"
				>
					<FeatherIcon name="chevron-left" class="h-5 w-5" />
				</button>
				<h2 class="text-lg font-semibold text-gray-900" data-testid="mob-ot-title">{{ __("Request Overtime") }}</h2>
			</div>
		</ion-header>

		<ion-content>
			<div class="flex flex-col gap-4 p-4 w-full sm:max-w-xl sm:mx-auto pb-12">
				<div class="flex flex-col gap-1.5">
					<label class="text-sm font-medium text-gray-700">{{ __("Overtime Date") }} *</label>
					<input type="date" v-model="form.overtime_date" data-testid="mob-ot-date" class="w-full rounded border border-gray-300 bg-white px-3 py-2.5 text-sm min-h-[44px]" />
				</div>

				<div class="flex flex-col gap-1.5">
					<label class="text-sm font-medium text-gray-700">{{ __("Shift") }} *</label>
					<Link doctype="Shift Type" v-model="form.shift" data-testid="mob-ot-shift" />
				</div>

				<div class="flex flex-col gap-1.5">
					<label class="text-sm font-medium text-gray-700">{{ __("Overtime Type") }} *</label>
					<select
						v-if="canAssignOvertime"
						v-model="form.overtime_type"
						data-testid="mob-ot-type"
						class="w-full rounded border border-gray-300 bg-white px-3 py-2.5 text-sm min-h-[44px]"
					>
						<option value="Ad hoc">{{ __("Ad hoc") }}</option>
						<option value="Assigned Overtime">{{ __("Assigned Overtime") }}</option>
					</select>
					<div
						v-else
						data-testid="mob-ot-type"
						class="w-full rounded border border-gray-200 bg-gray-50 px-3 py-2.5 text-sm text-gray-800 min-h-[44px] flex items-center"
					>
						{{ __("Ad hoc") }}
					</div>
				</div>

				<div v-if="suggestionLoading" class="flex py-6 justify-center" data-testid="mob-ot-suggestion-loading">
					<LoadingIndicator class="w-6 h-6 text-gray-800" />
				</div>

				<div v-else-if="suggestionError" class="bg-red-50 border border-red-200 rounded-lg p-3.5 flex flex-col gap-2" data-testid="mob-ot-suggestion-error">
					<p class="text-sm text-red-700">{{ suggestionError }}</p>
					<Button variant="outline" class="self-start min-h-[44px]" data-testid="mob-ot-suggestion-retry-btn" @click="fetchSuggestion">
						{{ __("Retry") }}
					</Button>
				</div>

				<div v-else-if="suggestion?.missing_checkin" class="bg-amber-50 border border-amber-200 rounded-lg p-4 flex flex-col gap-3" data-testid="mob-ot-missing-checkin-banner">
					<p class="text-sm text-amber-900">
						{{ suggestion.message || __("Missing check-in or check-out punch for this date. Submit an attendance correction first.") }}
					</p>
					<Button variant="solid" class="w-full py-4 min-h-[44px]" data-testid="mob-ot-correction-cta" @click="goToCorrection">
						{{ __("Submit Attendance Correction") }}
					</Button>
				</div>

				<div v-else-if="suggestion && suggestion.can_submit === false" class="bg-red-50 border border-red-200 rounded-lg p-4" data-testid="mob-ot-locked-banner">
					<p class="text-sm text-red-800">
						{{ suggestion.reason || suggestion.message || __("Overtime cannot be submitted for this date and shift.") }}
					</p>
				</div>

				<div v-else-if="suggestion" class="bg-white border border-gray-200 rounded-lg p-3.5 flex flex-col gap-3" data-testid="mob-ot-suggestion-card">
					<div class="flex flex-col gap-1 text-xs text-gray-600 bg-gray-50 rounded p-2.5">
						<div v-if="suggestion.shift_start || suggestion.shift_end" class="flex justify-between">
							<span>{{ __("Shift") }}</span>
							<span class="font-medium text-gray-900">{{ formatTimeRange(suggestion.shift_start, suggestion.shift_end) }}</span>
						</div>
						<div v-if="punchBounds.start || punchBounds.end" class="flex justify-between">
							<span>{{ __("Actual Check-ins") }}</span>
							<span class="font-medium text-gray-900">{{ formatTimeRange(punchBounds.start, punchBounds.end) }}</span>
						</div>
						<div v-if="maxHours > 0" class="flex justify-between">
							<span>{{ __("Max Overtime Hours") }}</span>
							<span class="font-medium text-gray-900">{{ maxHours }}h</span>
						</div>
					</div>

					<div class="flex flex-col gap-1.5">
						<div class="flex flex-row items-center justify-between">
							<label class="text-sm font-medium text-gray-700">{{ __("From Time") }} *</label>
							<button v-if="hasSuggestedRange" type="button" class="text-xs text-blue-600 font-medium min-h-[44px] px-2" data-testid="mob-ot-reset-range-btn" @click="resetSuggestedRange">
								{{ __("Reset") }}
							</button>
						</div>
						<input type="datetime-local" v-model="fromLocal" :min="minLocal" :max="maxLocal" data-testid="mob-ot-from-time" class="w-full rounded border border-gray-300 bg-white px-3 py-2.5 text-sm min-h-[44px]" />
					</div>

					<div class="flex flex-col gap-1.5">
						<label class="text-sm font-medium text-gray-700">{{ __("To Time") }} *</label>
						<input type="datetime-local" v-model="toLocal" :min="minLocal" :max="maxLocal" data-testid="mob-ot-to-time" class="w-full rounded border border-gray-300 bg-white px-3 py-2.5 text-sm min-h-[44px]" />
					</div>

					<div class="flex flex-row items-center justify-between text-sm pt-1 border-t">
						<span class="text-gray-600">{{ __("Requested Hours") }}</span>
						<span class="font-semibold text-gray-900" data-testid="mob-ot-requested-hours">{{ computedHours }}h</span>
					</div>
					<p v-if="rangeError" class="text-xs text-red-600" data-testid="mob-ot-range-error">{{ rangeError }}</p>
				</div>

				<div class="flex flex-col gap-1.5">
					<label class="text-sm font-medium text-gray-700">{{ __("Reason") }} *</label>
					<textarea v-model="form.reason" rows="3" data-testid="mob-ot-reason" class="w-full rounded border border-gray-300 bg-white px-3 py-2.5 text-sm" />
				</div>

				<ErrorMessage :message="submitError" data-testid="mob-ot-submit-error" />

				<Button variant="solid" class="w-full py-5 min-h-[44px]" data-testid="mob-ot-submit-btn" :disabled="!canSubmit || submitting" :loading="submitting" @click="submitForm">
					{{ __("Submit") }}
				</Button>
			</div>
		</ion-content>
	</ion-page>
</template>

<script setup>
import { computed, inject, onMounted, reactive, ref, watch } from "vue"
import { useRoute, useRouter } from "vue-router"
import { IonPage, IonHeader, IonContent } from "@ionic/vue"
import { ErrorMessage, FeatherIcon, LoadingIndicator, createListResource, frappeRequest } from "frappe-ui"
import Link from "@/components/Link.vue"
import { getExtensionMethod, getExtensions, loadExtensions } from "@/data/extensions"

const __ = inject("$translate")
const dayjs = inject("$dayjs")
const employee = inject("$employee")
const route = useRoute()
const router = useRouter()

const form = reactive({
	overtime_date: String(route.query.date || dayjs().format("YYYY-MM-DD")),
	shift: String(route.query.shift || ""),
	overtime_type: "Ad hoc",
	reason: "",
})

const suggestion = ref(null)
const canAssignOvertime = computed(() => {
	if (suggestion.value && typeof suggestion.value.can_assign_overtime === "boolean") {
		return suggestion.value.can_assign_overtime
	}
	return Boolean(getExtensions()?.can_assign_overtime)
})

watch(
	canAssignOvertime,
	(allowed) => {
		if (!allowed) form.overtime_type = "Ad hoc"
	},
	{ immediate: true }
)
const suggestionLoading = ref(false)
const suggestionError = ref("")
const lastFetchKey = ref("")
const fromLocal = ref("")
const toLocal = ref("")
const submitError = ref("")
const submitting = ref(false)

const otListResource = createListResource({ doctype: "Inno Overtime Request", auto: false })

const toLocalInput = (val) => (val ? String(val).trim().replace(" ", "T").slice(0, 16) : "")
const toFrappeDatetime = (localVal) => {
	if (!localVal) return ""
	const normalized = localVal.replace("T", " ")
	return normalized.length === 16 ? `${normalized}:00` : normalized
}
const normalizeFrappeDatetime = (val) => {
	if (!val) return ""
	const normalized = String(val).trim().replace("T", " ").slice(0, 19)
	return normalized.length === 16 ? `${normalized}:00` : normalized
}
const extractError = (err, fallback) => err?.messages?.[0] || err?.message || fallback
const goBack = () => (window.history.length > 1 ? router.back() : router.push({ name: "RequestsHubView" }))
const goToCorrection = () => router.push({ name: "AttendanceCorrectionFormView", query: { date: form.overtime_date } })

const punchBounds = computed(() => {
	const s = suggestion.value || {}
	return {
		start: s.actual_in || s.min_from_time || s.actual_in_time || s.checkin_in || s.in_time || s.suggested_from_time || s.from_time || "",
		end: s.actual_out || s.max_to_time || s.actual_out_time || s.checkin_out || s.out_time || s.suggested_to_time || s.to_time || "",
	}
})
const minLocal = computed(() => toLocalInput(punchBounds.value.start))
const maxLocal = computed(() => toLocalInput(punchBounds.value.end))
const maxHours = computed(() => Number(suggestion.value?.max_overtime_hours || 0))
const hasSuggestedRange = computed(() => Boolean(suggestion.value?.suggested_from_time || suggestion.value?.from_time))

const computedHours = computed(() => {
	if (!fromLocal.value || !toLocal.value) return 0
	const diff = dayjs(toFrappeDatetime(toLocal.value)).diff(dayjs(toFrappeDatetime(fromLocal.value)), "minute")
	return Number.isFinite(diff) && diff > 0 ? Math.round((diff / 60) * 100) / 100 : 0
})

const rangeError = computed(() => {
	if (!suggestion.value || suggestion.value.missing_checkin) return ""
	if (!fromLocal.value || !toLocal.value) return __("Select overtime start and end time.")
	if (computedHours.value <= 0) return __("To Time must be after From Time.")
	const fromMs = dayjs(toFrappeDatetime(fromLocal.value)).valueOf()
	const toMs = dayjs(toFrappeDatetime(toLocal.value)).valueOf()
	const boundStartMs = punchBounds.value.start ? dayjs(punchBounds.value.start).startOf("minute").valueOf() : null
	const boundEndMs = punchBounds.value.end ? dayjs(punchBounds.value.end).endOf("minute").valueOf() : null
	if (
		(boundStartMs !== null && fromMs < boundStartMs) ||
		(boundEndMs !== null && toMs > boundEndMs)
	) {
		return __("Overtime range must stay within actual check-in and check-out times.")
	}
	if (maxHours.value > 0 && computedHours.value > maxHours.value) {
		return __("Requested hours exceed the shift overtime limit ({0}h).", [maxHours.value])
	}
	return ""
})

const canSubmit = computed(() =>
	Boolean(
		employee.data?.name &&
			form.overtime_date &&
			form.shift &&
			suggestion.value &&
			!suggestion.value.missing_checkin &&
			suggestion.value.can_submit !== false &&
			!suggestionLoading.value &&
			!suggestionError.value &&
			!rangeError.value &&
			computedHours.value > 0 &&
			form.reason.trim()
	)
)

const formatTimeRange = (start, end) => `${start ? dayjs(start).format("HH:mm") : "-"} - ${end ? dayjs(end).format("HH:mm") : "-"}`

function resetSuggestedRange() {
	const s = suggestion.value || {}
	fromLocal.value = toLocalInput(s.suggested_from_time || s.from_time)
	toLocal.value = toLocalInput(s.suggested_to_time || s.to_time)
}

let suggestionReqId = 0

async function fetchSuggestion() {
	const empName = employee.data?.name
	const targetDate = form.overtime_date
	const targetShift = form.shift || ""
	if (!empName || !targetDate) {
		suggestionReqId += 1
		suggestion.value = null
		return
	}
	const key = `${empName}|${targetDate}|${targetShift}`
	if (key === lastFetchKey.value && suggestion.value) {
		return
	}
	const reqId = ++suggestionReqId
	await loadExtensions()
	if (reqId !== suggestionReqId) return
	const method = getExtensionMethod("overtime", "suggestion_method")
	if (!method) {
		suggestionError.value = __("This feature is not enabled on this server.")
		return
	}
	suggestionLoading.value = true
	suggestionError.value = ""
	try {
		const params = { employee: empName, overtime_date: targetDate }
		if (targetShift) params.shift = targetShift
		const res = await frappeRequest({
			url: `/api/method/${method}`,
			params,
		})
		if (reqId !== suggestionReqId) return
		const next = res?.message || res || {}
		suggestion.value = next
		if (!targetShift && next.shift) {
			lastFetchKey.value = `${empName}|${targetDate}|${next.shift}`
			form.shift = next.shift
		} else {
			lastFetchKey.value = key
		}
		resetSuggestedRange()
	} catch (err) {
		if (reqId !== suggestionReqId) return
		lastFetchKey.value = ""
		suggestion.value = null
		suggestionError.value = extractError(err, __("Could not load overtime suggestion."))
	} finally {
		if (reqId === suggestionReqId) {
			suggestionLoading.value = false
		}
	}
}

async function submitForm() {
	if (!canSubmit.value || submitting.value) return
	submitting.value = true
	submitError.value = ""
	try {
		const s = suggestion.value || {}
		const suggestedFrom = s.suggested_from_time || s.from_time || ""
		const suggestedTo = s.suggested_to_time || s.to_time || ""
		const requestedFromTime =
			suggestedFrom && fromLocal.value === toLocalInput(suggestedFrom)
				? normalizeFrappeDatetime(suggestedFrom)
				: punchBounds.value.start && fromLocal.value === toLocalInput(punchBounds.value.start)
					? normalizeFrappeDatetime(punchBounds.value.start)
					: toFrappeDatetime(fromLocal.value)
		const requestedToTime =
			suggestedTo && toLocal.value === toLocalInput(suggestedTo)
				? normalizeFrappeDatetime(suggestedTo)
				: punchBounds.value.end && toLocal.value === toLocalInput(punchBounds.value.end)
					? normalizeFrappeDatetime(punchBounds.value.end)
					: toFrappeDatetime(toLocal.value)
		const exactHours = dayjs(requestedToTime).diff(dayjs(requestedFromTime), "second") / 3600
		const requestedHours =
			Number.isFinite(exactHours) && exactHours > 0 ? Math.round(exactHours * 100) / 100 : computedHours.value
		const created = await otListResource.insert.submit({
			employee: employee.data.name,
			overtime_date: form.overtime_date,
			shift: form.shift,
			overtime_type: form.overtime_type,
			requested_from_time: requestedFromTime,
			requested_to_time: requestedToTime,
			requested_hours: requestedHours,
			reason: form.reason.trim(),
		})
		const docName = created?.name || created?.message?.name
		if (docName) {
			router.replace({ name: "RequestDetailView", params: { doctype: "Inno Overtime Request", name: docName } })
		} else {
			router.replace({ name: "RequestsHubView" })
		}
	} catch (err) {
		submitError.value = extractError(err, __("Could not submit overtime request."))
	} finally {
		submitting.value = false
	}
}

watch(() => [form.overtime_date, form.shift, employee.data?.name], fetchSuggestion)
onMounted(() => {
	if (form.overtime_date && employee.data?.name) fetchSuggestion()
})
</script>
