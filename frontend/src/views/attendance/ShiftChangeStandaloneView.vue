<template>
	<ion-page>
		<ion-header class="ion-no-border bg-white border-b border-gray-200">
			<div class="w-full sm:max-w-xl sm:mx-auto px-3 py-2 flex items-center gap-1">
				<button
					type="button"
					data-testid="mob-shift-change-back-btn"
					class="min-h-[44px] min-w-[44px] flex items-center justify-center rounded-lg text-gray-700 hover:bg-gray-100"
					:aria-label="__('Back')"
					@click="goBack"
				>
					<FeatherIcon name="chevron-left" class="w-5 h-5" />
				</button>
				<h1 class="text-lg font-bold text-gray-900 truncate">{{ __("Request a Shift") }}</h1>
			</div>
		</ion-header>

		<ion-content>
			<div class="w-full sm:max-w-xl sm:mx-auto min-h-full bg-gray-50 p-4 flex flex-col gap-4 pb-10">
				<div class="bg-white rounded-xl border border-gray-200 p-4 flex flex-col gap-3">
					<label class="flex flex-col gap-1">
						<span class="text-xs font-semibold text-gray-700">{{ __("Select shift date") }}</span>
						<input
							v-model="selectedDate"
							type="date"
							data-testid="mob-shift-change-date"
							class="min-h-[44px] w-full rounded-lg border border-gray-300 px-3 text-sm text-gray-900 bg-white"
							@change="loadShiftsForDate"
						/>
					</label>
					<p class="text-xs text-gray-500">
						{{ __("Choose one of your assigned shifts to swap, hand over, or change shift.") }}
					</p>
				</div>

				<div v-if="loading" class="bg-white rounded-xl border border-gray-200 p-6 flex items-center justify-center gap-2 text-gray-600">
					<LoadingIndicator class="w-5 h-5" />
					<span class="text-sm">{{ __("Loading shifts...") }}</span>
				</div>

				<div v-else-if="loadError" role="alert" class="bg-red-50 rounded-xl border border-red-200 p-4 text-xs font-medium text-red-800">
					{{ loadError }}
				</div>

				<div v-else-if="dateShifts.length > 0" class="flex flex-col gap-2.5">
					<div class="text-xs font-semibold uppercase tracking-wide text-gray-500">
						{{ __("Assigned shifts on {0}", [dayjs(selectedDate).format("DD/MM/YYYY")]) }}
					</div>
					<button
						v-for="sa in dateShifts"
						:key="sa.name"
						type="button"
						data-testid="mob-shift-change-item"
						class="bg-white rounded-xl border border-gray-200 p-4 text-left flex items-center justify-between gap-3 hover:border-gray-400 active:bg-gray-50"
						@click="openShiftSheet(sa, selectedDate)"
					>
						<div class="min-w-0 flex flex-col gap-0.5">
							<span class="text-sm font-bold text-gray-900 truncate">{{ sa.shift_type }}</span>
							<span v-if="sa.start_time && sa.end_time" class="text-xs text-gray-500">
								{{ formatTime(sa.start_time) }} - {{ formatTime(sa.end_time) }}
							</span>
							<span v-if="sa.custom_work_branch" class="text-xs text-gray-500 truncate">
								{{ sa.custom_work_branch }}
							</span>
						</div>
						<FeatherIcon name="chevron-right" class="w-4 h-4 text-gray-400 shrink-0" />
					</button>
				</div>

				<div v-else class="bg-white rounded-xl border border-gray-200 p-5 flex flex-col gap-2 text-center">
					<p class="text-sm font-medium text-gray-700">
						{{ __("No assigned shift found on {0}.", [dayjs(selectedDate).format("DD/MM/YYYY")]) }}
					</p>
					<p class="text-xs text-gray-500">
						{{ __("Pick another date above or choose one of your upcoming shifts below.") }}
					</p>
				</div>

				<div v-if="upcomingShifts.length > 0" class="flex flex-col gap-2.5">
					<div class="text-xs font-semibold uppercase tracking-wide text-gray-500">
						{{ __("Upcoming Shifts") }}
					</div>
					<button
						v-for="sa in upcomingShifts"
						:key="`${sa.name}-${sa.start_date}`"
						type="button"
						data-testid="mob-shift-change-upcoming-item"
						class="bg-white rounded-xl border border-gray-200 p-3.5 text-left flex items-center justify-between gap-3 hover:border-gray-400 active:bg-gray-50"
						@click="openShiftSheet(sa, sa.start_date)"
					>
						<div class="min-w-0 flex flex-col gap-0.5">
							<span class="text-sm font-semibold text-gray-900 truncate">{{ sa.shift_type }}</span>
							<span class="text-xs text-gray-500">
								{{ dayjs(sa.start_date).format("DD/MM/YYYY") }}
								<span v-if="sa.start_time && sa.end_time"> &middot; {{ formatTime(sa.start_time) }} - {{ formatTime(sa.end_time) }}</span>
							</span>
						</div>
						<FeatherIcon name="chevron-right" class="w-4 h-4 text-gray-400 shrink-0" />
					</button>
				</div>
			</div>

			<ShiftRequestSheet
				v-model="showSheet"
				:date="sheetDate"
				:shift="activeShift"
				initial-mode="swap"
				@submitted="onSubmitted"
			/>
		</ion-content>
	</ion-page>
</template>

<script setup>
import { inject, onMounted, ref, watch } from "vue"
import { useRoute, useRouter } from "vue-router"
import { IonContent, IonHeader, IonPage, onIonViewWillEnter, onIonViewWillLeave } from "@ionic/vue"
import { FeatherIcon, frappeRequest, LoadingIndicator } from "frappe-ui"

import ShiftRequestSheet from "@/components/ShiftRequestSheet.vue"
import { getExtensionMethod, loadExtensions } from "@/data/extensions"

const __ = inject("$translate")
const dayjs = inject("$dayjs")
const employee = inject("$employee")
const route = useRoute()
const router = useRouter()

const selectedDate = ref(typeof route.query.date === "string" && route.query.date ? route.query.date : dayjs().format("YYYY-MM-DD"))
const loading = ref(false)
const loadError = ref("")
const dateShifts = ref([])
const upcomingShifts = ref([])
const showSheet = ref(false)
const activeShift = ref(null)
const sheetDate = ref(selectedDate.value)
const autoOpened = ref(false)

const formatTime = (t) => {
	if (!t) return ""
	const parts = String(t).split(":")
	if (parts.length >= 2) {
		return `${parts[0].padStart(2, "0")}:${parts[1].padStart(2, "0")}`
	}
	return String(t).slice(0, 5)
}
const goBack = () => (window.history.length > 1 ? router.back() : router.push({ name: "RequestsHubView" }))

// The sheet is mounted on the body, so it does not hide together with this page. Ionic can keep the page
// mounted after the user leaves, so a late response must not open the sheet over the next screen either.
let isActive = true
onIonViewWillEnter(() => {
	isActive = true
})
onIonViewWillLeave(() => {
	isActive = false
	showSheet.value = false
})

function openShiftSheet(sa, dateStr) {
	activeShift.value = sa
	sheetDate.value = dateStr || selectedDate.value
	showSheet.value = true
}

function onSubmitted() {
	router.replace({ name: "RequestsHubView" })
}

async function fetchAssignmentsForDate(dateStr) {
	const empName = employee?.data?.name
	if (!empName || !dateStr) return []
	const method = getExtensionMethod("mobile_attendance", "employee_assignments_method")
	loadError.value = ""
	try {
		if (method) {
			const res = await frappeRequest({
				url: `/api/method/${method}`,
				params: { employee: empName, date: dateStr },
			})
			return res?.message ?? res ?? []
		}
		const res = await frappeRequest({
			url: "/api/method/frappe.client.get_list",
			params: {
				doctype: "Shift Assignment",
				fields: JSON.stringify(["name", "shift_type", "start_date", "end_date", "custom_work_branch"]),
				filters: JSON.stringify([
					["employee", "=", empName],
					["docstatus", "=", 1],
					["status", "=", "Active"],
					["start_date", "<=", dateStr],
				]),
				order_by: "start_date asc",
				limit_page_length: 20,
			},
		})
		const rows = res?.message ?? res ?? []
		return rows.filter((r) => !r.end_date || r.end_date >= dateStr)
	} catch (err) {
		loadError.value = err?.messages?.[0] || err?.message || __("Could not load shifts.")
		return []
	}
}

async function loadShiftsForDate() {
	loading.value = true
	try {
		dateShifts.value = await fetchAssignmentsForDate(selectedDate.value)
	} finally {
		loading.value = false
	}
}

async function loadUpcomingShifts() {
	const empName = employee?.data?.name
	if (!empName) return
	const today = dayjs().format("YYYY-MM-DD")
	try {
		const res = await frappeRequest({
			url: "/api/method/frappe.client.get_list",
			params: {
				doctype: "Shift Assignment",
				fields: JSON.stringify(["name", "shift_type", "start_date", "end_date", "custom_work_branch"]),
				filters: JSON.stringify([
					["employee", "=", empName],
					["docstatus", "=", 1],
					["status", "=", "Active"],
				]),
				order_by: "start_date asc",
				limit_page_length: 30,
			},
		})
		const rows = res?.message ?? res ?? []
		upcomingShifts.value = rows
			.filter((r) => !r.end_date || r.end_date >= today || r.start_date >= today)
			.map((r) => ({ ...r, start_date: r.start_date < today ? today : r.start_date }))
			.slice(0, 10)
	} catch {
		upcomingShifts.value = []
	}
}

async function initializeShifts() {
	if (!employee?.data?.name) return
	await Promise.all([loadShiftsForDate(), loadUpcomingShifts()])
	if (isActive && !autoOpened.value && dateShifts.value.length === 1) {
		autoOpened.value = true
		openShiftSheet(dateShifts.value[0], selectedDate.value)
	}
}

watch(
	() => employee?.data?.name,
	(name) => {
		if (name) initializeShifts()
	}
)

onMounted(async () => {
	await loadExtensions()
	await initializeShifts()
})
</script>
