<template>
	<ion-page>
		<ion-header class="ion-no-border bg-white shadow-sm border-b">
			<div class="w-full sm:max-w-xl sm:mx-auto flex flex-row py-3 px-3 items-center justify-between">
				<div class="flex flex-row items-center gap-1">
					<button
						type="button"
						class="min-h-[44px] min-w-[44px] flex items-center justify-center rounded-lg text-gray-700 hover:bg-gray-100"
						:aria-label="__('Back')"
						data-testid="mob-requests-back-btn"
						@click="goBack"
					>
						<FeatherIcon name="chevron-left" class="h-5 w-5" />
					</button>
					<h2 class="text-lg font-semibold text-gray-900" data-testid="mob-requests-title">{{ __("My Requests") }}</h2>
				</div>
				<Button variant="solid" class="min-h-[44px]" data-testid="mob-requests-create-btn" @click="showCreateSheet = true">
					<template #prefix><FeatherIcon name="plus" class="w-4 h-4" /></template>
					{{ __("Create") }}
				</Button>
			</div>
		</ion-header>

		<ion-content>
			<ion-refresher slot="fixed" @ionRefresh="handleRefresh($event)"><ion-refresher-content /></ion-refresher>
			<div class="flex flex-col gap-3 p-4 w-full sm:max-w-xl sm:mx-auto pb-20">
				<div class="relative">
					<div class="flex flex-row gap-2 overflow-x-auto pb-1 pr-6 hide-scrollbar">
						<button
							v-for="opt in TYPE_FILTERS"
							:key="opt.value"
							type="button"
							:data-testid="`mob-requests-filter-type-${opt.slug}`"
							:class="[
								'px-3 py-2 rounded-full text-xs font-medium whitespace-nowrap border min-h-[44px]',
								selectedType === opt.value ? 'bg-gray-900 text-white border-gray-900' : 'bg-white text-gray-700 border-gray-200',
							]"
							@click="setTypeFilter(opt.value)"
						>
							{{ __(opt.value) }}
						</button>
					</div>
					<div class="pointer-events-none absolute right-0 top-0 bottom-1 w-6 bg-gradient-to-l from-gray-50 to-transparent" aria-hidden="true" />
				</div>

				<div class="relative">
					<div class="flex flex-row gap-2 overflow-x-auto pb-1 pr-6 hide-scrollbar">
						<button
							v-for="opt in STATUS_FILTERS"
							:key="opt.value"
							type="button"
							:data-testid="`mob-requests-filter-status-${opt.slug}`"
							:class="[
								'px-3 py-2 rounded-full text-xs font-medium whitespace-nowrap border min-h-[44px]',
								selectedStatus === opt.value ? 'bg-blue-600 text-white border-blue-600' : 'bg-white text-gray-600 border-gray-200',
							]"
							@click="setStatusFilter(opt.value)"
						>
							{{ translateStatus(opt.value) }}
						</button>
					</div>
					<div class="pointer-events-none absolute right-0 top-0 bottom-1 w-6 bg-gradient-to-l from-gray-50 to-transparent" aria-hidden="true" />
				</div>

				<div v-if="errorMessage && items.length" class="bg-red-50 rounded-lg p-3 flex items-center justify-between gap-2 border border-red-200" data-testid="mob-requests-error-banner">
					<p class="text-xs text-red-700">{{ errorMessage }}</p>
					<Button variant="outline" size="sm" @click="fetchRequests(1, false)">
						{{ __("Retry") }}
					</Button>
				</div>

				<div v-if="loading && !items.length" class="flex py-12 justify-center" data-testid="mob-requests-loading">
					<LoadingIndicator class="w-8 h-8 text-gray-800" />
				</div>

				<div v-else-if="errorMessage && !items.length" class="bg-white rounded p-6 text-center flex flex-col items-center gap-3 border border-red-100" data-testid="mob-requests-error">
					<p class="text-sm text-red-600">{{ errorMessage }}</p>
					<Button variant="outline" class="min-h-[44px]" data-testid="mob-requests-retry-btn" @click="fetchRequests(1, false)">
						{{ __("Retry") }}
					</Button>
				</div>

				<div v-else-if="items.length" class="flex flex-col gap-2.5" data-testid="mob-requests-list">
					<div class="text-xs text-gray-500 px-1" data-testid="mob-requests-count">{{ __("{0} requests", [totalCount]) }}</div>
					<button
						v-for="item in items"
						:key="`${item.doctype}:${item.name}`"
						type="button"
						:data-testid="`mob-request-row-${item.name}`"
						:data-doctype="item.doctype"
						:data-status="normalizedStatus(item)"
						class="w-full text-left bg-white rounded-lg p-3.5 border border-gray-200 flex flex-col gap-1.5 active:bg-gray-50 min-h-[44px]"
						@click="openDetail(item)"
					>
						<div class="flex flex-row items-center justify-between gap-2">
							<span class="text-xs font-medium text-gray-500">{{ __(item.doctype) }}</span>
							<Badge variant="outline" :theme="statusTheme(normalizedStatus(item))" :label="translateStatus(normalizedStatus(item), item.doctype)" size="md" />
						</div>
						<div class="flex flex-row items-center justify-between gap-2">
							<span class="text-sm font-semibold text-gray-900 truncate">{{ itemTitle(item) }}</span>
							<FeatherIcon name="chevron-right" class="h-4 w-4 text-gray-400 shrink-0" />
						</div>
						<div class="flex flex-row flex-wrap items-center gap-2 text-xs text-gray-500">
							<span>{{ item.name }}</span>
							<span v-if="itemDateSummary(item)">&middot; {{ itemDateSummary(item) }}</span>
							<span v-if="itemMetric(item)">&middot; {{ itemMetric(item) }}</span>
						</div>
						<p v-if="item.reason || item.description" class="text-xs text-gray-600 line-clamp-1">
							{{ item.reason || item.description }}
						</p>
						<p v-if="Number(item.total_branches) === 2 && normalizedStatus(item) !== 'Rejected' && normalizedStatus(item) !== 'Cancelled'" class="text-xs text-blue-700 font-medium" data-testid="mob-request-branch-progress">
							{{ __("{0}/{1} branches approved", [Number(item.approved_branches || 0), 2]) }}
						</p>
						<p v-if="normalizedStatus(item) === 'Rejected' && item.rejection_reason" class="text-xs text-red-600 line-clamp-1">
							{{ decodeText(item.rejection_reason) }}
						</p>
						<p v-if="normalizedStatus(item) === 'Cancelled' && item.details?.cancellation_reason" class="text-xs text-gray-600 line-clamp-1">
							{{ __("Cancellation Reason") }}: {{ decodeText(item.details.cancellation_reason) }}
						</p>
					</button>

					<Button
						v-if="hasMore"
						variant="outline"
						class="w-full py-3 mt-1 min-h-[44px]"
						data-testid="mob-requests-load-more"
						:loading="loadingMore"
						@click="loadMore"
					>
						{{ __("Load more") }}
					</Button>
				</div>

				<EmptyState v-else data-testid="mob-requests-empty" :message="__('No requests found')" />
			</div>
		</ion-content>

		<ion-modal :is-open="showCreateSheet" @didDismiss="showCreateSheet = false" :initial-breakpoint="1" :breakpoints="[0, 1]">
			<div class="bg-white w-full p-4 pb-8 flex flex-col gap-2" data-testid="mob-requests-create-sheet">
				<div class="text-base font-semibold text-gray-900 pb-2 border-b">{{ __("Create") }}</div>
				<button
					v-for="action in CREATE_ACTIONS"
					:key="action.route"
					type="button"
					:data-testid="action.testId"
					class="w-full flex flex-row items-center justify-between p-3.5 rounded-lg hover:bg-gray-50 active:bg-gray-100 text-left min-h-[44px] border border-gray-100"
					@click="navigateToCreate(action.route)"
				>
					<div class="flex flex-row items-center gap-3">
						<FeatherIcon :name="action.icon" class="w-5 h-5 text-gray-600" />
						<span class="text-sm font-medium text-gray-900">{{ __(action.label) }}</span>
					</div>
					<FeatherIcon name="chevron-right" class="w-4 h-4 text-gray-400" />
				</button>
			</div>
		</ion-modal>
	</ion-page>
</template>

<script setup>
import { inject, onMounted, ref } from "vue"
import { useRouter } from "vue-router"
import {
	IonPage,
	IonHeader,
	IonContent,
	IonModal,
	IonRefresher,
	IonRefresherContent,
	onIonViewWillEnter,
} from "@ionic/vue"
import { Badge, FeatherIcon, LoadingIndicator, frappeRequest } from "frappe-ui"
import { getExtensionMethod, loadExtensions } from "@/data/extensions"

const __ = inject("$translate")
const dayjs = inject("$dayjs")
const router = useRouter()
const PAGE_SIZE = 20

const TYPE_FILTERS = [
	{ value: "All", slug: "all" },
	{ value: "Shift Request", slug: "shift-request" },
	{ value: "Leave Application", slug: "leave-application" },
	{ value: "Inno Attendance Correction", slug: "inno-attendance-correction" },
	{ value: "Inno Overtime Request", slug: "inno-overtime-request" },
]
const STATUS_FILTERS = [
	{ value: "All", slug: "all" },
	{ value: "Pending", slug: "pending" },
	{ value: "Approved", slug: "approved" },
	{ value: "Rejected", slug: "rejected" },
	{ value: "Cancelled", slug: "cancelled" },
]
const CREATE_ACTIONS = [
	{ label: "Request a Shift", route: "ShiftChangeStandaloneView", icon: "repeat", testId: "mob-create-shift-request" },
	{ label: "Request Leave", route: "LeaveApplicationFormView", icon: "calendar", testId: "mob-create-leave-application" },
	{ label: "Attendance Correction", route: "AttendanceCorrectionFormView", icon: "clock", testId: "mob-create-attendance-correction" },
	{ label: "Request Overtime", route: "OvertimeRequestFormView", icon: "plus-circle", testId: "mob-create-overtime-request" },
]

const selectedType = ref("All")
const selectedStatus = ref("All")
const items = ref([])
const totalCount = ref(0)
const currentPage = ref(1)
const hasMore = ref(false)
const loading = ref(false)
const loadingMore = ref(false)
const errorMessage = ref("")
const showCreateSheet = ref(false)

const goBack = () => (window.history.length > 1 ? router.back() : router.push({ name: "Home" }))
const formatDate = (d) => (d ? dayjs(d).format("DD/MM/YYYY") : "")
const extractError = (err, fallback) => err?.messages?.[0] || err?.message || fallback

const decodeText = (val) =>
	String(val || "")
		.replace(/&lt;/g, "<")
		.replace(/&gt;/g, ">")
		.replace(/&amp;/g, "&")

function normalizedStatus(item) {
	const raw = item?.normalized_status || item?.approval_status || item?.status || ""
	if (raw === "Draft") return "Draft"
	if (raw === "Open" || (item?.docstatus === 0 && !raw)) return "Pending"
	return raw || "Pending"
}

// A bare status word has other meanings in the other apps ("Approved" is "in use"), so every
// status is translated with a request doctype as context. Filter buttons have no request.
function translateStatus(status, doctype = "Leave Application") {
	return __(status, null, doctype)
}

function statusTheme(status) {
	if (status === "Approved") return "green"
	if (status === "Rejected") return "red"
	if (status === "Cancelled" || status === "Draft") return "gray"
	return "orange"
}

function itemTitle(item) {
	const details = item.details || item
	if (item.title || details.title) return item.title || details.title
	if (item.doctype === "Shift Request") return details.shift_type || __(item.doctype)
	if (item.doctype === "Leave Application") {
		return details.leave_type ? __(details.leave_type, null, "Leave Type") : __(item.doctype)
	}
	if (item.doctype === "Inno Attendance Correction") {
		return details.correction_type ? __(details.correction_type) : __(item.doctype)
	}
	if (item.doctype === "Inno Overtime Request") {
		return details.shift ? `${__(item.doctype)} · ${details.shift}` : __(item.doctype)
	}
	return __(item.doctype || "")
}

function itemDateSummary(item) {
	const details = item.details || item
	if (item.date_label || details.date_label) return item.date_label || details.date_label
	const start = details.from_date || details.attendance_date || details.overtime_date
	if (!start) return ""
	if (!details.to_date || start === details.to_date) return formatDate(start)
	return `${formatDate(start)} - ${formatDate(details.to_date)}`
}

function itemMetric(item) {
	const details = item.details || item
	if (item.doctype === "Leave Application" && details.total_leave_days != null) {
		return __("{0}d", [details.total_leave_days])
	}
	if (item.doctype === "Inno Overtime Request" && details.requested_hours != null) {
		return `${details.requested_hours}h`
	}
	return ""
}

let listReqId = 0

async function fetchRequests(page = 1, append = false) {
	const reqId = ++listReqId
	await loadExtensions()
	if (reqId !== listReqId) return
	const method = getExtensionMethod("mobile_requests", "list_method")
	if (!method) {
		errorMessage.value = __("This feature is not enabled on this server.")
		return
	}
	if (append) {
		loadingMore.value = true
		errorMessage.value = ""
	} else {
		loading.value = true
		errorMessage.value = ""
	}
	try {
		const params = { page, page_size: PAGE_SIZE }
		if (selectedType.value !== "All") params.request_type = selectedType.value
		if (selectedStatus.value !== "All") params.status = selectedStatus.value

		const res = await frappeRequest({ url: `/api/method/${method}`, params })
		if (reqId !== listReqId) return
		const payload = res?.message || res || {}
		const rows = Array.isArray(payload)
			? payload
			: payload.items || payload.rows || payload.requests || payload.data || []

		if (append) {
			const seen = new Set(items.value.map((r) => `${r.doctype}:${r.name}`))
			items.value = [...items.value, ...rows.filter((r) => !seen.has(`${r.doctype}:${r.name}`))]
		} else {
			items.value = rows
		}
		currentPage.value = page
		totalCount.value = Number(payload.total ?? payload.total_count ?? items.value.length)
		hasMore.value =
			typeof payload.has_more === "boolean"
				? payload.has_more
				: typeof payload.has_next === "boolean"
					? payload.has_next
					: page * PAGE_SIZE < totalCount.value
	} catch (err) {
		if (reqId !== listReqId) return
		if (!append) items.value = []
		errorMessage.value = extractError(err, __("Could not load requests."))
	} finally {
		if (reqId === listReqId) {
			loading.value = false
			loadingMore.value = false
		}
	}
}

function setTypeFilter(type) {
	if (selectedType.value === type) return
	selectedType.value = type
	fetchRequests(1, false)
}

function setStatusFilter(status) {
	if (selectedStatus.value === status) return
	selectedStatus.value = status
	fetchRequests(1, false)
}

function loadMore() {
	if (!loadingMore.value && hasMore.value) fetchRequests(currentPage.value + 1, true)
}

async function handleRefresh(event) {
	await fetchRequests(1, false)
	event?.target?.complete()
}

function openDetail(item) {
	router.push({ name: "RequestDetailView", params: { doctype: item.doctype, name: item.name } })
}

function navigateToCreate(routeName) {
	showCreateSheet.value = false
	if (router.hasRoute(routeName)) router.push({ name: routeName })
}

let hasMounted = false
onMounted(async () => {
	await fetchRequests(1, false)
	hasMounted = true
})
onIonViewWillEnter(() => {
	if (hasMounted) fetchRequests(1, false)
})
</script>
