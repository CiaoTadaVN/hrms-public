<template>
	<div class="w-full">
		<TabButtons
			v-if="showTeamTab"
			:buttons="TAB_BUTTONS"
			v-model="activeTab"
		/>
		<div v-else class="text-lg font-medium text-gray-900 mb-3">
			{{ __("My Requests") }}
		</div>
		<div v-if="activeTab == 'My Requests' && unifiedListMethod" class="flex flex-col gap-2" data-testid="mob-home-unified-requests">
			<div v-if="loadingUnified" class="bg-white rounded-lg border p-4 text-center text-xs text-gray-500">
				{{ __("Loading...") }}
			</div>
			<div v-else-if="unifiedMyRequests.length === 0" class="bg-white rounded-lg border p-4 text-center text-xs text-gray-500">
				{{ __("No requests found.") }}
			</div>
			<button
				v-for="item in unifiedMyRequests"
				:key="`${item.doctype}:${item.name}`"
				type="button"
				data-testid="mob-home-request-item"
				class="w-full bg-white rounded-lg border border-gray-200 p-3 flex items-center justify-between gap-2 text-left hover:border-gray-400 transition"
				@click="openUnifiedRequest(item)"
			>
				<div class="flex flex-col gap-0.5 min-w-0">
					<span class="text-xs font-semibold text-gray-900 truncate">{{ __(item.doctype) }}</span>
					<span class="text-xs text-gray-500 truncate">{{ formatUnifiedSummary(item) }}</span>
				</div>
				<Badge
					variant="subtle"
					:theme="unifiedStatusTheme(item.approval_status || item.status)"
					:label="__(item.approval_status || item.status || 'Pending', null, item.doctype)"
					size="sm"
				/>
			</button>
		</div>
		<RequestList v-else-if="activeTab == 'My Requests'" :items="myRequests" />
		<RequestList
			v-else-if="showTeamTab && activeTab == 'Team Requests'"
			:items="teamRequests"
			:teamRequests="true"
		/>
	</div>
</template>

<script setup>
import { ref, inject, onMounted, computed, markRaw } from "vue"

import TabButtons from "@/components/TabButtons.vue"
import RequestList from "@/components/RequestList.vue"

import { myAttendanceRequests, myShiftRequests, teamShiftRequests, teamAttendanceRequests } from "@/data/attendance"
import { myClaims, teamClaims } from "@/data/claims"
import { myLeaves, teamLeaves } from "@/data/leaves"

import AttendanceRequestItem from "@/components/AttendanceRequestItem.vue"
import ExpenseClaimItem from "@/components/ExpenseClaimItem.vue"
import LeaveRequestItem from "@/components/LeaveRequestItem.vue"
import ShiftRequestItem from "@/components/ShiftRequestItem.vue"

import { useRouter } from "vue-router"
import { Badge, frappeRequest } from "frappe-ui"
import { useListUpdate } from "@/composables/realtime"
import { getExtensionMethod, getExtensions, isModuleHidden, loadExtensions } from "@/data/extensions"

const __ = inject("$translate")
const dayjs = inject("$dayjs")
const router = useRouter()
const activeTab = ref("My Requests")
const socket = inject("$socket")

const unifiedListMethod = computed(() => getExtensionMethod("mobile_requests", "list_method"))
const unifiedMyRequests = ref([])
const loadingUnified = ref(false)

function unifiedStatusTheme(status) {
	if (status === "Approved") return "green"
	if (status === "Rejected") return "red"
	if (status === "Cancelled") return "gray"
	return "orange"
}

const formatDate = (value) => (value ? dayjs(value).format("DD/MM/YYYY") : "")

function formatDateRange(from, to) {
	return from && to && from !== to ? `${formatDate(from)} → ${formatDate(to)}` : formatDate(from)
}

function formatUnifiedSummary(item) {
	const d = item?.details || {}
	if (item?.doctype === "Leave Application") {
		const lt = d.leave_type ? __(d.leave_type, null, "Leave Type") : ""
		return [lt, formatDateRange(d.from_date, d.to_date)].filter(Boolean).join(" · ") || item.name
	}
	if (item?.doctype === "Shift Request") {
		return [d.shift_type, formatDateRange(d.from_date, d.to_date)].filter(Boolean).join(" · ") || item.name
	}
	if (item?.doctype === "Inno Attendance Correction") {
		const ct = d.correction_type ? __(d.correction_type) : ""
		return [formatDate(d.attendance_date), ct].filter(Boolean).join(" · ") || item.name
	}
	if (item?.doctype === "Inno Overtime Request") {
		const hrs = d.requested_hours != null ? `${d.requested_hours}h` : ""
		return [formatDate(d.overtime_date), d.shift, hrs].filter(Boolean).join(" · ") || item.name
	}
	return item?.name || ""
}

function openUnifiedRequest(item) {
	router.push({ name: "RequestDetailView", params: { doctype: item.doctype, name: item.name } })
}

async function loadUnifiedRequests() {
	const method = unifiedListMethod.value
	if (!method) return
	loadingUnified.value = true
	try {
		const res = await frappeRequest({
			url: `/api/method/${method}`,
			params: { page: 1, page_size: 10 },
		})
		const payload = res?.message ?? res ?? {}
		unifiedMyRequests.value = Array.isArray(payload.items) ? payload.items : []
	} catch {
		unifiedMyRequests.value = []
	} finally {
		loadingUnified.value = false
	}
}

const showTeamTab = computed(() => getExtensions()?.can_view_team_requests !== false)
const TAB_BUTTONS = ["My Requests", "Team Requests"] // __("My Requests"), __("Team Requests")

const myRequests = computed(() =>
	updateRequestDetails(
		myLeaves,
		myClaims,
		myShiftRequests,
		isModuleHidden("AttendanceRequests") ? null : myAttendanceRequests
	)
)

const teamRequests = computed(() =>
	updateRequestDetails(
		teamLeaves,
		teamClaims,
		teamShiftRequests,
		isModuleHidden("AttendanceRequests") ? null : teamAttendanceRequests
	)
)

function updateRequestDetails(leaves, claims, shiftRequests, attendanceRequests) {
	const requests = [leaves, claims, shiftRequests, attendanceRequests].reduce(
		(acc, resource) => acc.concat(resource?.data || []),
		[]
	)

	const componentMap = {
		"Leave Application": LeaveRequestItem,
		"Expense Claim": ExpenseClaimItem,
		"Shift Request": ShiftRequestItem,
		"Attendance Request": AttendanceRequestItem,
	}
	requests.forEach((request) => {
		request.component = markRaw(componentMap[request.doctype])
	})

	return getSortedRequests(requests)
}

function getSortedRequests(list) {
	// return top 10 requests sorted by posting date
	return list
		.sort((a, b) => {
			return new Date(b.creation) - new Date(a.creation)
		})
		.splice(0, 10)
}

onMounted(async () => {
	await loadExtensions()
	if (unifiedListMethod.value) {
		loadUnifiedRequests()
	}
	useListUpdate(socket, "Leave Application", () => {
		teamLeaves.reload()
		if (unifiedListMethod.value) loadUnifiedRequests()
	})
	useListUpdate(socket, "Expense Claim", () => teamClaims.reload())
	useListUpdate(socket, "Shift Request", () => {
		teamShiftRequests.reload()
		if (unifiedListMethod.value) loadUnifiedRequests()
	})
	useListUpdate(socket, "Inno Attendance Correction", () => {
		if (unifiedListMethod.value) loadUnifiedRequests()
	})
	useListUpdate(socket, "Inno Overtime Request", () => {
		if (unifiedListMethod.value) loadUnifiedRequests()
	})
	if (!isModuleHidden("AttendanceRequests")) {
		useListUpdate(socket, "Attendance Request", () => teamAttendanceRequests.reload())
	}
})
</script>
