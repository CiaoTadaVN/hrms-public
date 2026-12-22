<template>
	<ion-page>
		<ion-header class="ion-no-border bg-white border-b border-gray-200">
			<div class="w-full sm:max-w-xl sm:mx-auto px-3 py-2 flex items-center gap-1">
				<button
					type="button"
					data-testid="mob-correction-back-btn"
					class="min-h-[44px] min-w-[44px] flex items-center justify-center rounded-lg text-gray-700 hover:bg-gray-100"
					:aria-label="__('Back')"
					@click="goBack"
				>
					<FeatherIcon name="chevron-left" class="w-5 h-5" />
				</button>
				<h1 class="text-lg font-bold text-gray-900 truncate">{{ __("Attendance Correction") }}</h1>
			</div>
		</ion-header>

		<ion-content>
			<div class="w-full sm:max-w-xl sm:mx-auto min-h-full bg-gray-50 p-4 flex flex-col gap-4 pb-8">
				<div class="bg-white rounded-xl border border-gray-200 p-4 flex flex-col gap-3">
					<label class="flex flex-col gap-1">
						<span class="text-xs font-semibold text-gray-700">{{ __("Attendance Date") }} <span class="text-red-600">*</span></span>
						<input
							v-model="attendanceDate"
							type="date"
							data-testid="mob-correction-date"
							class="min-h-[44px] w-full rounded-lg border border-gray-300 px-3 text-sm text-gray-900 bg-white"
							@change="onDateChange"
						/>
					</label>

					<label v-if="availableShifts.length > 0" class="flex flex-col gap-1">
						<span class="text-xs font-semibold text-gray-700">{{ __("Shift Assignment") }}</span>
						<select
							v-model="selectedShiftAssignment"
							data-testid="mob-correction-shift"
							class="min-h-[44px] w-full rounded-lg border border-gray-300 pl-3 pr-8 text-sm text-gray-900 bg-white truncate"
							@change="loadContext"
						>
							<option v-if="availableShifts.length > 1" value="">{{ __("Select shift") }}</option>
							<option v-for="sa in availableShifts" :key="sa.name" :value="sa.name">
								{{ sa.start_time && sa.end_time ? `${sa.shift_type} (${sa.start_time} - ${sa.end_time})` : sa.shift_type }}
							</option>
						</select>
					</label>

					<label v-if="canSelectWorkBranch" class="flex flex-col gap-1 pt-1 border-t border-gray-100">
						<span class="text-xs font-semibold text-gray-700">{{ __("Work Branch") }} <span class="text-red-600">*</span></span>
						<select
							v-model="selectedWorkBranch"
							data-testid="mob-correction-work-branch"
							class="min-h-[44px] w-full rounded-lg border border-gray-300 pl-3 pr-8 text-sm text-gray-900 bg-white truncate"
							@change="loadContext"
						>
							<option v-for="branch in availableBranches" :key="branch" :value="branch">{{ branch }}</option>
						</select>
					</label>
					<div v-else class="flex items-center justify-between gap-3 pt-1 border-t border-gray-100">
						<span class="text-xs font-medium text-gray-500 whitespace-nowrap shrink-0">{{ __("Work Branch") }}</span>
						<span data-testid="mob-correction-work-branch" class="text-xs font-semibold text-gray-900 bg-gray-100 px-2.5 py-1 rounded-md truncate max-w-[60%]">
							{{ context?.work_branch || __("Unassigned") }}
						</span>
					</div>
				</div>

				<div v-if="loadingContext" class="bg-white rounded-xl border border-gray-200 p-6 flex items-center justify-center gap-2 text-gray-600">
					<LoadingIndicator class="w-5 h-5" />
					<span class="text-sm">{{ __("Loading shift details...") }}</span>
				</div>

				<div v-else-if="contextError" role="alert" data-testid="mob-correction-context-error" class="bg-red-50 rounded-xl border border-red-200 p-4 flex flex-col gap-2">
					<span class="text-xs font-medium text-red-800 whitespace-pre-line">{{ contextError }}</span>
					<Button variant="outline" class="min-h-[44px] self-start border-red-300 text-red-700" @click="loadContext">{{ __("Retry") }}</Button>
				</div>

				<template v-else-if="context">
					<div v-if="context.is_payroll_locked" role="alert" data-testid="mob-correction-payroll-locked" class="bg-red-50 rounded-xl border border-red-300 p-4 flex items-start gap-2.5">
						<FeatherIcon name="lock" class="w-5 h-5 text-red-600 shrink-0 mt-0.5" />
						<div class="text-xs text-red-800 leading-relaxed font-medium">{{ __("Payroll for this period is locked") }}</div>
					</div>

					<div class="bg-white rounded-xl border border-gray-200 p-4 flex flex-col gap-2.5">
						<div class="text-xs font-bold uppercase tracking-wide text-gray-500">{{ __("Existing check-ins") }}</div>
						<div class="grid grid-cols-2 gap-2">
							<div class="rounded-lg bg-gray-50 border border-gray-200 p-2.5">
								<div class="text-[11px] text-gray-500">{{ __("Existing In Time") }}</div>
								<div data-testid="mob-correction-existing-in" class="text-sm font-semibold text-gray-900 font-mono mt-0.5">
									{{ formatExisting(context.existing_in_time) }}
								</div>
							</div>
							<div class="rounded-lg bg-gray-50 border border-gray-200 p-2.5">
								<div class="text-[11px] text-gray-500">{{ __("Existing Out Time") }}</div>
								<div data-testid="mob-correction-existing-out" class="text-sm font-semibold text-gray-900 font-mono mt-0.5">
									{{ formatExisting(context.existing_out_time) }}
								</div>
							</div>
						</div>
					</div>

					<div class="bg-white rounded-xl border border-gray-200 p-4 flex flex-col gap-3.5">
						<div class="flex flex-col gap-1.5">
							<span class="text-xs font-semibold text-gray-700">{{ __("Correction Type") }} <span class="text-red-600">*</span></span>
							<div class="grid grid-cols-3 gap-1.5">
								<button
									v-for="opt in CORRECTION_TYPES"
									:key="opt"
									type="button"
									:data-testid="`mob-correction-type-${opt.toLowerCase().replace(/\s+/g, '-')}`"
									class="min-h-[44px] rounded-lg border px-2 text-xs font-semibold transition"
									:class="correctionType === opt ? 'bg-gray-900 text-white border-gray-900' : 'bg-white text-gray-700 border-gray-300'"
									@click="correctionType = opt"
								>
									{{ __(opt) }}
								</button>
							</div>
						</div>

						<label v-if="needsInTime" class="flex flex-col gap-1">
							<span class="text-xs font-semibold text-gray-700">{{ __("Corrected In Time") }} <span class="text-red-600">*</span></span>
							<input v-model="correctedInLocal" type="datetime-local" data-testid="mob-correction-in-input" class="min-h-[44px] w-full rounded-lg border border-gray-300 px-3 text-sm text-gray-900 bg-white" />
						</label>

						<div v-if="needsOutTime" class="flex flex-col gap-1.5">
							<div class="flex items-center justify-between gap-2">
								<span class="text-xs font-semibold text-gray-700">{{ __("Corrected Out Time") }} <span class="text-red-600">*</span></span>
								<Badge v-if="isOutOvernight" data-testid="mob-correction-overnight-badge" variant="subtle" theme="orange" :label="__('(+1 day)')" size="sm" />
							</div>
							<input v-model="correctedOutLocal" type="datetime-local" data-testid="mob-correction-out-input" class="min-h-[44px] w-full rounded-lg border border-gray-300 px-3 text-sm text-gray-900 bg-white" />
							<button type="button" data-testid="mob-correction-next-day-btn" class="min-h-[44px] self-start px-3 rounded-lg border border-gray-300 text-xs font-medium text-gray-700 hover:bg-gray-50" @click="toggleOutOvernight">
								{{ isOutOvernight ? __("Use same day") : __("Overnight (+1 day)") }}
							</button>
						</div>

						<div class="flex flex-col gap-1">
							<span class="text-xs font-semibold text-gray-700">{{ __("Approver") }} <span class="text-red-600">*</span></span>
							<SearchableNativeSelect
								v-model="approver"
								select-test-id="mob-correction-approver"
								search-test-id="mob-correction-approver-search"
								empty-test-id="mob-correction-approver-empty"
								:options="approverOptions"
								:placeholder-option="__('Select approver')"
								:search-placeholder="__('Search approver...')"
								:empty-message="__('No matching approver')"
								:reset-key="approverResetKey"
							/>
						</div>

						<label class="flex flex-col gap-1">
							<span class="text-xs font-semibold text-gray-700">{{ __("Reason") }} <span class="text-red-600">*</span></span>
							<textarea v-model="reason" rows="3" data-testid="mob-correction-reason" :placeholder="__('Enter reason for attendance correction')" class="w-full rounded-lg border border-gray-300 p-3 text-sm text-gray-900 bg-white"></textarea>
						</label>

						<p v-if="submitError" class="text-xs font-medium text-red-600 whitespace-pre-line">{{ submitError }}</p>

						<Button
							variant="solid"
							data-testid="mob-correction-submit-btn"
							class="min-h-[44px] w-full text-sm font-semibold"
							:loading="submitting"
							:disabled="submitting || context.is_payroll_locked"
							@click="submitCorrection"
						>
							{{ __("Submit Correction") }}
						</Button>
					</div>
				</template>
			</div>
		</ion-content>
	</ion-page>
</template>

<script setup>
import { computed, inject, onMounted, ref } from "vue"
import { useRoute, useRouter } from "vue-router"
import { IonContent, IonHeader, IonPage, onIonViewWillEnter } from "@ionic/vue"
import { Badge, FeatherIcon, frappeRequest, LoadingIndicator, toast } from "frappe-ui"
import { getExtensionMethod, loadExtensions } from "@/data/extensions"
import SearchableNativeSelect from "@/components/SearchableNativeSelect.vue"
import { isNetworkError } from "@/utils/formatters"

const CORRECTION_TYPES = ["Missing In", "Missing Out", "Missing Both"]
const __ = inject("$translate")
const dayjs = inject("$dayjs")
const route = useRoute()
const router = useRouter()

const attendanceDate = ref(typeof route.query.date === "string" && route.query.date ? route.query.date : dayjs().format("YYYY-MM-DD"))
const selectedShiftAssignment = ref(typeof route.query.shift_assignment === "string" ? route.query.shift_assignment : "")
const selectedWorkBranch = ref("")
const context = ref(null)
const loadingContext = ref(false)
const contextError = ref("")
const correctionType = ref("Missing Out")
const correctedInLocal = ref(`${attendanceDate.value}T08:00`)
const correctedOutLocal = ref(`${attendanceDate.value}T17:00`)
const approver = ref("")
const approverViewEpoch = ref(0)
const reason = ref("")
const submitting = ref(false)
const submitError = ref("")

const approverOptions = computed(() =>
	(context.value?.approvers || []).map((item) => ({
		value: item.name,
		label: item.full_name || item.name,
		searchText: `${item.full_name || ""} ${item.name || ""}`,
	}))
)
const approverResetKey = computed(
	() => `${approverViewEpoch.value}|${attendanceDate.value}|${selectedShiftAssignment.value}|${selectedWorkBranch.value}`
)

onIonViewWillEnter(() => {
	approverViewEpoch.value += 1
})

const contextMethod = computed(() => getExtensionMethod("mobile_attendance", "correction_context_method"))
const availableShifts = computed(() => context.value?.available_shifts || [])
const availableBranches = computed(() => context.value?.available_branches || [])
const canSelectWorkBranch = computed(
	() => availableBranches.value.length > 1 && !context.value?.branch_locked_by_shift
)
const needsInTime = computed(() => ["Missing In", "Missing Both"].includes(correctionType.value))
const needsOutTime = computed(() => ["Missing Out", "Missing Both"].includes(correctionType.value))
const isOutOvernight = computed(() =>
	Boolean(correctedOutLocal.value && attendanceDate.value && dayjs(correctedOutLocal.value).isAfter(dayjs(attendanceDate.value), "day"))
)

const formatExisting = (val) => (val ? dayjs(val).format("DD/MM HH:mm:ss") : __("None"))
const toFrappeDatetime = (localVal) => (localVal ? dayjs(localVal).format("YYYY-MM-DD HH:mm:ss") : null)
const formatErrorMessage = (err, fallback, { isSubmit = false } = {}) => {
	if (isNetworkError(err)) {
		return isSubmit
			? __("Network connection lost — check your connection and tap Submit again.")
			: __("Network connection lost — check your connection and try again.")
	}
	const raw =
		Array.isArray(err?.messages) && err.messages.length > 0
			? err.messages.filter(Boolean).join("\n")
			: err?.message || ""
	if (!raw) return fallback
	const text = String(raw)
	if (typeof DOMParser !== "undefined") {
		const parsed = new DOMParser().parseFromString(text, "text/html")
		parsed.querySelectorAll("script, style, iframe, object, embed").forEach((el) => el.remove())
		parsed.querySelectorAll("br").forEach((el) => el.replaceWith(parsed.createTextNode("\n")))
		const plain = (parsed.body?.textContent || "").trim()
		return plain || fallback
	}
	const plain = text
		.replace(/<br\s*\/?>/gi, "\n")
		.replace(/<[^>]+>/g, "")
		.trim()
	return plain || fallback
}
const goBack = () => (window.history.length > 1 ? router.back() : router.push({ name: "Home" }))

function onDateChange() {
	selectedShiftAssignment.value = ""
	selectedWorkBranch.value = ""
	correctedInLocal.value = `${attendanceDate.value}T08:00`
	correctedOutLocal.value = `${attendanceDate.value}T17:00`
	loadContext()
}

function toggleOutOvernight() {
	const timePart = correctedOutLocal.value?.split("T")[1] || "06:00"
	const nextDate = isOutOvernight.value ? attendanceDate.value : dayjs(attendanceDate.value).add(1, "day").format("YYYY-MM-DD")
	correctedOutLocal.value = `${nextDate}T${timePart}`
}

let contextReqId = 0

async function loadContext() {
	if (!contextMethod.value) return (contextError.value = __("Attendance correction service is not configured."))
	if (!attendanceDate.value) return
	const reqId = ++contextReqId
	const targetDate = attendanceDate.value
	loadingContext.value = true
	contextError.value = ""
	submitError.value = ""
	try {
		const res = await frappeRequest({
			url: `/api/method/${contextMethod.value}`,
			params: {
				attendance_date: targetDate,
				shift_assignment: selectedShiftAssignment.value || undefined,
				work_branch: selectedWorkBranch.value || undefined,
			},
		})
		if (reqId !== contextReqId) return
		const data = res?.message ?? res ?? null
		context.value = data
		if (data?.work_branch) selectedWorkBranch.value = data.work_branch
		if (data?.shift_assignment && !selectedShiftAssignment.value) selectedShiftAssignment.value = data.shift_assignment
		const activeShift =
			(data?.available_shifts || []).find((sa) => sa.name === (selectedShiftAssignment.value || data?.shift_assignment)) ||
			data?.available_shifts?.[0]
		if (activeShift?.start_time && !data?.existing_in_time) {
			correctedInLocal.value = `${targetDate}T${activeShift.start_time}`
		}
		if (activeShift?.end_time && !data?.existing_out_time) {
			const endDate =
				activeShift.start_time && activeShift.end_time < activeShift.start_time
					? dayjs(targetDate).add(1, "day").format("YYYY-MM-DD")
					: targetDate
			correctedOutLocal.value = `${endDate}T${activeShift.end_time}`
		}
		approver.value = data?.default_approver || data?.approvers?.[0]?.name || ""
		if (data?.existing_in_time && !data?.existing_out_time) correctionType.value = "Missing Out"
		else if (!data?.existing_in_time && data?.existing_out_time) correctionType.value = "Missing In"
		else if (!data?.existing_in_time && !data?.existing_out_time) correctionType.value = "Missing Both"
	} catch (err) {
		if (reqId !== contextReqId) return
		contextError.value = formatErrorMessage(err, __("Request failed."))
	} finally {
		if (reqId === contextReqId) {
			loadingContext.value = false
		}
	}
}

async function submitCorrection() {
	if (!context.value || context.value.is_payroll_locked) return
	submitError.value = ""
	if (!approver.value) return (submitError.value = __("Approver is required."))
	if (!reason.value.trim()) return (submitError.value = __("Reason is required."))
	if (needsInTime.value && !correctedInLocal.value) return (submitError.value = __("Corrected In Time is required."))
	if (needsOutTime.value && !correctedOutLocal.value) return (submitError.value = __("Corrected Out Time is required."))

	submitting.value = true
	try {
		const docPayload = {
			doctype: "Inno Attendance Correction",
			employee: context.value.employee,
			attendance_date: attendanceDate.value,
			shift_assignment: selectedShiftAssignment.value || context.value.shift_assignment || undefined,
			work_branch: selectedWorkBranch.value || context.value.work_branch || undefined,
			approver: approver.value,
			correction_type: correctionType.value,
			corrected_in_time: needsInTime.value ? toFrappeDatetime(correctedInLocal.value) : null,
			corrected_out_time: needsOutTime.value ? toFrappeDatetime(correctedOutLocal.value) : null,
			reason: reason.value.trim(),
		}
		const res = await frappeRequest({ url: "/api/method/frappe.client.insert", method: "POST", params: { doc: JSON.stringify(docPayload) } })
		const created = res?.message ?? res
		toast({ title: __("Success"), text: __("Attendance correction submitted."), icon: "check-circle", position: "bottom-center", iconClasses: "text-green-500" })
		router.replace({ name: "InnoAttendanceCorrectionDetailView", params: { name: created.name } })
	} catch (err) {
		submitError.value = formatErrorMessage(err, __("Request failed."), { isSubmit: true })
	} finally {
		submitting.value = false
	}
}

onMounted(async () => {
	await loadExtensions()
	await loadContext()
})
</script>
