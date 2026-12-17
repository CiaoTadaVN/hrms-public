<template>
	<ion-page>
		<ion-header class="ion-no-border bg-white shadow-sm border-b">
			<div class="w-full sm:max-w-xl sm:mx-auto flex flex-row py-3 px-3 items-center gap-1">
				<button
					type="button"
					class="min-h-[44px] min-w-[44px] flex items-center justify-center rounded-lg text-gray-700 hover:bg-gray-100"
					:aria-label="__('Back')"
					data-testid="mob-request-detail-back-btn"
					@click="goBack"
				>
					<FeatherIcon name="chevron-left" class="h-5 w-5" />
				</button>
				<h2 class="text-lg font-semibold text-gray-900 truncate" data-testid="mob-request-detail-title">
					{{ __(effectiveDoctype || "Request Details") }}
				</h2>
			</div>
		</ion-header>

		<ion-content>
			<div class="flex flex-col gap-4 p-4 w-full sm:max-w-xl sm:mx-auto pb-12">
				<div v-if="loading && !doc" class="flex py-12 justify-center" data-testid="mob-request-detail-loading">
					<LoadingIndicator class="w-8 h-8 text-gray-800" />
				</div>

				<div v-else-if="errorMessage && !doc" class="bg-white rounded p-6 text-center flex flex-col items-center gap-3 border border-red-100" data-testid="mob-request-detail-error">
					<p class="text-sm text-red-600">{{ errorMessage }}</p>
					<a
						v-if="permissionDenied && deskUrl"
						:href="deskUrl"
						data-testid="mob-request-detail-open-desk-btn"
						class="inline-flex items-center justify-center rounded border border-gray-300 bg-white px-4 py-2 text-sm font-medium text-gray-800 hover:bg-gray-50 min-h-[44px]"
					>
						{{ __("Open in Desk") }}
					</a>
					<Button v-else variant="outline" class="min-h-[44px]" data-testid="mob-request-detail-retry-btn" @click="fetchDetail">
						{{ __("Retry") }}
					</Button>
				</div>

				<template v-else-if="doc">
					<div class="bg-white rounded-lg p-4 border border-gray-200 flex flex-col gap-3" data-testid="mob-request-detail-card">
						<div class="flex flex-row items-center justify-between gap-2 pb-2 border-b">
							<span class="text-sm font-semibold text-gray-900" data-testid="mob-request-detail-name">{{ doc.name }}</span>
							<Badge
								variant="outline"
								:theme="statusTheme(normalizedStatus)"
								:label="translateStatus(normalizedStatus)"
								:data-status="normalizedStatus"
								data-testid="mob-request-detail-status"
								size="md"
							/>
						</div>

						<div v-if="detailRows.length" class="flex flex-col gap-2.5">
							<div
								v-for="row in detailRows"
								:key="row.label"
								class="flex flex-row items-start justify-between gap-3 text-sm"
								:data-testid="row.testId"
							>
								<span class="text-gray-500 shrink-0">{{ __(row.label) }}</span>
								<span class="text-gray-900 font-medium text-right">
									{{ row.value }}
									<span v-if="row.badge" class="ml-1 inline-block text-xs px-1.5 py-0.5 rounded bg-amber-100 text-amber-800">
										{{ row.badge }}
									</span>
								</span>
							</div>
						</div>

						<div v-if="effectiveDoctype === 'Inno Attendance Correction' && normalizedStatus !== 'Cancelled' && (createdCheckins.length > 0 || normalizedStatus === 'Approved')" class="pt-2 border-t flex flex-col gap-2 text-sm" data-testid="mob-request-detail-created-checkins">
							<span class="text-xs font-semibold uppercase tracking-wide text-gray-500">{{ __("Recorded Check-ins") }}</span>
							<div v-if="createdCheckins.length > 0" class="flex flex-col gap-1.5">
								<div
									v-for="ci in createdCheckins"
									:key="ci.name"
									class="flex items-center justify-between gap-2 rounded-lg bg-green-50 border border-green-200 px-2.5 py-2 text-xs"
								>
									<div class="flex items-center gap-2 min-w-0">
										<Badge variant="subtle" :theme="ci.log_type === 'IN' ? 'green' : 'blue'" :label="ci.log_type === 'IN' ? __('In') : __('Out')" size="sm" />
										<span class="font-mono font-semibold text-gray-900">{{ formatDateTime(ci.time) }}</span>
									</div>
									<span class="font-mono text-[11px] text-gray-500 truncate">{{ ci.name }}</span>
								</div>
							</div>
							<p v-else class="text-xs text-gray-500">{{ __("No linked check-in records found.") }}</p>
						</div>

						<div class="pt-2 border-t flex flex-col gap-2 text-sm">
							<div class="flex flex-row items-start justify-between gap-3" data-testid="mob-request-detail-approver">
								<span class="text-gray-500 shrink-0">{{ __("Approver") }}</span>
								<span class="text-gray-900 font-medium text-right">{{ approverDisplay || "-" }}</span>
							</div>
							<div class="flex flex-col gap-1" data-testid="mob-request-detail-reason">
								<span class="text-gray-500">{{ __("Reason") }}</span>
								<p class="text-gray-900 bg-gray-50 rounded p-2.5 text-sm whitespace-pre-line">{{ reasonDisplay || "-" }}</p>
							</div>
						</div>
					</div>

					<div v-if="rejectionReason" class="bg-red-50 border border-red-200 rounded-lg p-3.5 flex flex-col gap-1" data-testid="mob-request-detail-rejection">
						<span class="text-xs font-semibold text-red-700">{{ __("Rejection Reason") }}</span>
						<p class="text-sm text-red-800 whitespace-pre-line">{{ decodeText(rejectionReason) }}</p>
					</div>

					<div v-if="normalizedStatus === 'Cancelled' && cancellationReason" class="bg-gray-100 border border-gray-300 rounded-lg p-3.5 flex flex-col gap-1" data-testid="mob-request-detail-cancellation">
						<span class="text-xs font-semibold text-gray-800">{{ __("Cancellation Reason") }}</span>
						<p class="text-sm text-gray-900 whitespace-pre-line">{{ decodeText(cancellationReason) }}</p>
						<span v-if="cancelledByDisplay" class="text-xs text-gray-500 mt-1">
							{{ __("Cancelled by {0}", [cancelledByDisplay]) }}
							<template v-if="doc.cancelled_at"> &middot; {{ formatDateTime(doc.cancelled_at) }}</template>
						</span>
					</div>

					<div v-if="canSubmitDraft" class="flex flex-col gap-2 pt-2">
						<ErrorMessage :message="submitDraftError" data-testid="mob-request-submit-draft-error" />
						<Button
							variant="solid"
							class="w-full py-5 min-h-[44px]"
							data-testid="mob-request-submit-draft-btn"
							:loading="submittingDraft"
							@click="submitDraft"
						>
							{{ __("Submit for Approval") }}
						</Button>
					</div>

					<div v-if="adjustmentNote" class="bg-amber-50 border border-amber-200 rounded-lg p-3.5 flex flex-col gap-1" data-testid="mob-request-detail-adjustment">
						<span class="text-xs font-semibold text-amber-800">{{ __("Adjustment Note") }}</span>
						<p class="text-sm text-amber-900 whitespace-pre-line">{{ adjustmentNote }}</p>
					</div>

					<div v-if="canCancel" class="flex flex-col gap-2 pt-2">
						<ErrorMessage :message="cancelError" data-testid="mob-request-cancel-error" />
						<Button
							variant="subtle"
							theme="red"
							class="w-full py-5 min-h-[44px]"
							data-testid="mob-request-cancel-btn"
							@click="showCancelDialog = true"
						>
							<template #prefix><FeatherIcon name="x" class="w-4 h-4" /></template>
							{{ __("Cancel Request") }}
						</Button>
					</div>
				</template>
			</div>
		</ion-content>

		<Dialog v-model="showCancelDialog">
			<template #body-title><h2 class="text-lg font-bold">{{ __("Confirm") }}</h2></template>
			<template #body-content>
				<p class="text-sm text-gray-700" data-testid="mob-request-cancel-dialog">
					{{ __("Permanently cancel {0}", [__(effectiveDoctype)]) }}
					<span class="font-bold">{{ doc?.name }}</span>?
				</p>
			</template>
			<template #actions>
				<div class="flex flex-row gap-3 w-full">
					<Button variant="outline" class="py-4 w-full min-h-[44px]" data-testid="mob-request-cancel-abort-btn" @click="showCancelDialog = false">
						{{ __("No") }}
					</Button>
					<Button variant="solid" theme="red" class="py-4 w-full min-h-[44px]" data-testid="mob-request-cancel-confirm-btn" :loading="cancelling" @click="confirmCancel">
						{{ __("Yes") }}
					</Button>
				</div>
			</template>
		</Dialog>
	</ion-page>
</template>

<script setup>
import { computed, inject, onMounted, ref, watch } from "vue"
import { useRoute, useRouter } from "vue-router"
import { IonPage, IonHeader, IonContent } from "@ionic/vue"
import { Badge, Dialog, ErrorMessage, FeatherIcon, LoadingIndicator, frappeRequest, toast } from "frappe-ui"
import { getExtensionMethod, loadExtensions } from "@/data/extensions"

const props = defineProps({
	doctype: { type: String, default: "" },
	name: { type: String, default: "" },
})

const __ = inject("$translate")
const dayjs = inject("$dayjs")
const route = useRoute()
const router = useRouter()

const doc = ref(null)
const loading = ref(false)
const errorMessage = ref("")
const permissionDenied = ref(false)
const showCancelDialog = ref(false)
const cancelling = ref(false)
const submittingDraft = ref(false)
const cancelError = ref("")
const submitDraftError = ref("")

const decodeText = (val) =>
	String(val || "")
		.replace(/&lt;/g, "<")
		.replace(/&gt;/g, ">")
		.replace(/&amp;/g, "&")

const translateStatus = (status) =>
	status === "Approved" ? __(status, null, "Leave Application") : __(status)

const effectiveDoctype = computed(() => props.doctype || route.params.doctype || "Inno Overtime Request")
const effectiveName = computed(() => props.name || route.params.name || route.params.id || "")
const deskUrl = computed(() =>
	effectiveDoctype.value && effectiveName.value
		? `/app/${effectiveDoctype.value.toLowerCase().replace(/\s+/g, "-")}/${encodeURIComponent(effectiveName.value)}`
		: ""
)

const normalizedStatus = computed(() => {
	const d = doc.value
	if (!d) return "Pending"
	const raw = d.normalized_status || d.approval_status || d.status || ""
	if (d.docstatus === 2 || raw === "Cancelled") return "Cancelled"
	if (raw === "Draft") return "Draft"
	if (raw === "Open" || (d.docstatus === 0 && !raw)) return "Pending"
	return raw || "Pending"
})

const canCancel = computed(() => {
	if (!doc.value) return false
	if (typeof doc.value.can_cancel === "boolean") return doc.value.can_cancel
	return normalizedStatus.value === "Pending"
})
const canSubmitDraft = computed(() => Boolean(doc.value?.can_submit_draft))
const cancellationReason = computed(() => doc.value?.cancellation_reason || "")
const cancelledByDisplay = computed(() => doc.value?.cancelled_by_name || doc.value?.cancelled_by || "")

const approverDisplay = computed(
	() => doc.value?.approver_name || doc.value?.approver || doc.value?.leave_approver_name || doc.value?.leave_approver || ""
)
const reasonDisplay = computed(() => doc.value?.reason || doc.value?.custom_reason || doc.value?.description || "")
const rejectionReason = computed(() => doc.value?.rejection_reason || doc.value?.custom_rejection_reason || "")

const adjustmentNote = computed(() => {
	const d = doc.value
	if (!d) return ""
	if (d.adjustment_note) return d.adjustment_note
	if (
		effectiveDoctype.value === "Inno Overtime Request" &&
		normalizedStatus.value === "Approved" &&
		d.requested_hours != null &&
		d.approved_hours != null &&
		Number(d.approved_hours) !== Number(d.requested_hours)
	) {
		return __("Approved hours adjusted from {0}h to {1}h.", [d.requested_hours, d.approved_hours])
	}
	return ""
})

const formatDate = (d) => (d ? dayjs(d).format("DD/MM/YYYY") : "-")
const formatDateTime = (dt) => (dt ? dayjs(dt).format("DD/MM/YYYY HH:mm") : "-")
const isOvernight = (dt, base) => Boolean(dt && base && dayjs(dt).format("YYYY-MM-DD") > String(base).slice(0, 10))
const extractError = (err, fallback) => err?.messages?.[0] || err?.message || fallback
const isPermissionError = (err) => err?.exc_type === "PermissionError" || err?.status === 403 || err?.httpStatus === 403
const goBack = () => (window.history.length > 1 ? router.back() : router.push({ name: "RequestsHubView" }))

function statusTheme(status) {
	if (status === "Approved") return "green"
	if (status === "Rejected") return "red"
	if (status === "Cancelled" || status === "Draft") return "gray"
	return "orange"
}

async function submitDraft() {
	if (submittingDraft.value) return
	if (!doc.value?.name) return
	await loadExtensions()
	const method = getExtensionMethod("mobile_requests", "submit_draft_leave_method")
	if (!method) {
		submitDraftError.value = __("Service is not configured.")
		return
	}
	submittingDraft.value = true
	submitDraftError.value = ""
	try {
		const res = await frappeRequest({
			url: `/api/method/${method}`,
			method: "POST",
			params: { name: doc.value.name },
		})
		const payload = res?.message ?? res ?? {}
		if (payload && payload.submitted === false) {
			toast({
				title: __("Saved as Draft"),
				text: __("Leave saved as Draft because your account lacks submission permission. Contact HR."),
				icon: "alert-circle",
				position: "bottom-center",
				iconClasses: "text-amber-500",
			})
		} else {
			toast({
				title: __("Success"),
				text: __("Request submitted."),
				icon: "check-circle",
				position: "bottom-center",
				iconClasses: "text-green-500",
			})
		}
		await fetchDetail()
	} catch (err) {
		submitDraftError.value = extractError(err, __("Request failed."))
	} finally {
		submittingDraft.value = false
	}
}

const createdCheckins = computed(() => {
	const list = doc.value?.created_checkins
	return Array.isArray(list) ? list : []
})

const detailRows = computed(() => {
	const d = doc.value
	if (!d) return []
	const dt = effectiveDoctype.value
	if (dt === "Shift Request") {
		const rows = [
			{ label: "Shift Type", value: d.shift_type || "-" },
			{ label: "From Date", value: formatDate(d.from_date) },
			{ label: "To Date", value: d.to_date ? formatDate(d.to_date) : "-" },
		]
		if (d.custom_source_branch) rows.push({ label: "Branch", value: d.custom_source_branch })
		if (d.custom_target_branch) rows.push({ label: "Target Branch", value: d.custom_target_branch })
		if (
			Number(d.total_branches) === 2 &&
			normalizedStatus.value !== "Rejected" &&
			normalizedStatus.value !== "Cancelled"
		) {
			rows.push({
				label: "Approval Progress",
				value: __("{0}/{1} branches approved", [Number(d.approved_branches || 0), 2]),
				testId: "mob-request-branch-progress",
			})
		}
		return rows
	}
	if (dt === "Leave Application") {
		const rows = [
			{ label: "Leave Type", value: d.leave_type ? __(d.leave_type, null, "Leave Type") : "-" },
			{ label: "From Date", value: formatDate(d.from_date) },
			{ label: "To Date", value: formatDate(d.to_date) },
			{ label: "Total Leave Days", value: d.total_leave_days ?? "-" },
		]
		if (d.half_day) {
			rows.push({ label: "Half Day", value: d.half_day_date ? formatDate(d.half_day_date) : __("Yes") })
		}
		return rows
	}
	if (dt === "Inno Attendance Correction") {
		const rows = [
			{ label: "Attendance Date", value: formatDate(d.attendance_date) },
			{ label: "Work Branch", value: d.work_branch || "-" },
			{ label: "Correction Type", value: d.correction_type ? __(d.correction_type) : "-" },
		]
		if (d.shift_type) rows.push({ label: "Shift Type", value: d.shift_type })
		rows.push({ label: "Existing In Time", value: formatDateTime(d.existing_in_time) })
		rows.push({ label: "Existing Out Time", value: formatDateTime(d.existing_out_time) })
		if (d.corrected_in_time) {
			rows.push({
				label: "Corrected In Time",
				value: formatDateTime(d.corrected_in_time),
				badge: isOvernight(d.corrected_in_time, d.attendance_date) ? __("(+1 day)") : "",
			})
		}
		if (d.corrected_out_time) {
			rows.push({
				label: "Corrected Out Time",
				value: formatDateTime(d.corrected_out_time),
				badge: isOvernight(d.corrected_out_time, d.attendance_date) ? __("(+1 day)") : "",
			})
		}
		return rows
	}
	const rows = [
		{ label: "Overtime Date", value: formatDate(d.overtime_date) },
		{ label: "Shift", value: d.shift || "-" },
		{ label: "Overtime Type", value: d.overtime_type ? __(d.overtime_type) : "-" },
	]
	if (d.requested_from_time || d.requested_to_time) {
		rows.push({
			label: "Requested Range",
			value: `${formatDateTime(d.requested_from_time)} - ${formatDateTime(d.requested_to_time)}`,
		})
	}
	rows.push({
		label: "Requested Hours",
		value: d.requested_hours != null ? `${d.requested_hours}h` : "-",
		testId: "mob-request-requested-hours",
	})
	if (d.approved_hours != null && normalizedStatus.value !== "Pending") {
		rows.push({ label: "Approved Hours", value: `${d.approved_hours}h`, testId: "mob-request-approved-hours" })
	}
	return rows
})

let detailReqId = 0

async function fetchDetail() {
	const targetDoctype = effectiveDoctype.value
	const targetName = effectiveName.value
	if (!targetDoctype || !targetName) {
		doc.value = null
		errorMessage.value = __("Request not found.")
		return
	}
	const reqId = ++detailReqId
	await loadExtensions()
	if (reqId !== detailReqId) return
	const method = getExtensionMethod("mobile_requests", "detail_method")
	if (!method) {
		doc.value = null
		errorMessage.value = __("This feature is not enabled on this server.")
		return
	}
	loading.value = true
	errorMessage.value = ""
	permissionDenied.value = false
	try {
		const res = await frappeRequest({
			url: `/api/method/${method}`,
			params: { doctype: targetDoctype, name: targetName },
		})
		if (reqId !== detailReqId) return
		const raw = res?.message || res || {}
		const base = raw.doc || raw.request || raw.data || raw
		doc.value = base && typeof base === "object" ? { ...(base.details || {}), ...base } : base
	} catch (err) {
		if (reqId !== detailReqId) return
		doc.value = null
		if (isPermissionError(err)) {
			permissionDenied.value = true
			errorMessage.value = __("This request belongs to another employee. Open it in Desk to review or approve.")
		} else {
			errorMessage.value = extractError(err, __("Could not load request details."))
		}
	} finally {
		if (reqId === detailReqId) {
			loading.value = false
		}
	}
}

async function confirmCancel() {
	await loadExtensions()
	const method = getExtensionMethod("mobile_requests", "cancel_method")
	if (!method) {
		cancelError.value = __("This feature is not enabled on this server.")
		showCancelDialog.value = false
		return
	}
	cancelling.value = true
	cancelError.value = ""
	try {
		await frappeRequest({
			url: `/api/method/${method}`,
			method: "POST",
			params: { doctype: effectiveDoctype.value, name: effectiveName.value },
		})
		showCancelDialog.value = false
		await fetchDetail()
	} catch (err) {
		showCancelDialog.value = false
		cancelError.value = extractError(err, __("Could not cancel this request."))
		await fetchDetail()
	} finally {
		cancelling.value = false
	}
}

watch([effectiveDoctype, effectiveName], ([nextDt, nextName], [prevDt, prevName]) => {
	if ((nextDt !== prevDt || nextName !== prevName) && nextDt && nextName) {
		doc.value = null
		cancelError.value = ""
		fetchDetail()
	}
})

onMounted(fetchDetail)
watch(() => [props.doctype, props.name, route.params.doctype, route.params.name], fetchDetail)
</script>
