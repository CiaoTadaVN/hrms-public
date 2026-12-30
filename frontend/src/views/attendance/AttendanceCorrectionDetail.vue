<template>
	<ion-page>
		<ion-header class="ion-no-border bg-white border-b border-gray-200">
			<div class="w-full sm:max-w-xl sm:mx-auto px-3 py-2 flex items-center justify-between gap-2">
				<div class="flex items-center gap-1 min-w-0">
					<button
						type="button"
						data-testid="mob-correction-detail-back-btn"
						class="min-h-[44px] min-w-[44px] flex items-center justify-center rounded-lg text-gray-700 hover:bg-gray-100"
						:aria-label="__('Back')"
						@click="goBack"
					>
						<FeatherIcon name="chevron-left" class="w-5 h-5" />
					</button>
					<h1 class="text-base font-bold text-gray-900 truncate">{{ doc?.name || __("Attendance Correction") }}</h1>
				</div>
				<Badge
					v-if="doc?.approval_status"
					data-testid="mob-correction-detail-status"
					variant="subtle"
					:theme="statusTheme"
					:label="__(doc.approval_status, null, 'Inno Attendance Correction')"
					size="md"
				/>
			</div>
		</ion-header>

		<ion-content>
			<div class="w-full sm:max-w-xl sm:mx-auto min-h-full bg-gray-50 p-4 flex flex-col gap-4 pb-8">
				<div v-if="loading" class="bg-white rounded-xl border border-gray-200 p-8 flex items-center justify-center gap-2 text-gray-600">
					<LoadingIndicator class="w-5 h-5" />
					<span class="text-sm">{{ __("Loading...") }}</span>
				</div>

				<div v-else-if="loadError" role="alert" data-testid="mob-correction-detail-error" class="bg-red-50 rounded-xl border border-red-200 p-4 flex flex-col gap-3 items-center text-center">
					<span class="text-xs text-red-800 font-medium">{{ loadError }}</span>
					<Button variant="outline" class="min-h-[44px] border-red-300 text-red-700" @click="loadDoc">{{ __("Retry") }}</Button>
				</div>

				<template v-else-if="doc">
					<div class="bg-white rounded-xl border border-gray-200 p-4 flex flex-col gap-2.5 text-sm">
						<div v-for="row in metaRows" :key="row.label" class="flex justify-between gap-2">
							<span class="text-gray-500">{{ row.label }}</span>
							<span :data-testid="row.testId" class="font-semibold text-gray-900 text-right">{{ row.value }}</span>
						</div>
					</div>

					<div class="bg-white rounded-xl border border-gray-200 p-4 flex flex-col gap-3">
						<div class="text-xs font-bold uppercase tracking-wide text-gray-500">{{ __("Check-in Comparison") }}</div>
						<div class="grid grid-cols-2 gap-2.5 text-xs">
							<div class="rounded-lg bg-gray-50 border border-gray-200 p-2.5">
								<div class="text-gray-500">{{ __("Existing In Time") }}</div>
								<div class="font-mono font-semibold text-gray-900 mt-1">{{ formatDateTime(doc.existing_in_time) }}</div>
							</div>
							<div class="rounded-lg bg-blue-50 border border-blue-200 p-2.5">
								<div class="text-blue-700">{{ __("Corrected In Time") }}</div>
								<div class="font-mono font-semibold text-blue-950 mt-1">{{ formatDateTime(doc.corrected_in_time) }}</div>
							</div>
							<div class="rounded-lg bg-gray-50 border border-gray-200 p-2.5">
								<div class="text-gray-500">{{ __("Existing Out Time") }}</div>
								<div class="font-mono font-semibold text-gray-900 mt-1">{{ formatDateTime(doc.existing_out_time) }}</div>
							</div>
							<div class="rounded-lg bg-blue-50 border border-blue-200 p-2.5">
								<div class="flex items-center justify-between gap-1 text-blue-700">
									<span>{{ __("Corrected Out Time") }}</span>
									<Badge v-if="isCorrectedOutOvernight" data-testid="mob-correction-detail-overnight" variant="subtle" theme="orange" :label="__('(+1 day)')" size="sm" />
								</div>
								<div class="font-mono font-semibold text-blue-950 mt-1">{{ formatDateTime(doc.corrected_out_time) }}</div>
							</div>
						</div>
					</div>

					<div v-if="doc.approval_status !== 'Cancelled' && (createdCheckinRows.length > 0 || doc.approval_status === 'Approved')" class="bg-white rounded-xl border border-gray-200 p-4 flex flex-col gap-2.5" data-testid="mob-correction-created-checkins">
						<div class="text-xs font-bold uppercase tracking-wide text-gray-500">{{ __("Recorded Check-ins") }}</div>
						<div v-if="createdCheckinRows.length > 0" class="flex flex-col gap-1.5">
							<div
								v-for="ci in createdCheckinRows"
								:key="ci.name"
								class="flex items-center justify-between gap-2 rounded-lg bg-green-50 border border-green-200 px-2.5 py-2 text-xs"
							>
								<div class="flex items-center gap-2 min-w-0">
									<Badge v-if="ci.log_type" variant="subtle" :theme="ci.log_type === 'IN' ? 'green' : 'blue'" :label="ci.log_type === 'IN' ? __('In') : __('Out')" size="sm" />
									<span v-if="ci.time" class="font-mono font-semibold text-gray-900">{{ formatDateTime(ci.time) }}</span>
								</div>
								<span class="font-mono text-[11px] text-gray-500 truncate">{{ ci.name }}</span>
							</div>
						</div>
						<p v-else class="text-xs text-gray-500">{{ __("No linked check-in records found.") }}</p>
					</div>

					<div class="bg-white rounded-xl border border-gray-200 p-4 flex flex-col gap-3">
						<div>
							<div class="text-xs font-semibold text-gray-500">{{ __("Reason") }}</div>
							<p class="text-sm text-gray-900 mt-1 whitespace-pre-line">{{ doc.reason }}</p>
						</div>
						<div v-if="doc.rejection_reason" data-testid="mob-correction-rejection-reason" class="rounded-lg bg-red-50 border border-red-200 p-3">
							<div class="text-xs font-semibold text-red-800">{{ __("Rejection Reason") }}</div>
							<p class="text-sm text-red-900 mt-1 whitespace-pre-line">{{ decodeText(doc.rejection_reason) }}</p>
						</div>
						<div v-if="doc.approval_status === 'Cancelled' && doc.cancellation_reason" data-testid="mob-correction-cancellation-reason" class="rounded-lg bg-gray-100 border border-gray-300 p-3">
							<div class="text-xs font-semibold text-gray-800">{{ __("Cancellation Reason") }}</div>
							<p class="text-sm text-gray-900 mt-1 whitespace-pre-line">{{ decodeText(doc.cancellation_reason) }}</p>
							<div v-if="doc.cancelled_by" class="text-xs text-gray-500 mt-1.5">
								{{ __("Cancelled by {0}", [doc.cancelled_by]) }}
								<span v-if="doc.cancelled_at"> &middot; {{ formatDateTime(doc.cancelled_at) }}</span>
							</div>
						</div>
						<div v-if="doc.approved_by" class="text-xs text-gray-500 pt-2 border-t border-gray-100">
							{{ __("Decided by {0}", [doc.approved_by]) }}
							<span v-if="doc.approved_at"> &middot; {{ formatDateTime(doc.approved_at) }}</span>
						</div>
					</div>

					<div v-if="isPending" class="flex flex-col gap-2.5">
						<div v-if="canApprove" class="grid grid-cols-2 gap-2.5">
							<Button variant="outline" theme="red" data-testid="mob-correction-reject-btn" class="min-h-[44px] w-full" :disabled="acting" @click="showRejectDialog = true">
								{{ __("Reject") }}
							</Button>
							<Button variant="solid" theme="green" data-testid="mob-correction-approve-btn" class="min-h-[44px] w-full" :loading="acting" :disabled="acting" @click="handleApprove">
								{{ __("Approve") }}
							</Button>
						</div>
						<Button v-if="canCancel" variant="outline" data-testid="mob-correction-cancel-btn" class="min-h-[44px] w-full" :loading="acting" :disabled="acting" @click="showCancelDialog = true">
							{{ __("Cancel Request") }}
						</Button>
					</div>

					<div v-else-if="canCancelApproved" class="flex flex-col gap-2.5">
						<Button
							variant="outline"
							theme="red"
							data-testid="mob-correction-cancel-approved-btn"
							class="min-h-[44px] w-full"
							:loading="acting"
							:disabled="acting"
							@click="openApprovedCancelDialog"
						>
							{{ __("Cancel Approved Correction") }}
						</Button>
					</div>
				</template>
			</div>

			<Dialog v-model="showRejectDialog">
				<template #body-title><h3 class="text-lg font-bold">{{ __("Reject Attendance Correction") }}</h3></template>
				<template #body-content>
					<div class="flex flex-col gap-2">
						<label class="text-xs font-semibold text-gray-700">{{ __("Rejection Reason") }} <span class="text-red-600">*</span></label>
						<textarea v-model="rejectReason" rows="3" data-testid="mob-correction-reject-reason" :placeholder="__('Enter rejection reason...')" class="w-full rounded-lg border border-gray-300 p-2.5 text-sm text-gray-900"></textarea>
						<p v-if="dialogError" class="text-xs text-red-600">{{ dialogError }}</p>
					</div>
				</template>
				<template #actions>
					<div class="flex gap-2 w-full">
						<Button variant="outline" class="min-h-[44px] flex-1" @click="showRejectDialog = false">{{ __("Close") }}</Button>
						<Button variant="solid" theme="red" data-testid="mob-correction-confirm-reject-btn" class="min-h-[44px] flex-1" :loading="acting" @click="handleReject">{{ __("Confirm Reject") }}</Button>
					</div>
				</template>
			</Dialog>

			<Dialog v-model="showCancelDialog">
				<template #body-title><h3 class="text-lg font-bold">{{ __("Cancel Request") }}</h3></template>
				<template #body-content><p class="text-sm text-gray-700">{{ __("Are you sure you want to cancel this attendance correction?") }}</p></template>
				<template #actions>
					<div class="flex gap-2 w-full">
						<Button variant="outline" class="min-h-[44px] flex-1" @click="showCancelDialog = false">{{ __("No") }}</Button>
						<Button variant="solid" theme="red" data-testid="mob-correction-confirm-cancel-btn" class="min-h-[44px] flex-1" :loading="acting" @click="handleCancel">{{ __("Yes") }}</Button>
					</div>
				</template>
			</Dialog>

			<Dialog v-model="showApprovedCancelDialog">
				<template #body-title><h3 class="text-lg font-bold">{{ __("Cancel Approved Correction") }}</h3></template>
				<template #body-content>
					<div class="flex flex-col gap-2">
						<label class="text-xs font-semibold text-gray-700">{{ __("Cancellation Reason") }} <span class="text-red-600">*</span></label>
						<textarea v-model="approvedCancelReason" rows="3" data-testid="mob-correction-cancel-approved-reason" :placeholder="__('Enter cancellation reason...')" class="w-full rounded-lg border border-gray-300 p-2.5 text-sm text-gray-900"></textarea>
						<p v-if="dialogError" class="text-xs text-red-600">{{ dialogError }}</p>
					</div>
				</template>
				<template #actions>
					<div class="flex gap-2 w-full">
						<Button variant="outline" class="min-h-[44px] flex-1" @click="showApprovedCancelDialog = false">{{ __("Close") }}</Button>
						<Button variant="solid" theme="red" data-testid="mob-correction-confirm-cancel-approved-btn" class="min-h-[44px] flex-1" :loading="acting" @click="handleCancelApproved(0)">{{ __("Cancel Correction") }}</Button>
					</div>
				</template>
			</Dialog>

			<Dialog v-model="showOtConfirmDialog">
				<template #body-title><h3 class="text-lg font-bold">{{ __("Confirm Cancellation") }}</h3></template>
				<template #body-content>
					<div class="flex flex-col gap-2 text-sm text-gray-700">
						<p>{{ __("Approved overtime request(s) exist for this shift:") }}</p>
						<ul class="list-disc pl-5 text-xs font-mono text-gray-900">
							<li v-for="ot in pendingOtRequests" :key="ot">{{ ot }}</li>
						</ul>
						<p v-if="pendingRestoreMode === 'recalculated'" class="text-xs text-amber-800 bg-amber-50 border border-amber-200 rounded p-2">
							{{ __("Attendance will be recalculated using current rules.") }}
						</p>
					</div>
				</template>
				<template #actions>
					<div class="flex gap-2 w-full">
						<Button variant="outline" class="min-h-[44px] flex-1" @click="showOtConfirmDialog = false">{{ __("Close") }}</Button>
						<Button variant="solid" theme="red" data-testid="mob-correction-confirm-ot-cancel-btn" class="min-h-[44px] flex-1" :loading="acting" @click="handleCancelApproved(1)">{{ __("Confirm Cancel") }}</Button>
					</div>
				</template>
			</Dialog>
		</ion-content>
	</ion-page>
</template>

<script setup>
import { computed, inject, onMounted, ref, watch } from "vue"
import { useRoute, useRouter } from "vue-router"
import { IonContent, IonHeader, IonPage } from "@ionic/vue"
import { Badge, Dialog, FeatherIcon, frappeRequest, LoadingIndicator, toast } from "frappe-ui"
import { getExtensionMethod, loadExtensions } from "@/data/extensions"

const props = defineProps({
	name: { type: String, default: "" },
	id: { type: String, default: "" },
})

const __ = inject("$translate")
const dayjs = inject("$dayjs")
const employee = inject("$employee")
const route = useRoute()
const router = useRouter()

const doc = ref(null)
const loading = ref(false)
const loadError = ref("")
const acting = ref(false)
const showRejectDialog = ref(false)
const showCancelDialog = ref(false)
const showApprovedCancelDialog = ref(false)
const showOtConfirmDialog = ref(false)
const rejectReason = ref("")
const approvedCancelReason = ref("")
const pendingOtRequests = ref([])
const pendingRestoreMode = ref("exact")
const dialogError = ref("")

const docName = computed(() => props.name || props.id || route.params.name || route.params.id)
const isPending = computed(() => doc.value?.docstatus === 0 && doc.value?.approval_status === "Pending")
const canApprove = computed(() => Boolean(doc.value?.__onload?.can_approve))
const canCancel = computed(() => isPending.value && (canApprove.value || doc.value?.employee === employee.data?.name))
const canCancelApproved = computed(() => Boolean(doc.value?.__onload?.can_cancel_approved))
const decodeText = (val) =>
	String(val || "")
		.replace(/&lt;/g, "<")
		.replace(/&gt;/g, ">")
		.replace(/&amp;/g, "&")
const isCorrectedOutOvernight = computed(() =>
	Boolean(doc.value?.corrected_out_time && doc.value?.attendance_date && dayjs(doc.value.corrected_out_time).isAfter(dayjs(doc.value.attendance_date), "day"))
)
const statusTheme = computed(() => ({ Pending: "orange", Approved: "green", Rejected: "red", Cancelled: "gray" }[doc.value?.approval_status] || "gray"))

const metaRows = computed(() => {
	if (!doc.value) return []
	return [
		{ label: __("Employee"), value: doc.value.employee_name || doc.value.employee },
		{ label: __("Attendance Date"), value: dayjs(doc.value.attendance_date).format("DD/MM/YYYY") },
		doc.value.shift_type ? { label: __("Shift Type"), value: doc.value.shift_type } : null,
		{ label: __("Work Branch"), value: doc.value.work_branch || "-", testId: "mob-correction-detail-branch" },
		{ label: __("Correction Type"), value: __(doc.value.correction_type) },
		{ label: __("Approver"), value: doc.value.approver || "-" },
	].filter(Boolean)
})

const createdCheckinDetails = ref([])
const createdCheckinRows = computed(() => {
	if (createdCheckinDetails.value.length > 0) return createdCheckinDetails.value
	const raw = String(doc.value?.created_checkins || "")
	return raw
		.replace(/\n/g, ",")
		.split(",")
		.map((s) => s.trim())
		.filter(Boolean)
		.map((name) => ({ name, log_type: "", time: "" }))
})

const formatDateTime = (val) => (val ? dayjs(val).format("DD/MM HH:mm:ss") : "-")
const goBack = () => (window.history.length > 1 ? router.back() : router.push({ name: "Home" }))

let loadReqId = 0

async function loadDoc() {
	const targetName = docName.value
	if (!targetName) {
		doc.value = null
		loadError.value = __("Attendance Correction not found.")
		return
	}
	const reqId = ++loadReqId
	loading.value = true
	loadError.value = ""
	try {
		const res = await frappeRequest({ url: "/api/method/frappe.desk.form.load.getdoc", params: { doctype: "Inno Attendance Correction", name: targetName } })
		if (reqId !== loadReqId) return
		const loaded = res?.docs?.[0] || res?.message?.[0] || null
		if (!loaded) {
			doc.value = null
			loadError.value = __("Attendance Correction not found.")
		} else {
			doc.value = loaded
			createdCheckinDetails.value = []
			const detailMethod = getExtensionMethod("mobile_requests", "detail_method")
			if (detailMethod && loaded.created_checkins && loaded.employee === employee.data?.name) {
				try {
					const detailRes = await frappeRequest({
						url: `/api/method/${detailMethod}`,
						params: { doctype: "Inno Attendance Correction", name: targetName },
					})
					if (reqId === loadReqId) {
						const payload = detailRes?.message ?? detailRes ?? {}
						const rows = payload?.details?.created_checkins
						if (Array.isArray(rows)) createdCheckinDetails.value = rows
					}
				} catch {
					// fallback to parsed IDs from doc.created_checkins
				}
			}
		}
	} catch (err) {
		if (reqId !== loadReqId) return
		doc.value = null
		loadError.value = err?.messages?.[0] || err?.message || __("Request failed.")
	} finally {
		if (reqId === loadReqId) {
			loading.value = false
		}
	}
}

async function runAction(methodKey, payload, successMsg, { suppressSuccessToast = false } = {}) {
	const method = getExtensionMethod("mobile_attendance", methodKey)
	if (!method) {
		toast({ title: __("Error"), text: __("Service is not configured."), icon: "alert-circle" })
		return { ok: false, data: null }
	}
	acting.value = true
	try {
		const res = await frappeRequest({ url: `/api/method/${method}`, method: "POST", params: payload })
		const data = res?.message ?? res ?? null
		if (data && typeof data === "object" && data.needs_confirmation) {
			return { ok: true, data }
		}
		if (!suppressSuccessToast) {
			toast({ title: __("Success"), text: successMsg, icon: "check-circle", position: "bottom-center", iconClasses: "text-green-500" })
		}
		await loadDoc()
		return { ok: true, data }
	} catch (err) {
		toast({ title: __("Error"), text: err?.messages?.[0] || err?.message || __("Request failed."), icon: "alert-circle", position: "bottom-center", iconClasses: "text-red-500" })
		return { ok: false, data: null }
	} finally {
		acting.value = false
	}
}

const handleApprove = () => runAction("approve_correction_method", { name: doc.value.name }, __("Attendance correction approved."))

async function handleReject() {
	dialogError.value = ""
	if (!rejectReason.value.trim()) return (dialogError.value = __("Rejection reason is required."))
	const { ok } = await runAction("reject_correction_method", { name: doc.value.name, reason: rejectReason.value.trim() }, __("Attendance correction rejected."))
	if (ok) {
		showRejectDialog.value = false
		rejectReason.value = ""
	}
}

async function handleCancel() {
	const { ok } = await runAction("cancel_correction_method", { name: doc.value.name }, __("Attendance correction cancelled."))
	if (ok) {
		showCancelDialog.value = false
	}
}

function openApprovedCancelDialog() {
	dialogError.value = ""
	approvedCancelReason.value = ""
	showApprovedCancelDialog.value = true
}

async function handleCancelApproved(confirmFlag) {
	dialogError.value = ""
	const reason = approvedCancelReason.value.trim()
	if (!reason) {
		dialogError.value = __("A cancellation reason is required.")
		return
	}
	const { ok, data } = await runAction(
		"cancel_correction_method",
		{ name: doc.value.name, reason, confirm: confirmFlag ? 1 : 0 },
		__("Attendance correction cancelled."),
		{ suppressSuccessToast: true }
	)
	if (!ok) return
	if (data && typeof data === "object" && data.needs_confirmation) {
		pendingOtRequests.value = Array.isArray(data.overtime_requests) ? data.overtime_requests : []
		pendingRestoreMode.value = data.restoration_mode || "exact"
		showApprovedCancelDialog.value = false
		showOtConfirmDialog.value = true
		return
	}
	showApprovedCancelDialog.value = false
	showOtConfirmDialog.value = false
	approvedCancelReason.value = ""
	toast({
		title: __("Success"),
		text:
			data?.restoration_mode === "recalculated"
				? __("Attendance correction cancelled. Attendance was recalculated using current rules.")
				: __("Attendance correction cancelled and previous attendance restored."),
		icon: "check-circle",
		position: "bottom-center",
		iconClasses: "text-green-500",
	})
}

watch(docName, (nextName, prevName) => {
	if (nextName && nextName !== prevName) {
		doc.value = null
		loadDoc()
	}
})

onMounted(async () => {
	await loadExtensions()
	await loadDoc()
})
</script>
