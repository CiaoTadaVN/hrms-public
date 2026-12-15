<template>
	<ion-page>
		<ion-header class="ion-no-border bg-white border-b border-gray-200">
			<div class="w-full sm:max-w-xl sm:mx-auto px-3 py-2 flex items-center justify-between gap-2">
				<div class="flex items-center gap-1 min-w-0">
					<button
						type="button"
						data-testid="mob-history-back-btn"
						class="min-h-[44px] min-w-[44px] flex items-center justify-center rounded-lg text-gray-700 hover:bg-gray-100"
						:aria-label="__('Back')"
						@click="goBack"
					>
						<FeatherIcon name="chevron-left" class="w-5 h-5" />
					</button>
					<h1 class="text-lg font-bold text-gray-900 truncate">
						{{ __("Attendance History") }}
					</h1>
				</div>
				<router-link
					v-if="hasCorrectionFeature"
					:to="{ name: 'AttendanceCorrectionFormView' }"
					v-slot="{ navigate }"
				>
					<Button
						variant="outline"
						data-testid="mob-history-new-correction-btn"
						class="min-h-[44px] px-3 text-xs font-semibold shrink-0"
						@click="navigate"
					>
						{{ __("Correct Attendance") }}
					</Button>
				</router-link>
			</div>
		</ion-header>

		<ion-content>
			<div class="w-full sm:max-w-xl sm:mx-auto min-h-full bg-gray-50 p-4 flex flex-col gap-4 pb-8">
				<!-- Month Switcher & Date Range Filter -->
				<div class="bg-white rounded-xl border border-gray-200 p-3 flex flex-col gap-3">
					<div class="flex items-center justify-between gap-2">
						<button
							type="button"
							data-testid="mob-history-prev-month"
							class="min-h-[44px] min-w-[44px] flex items-center justify-center rounded-lg border border-gray-200 text-gray-700 hover:bg-gray-50"
							:aria-label="__('Previous Month')"
							@click="shiftMonth(-1)"
						>
							<FeatherIcon name="chevron-left" class="w-5 h-5" />
						</button>
						<div
							data-testid="mob-history-month-label"
							class="text-sm font-bold text-gray-900 text-center"
						>
							{{ __("Month {0}", [currentMonth.format("MM/YYYY")]) }}
						</div>
						<button
							type="button"
							data-testid="mob-history-next-month"
							class="min-h-[44px] min-w-[44px] flex items-center justify-center rounded-lg border border-gray-200 text-gray-700 hover:bg-gray-50"
							:aria-label="__('Next Month')"
							@click="shiftMonth(1)"
						>
							<FeatherIcon name="chevron-right" class="w-5 h-5" />
						</button>
					</div>

					<div class="grid grid-cols-2 gap-2">
						<label class="flex flex-col gap-1">
							<span class="text-xs font-medium text-gray-600">{{ __("From Date") }}</span>
							<input
								v-model="fromDate"
								type="date"
								data-testid="mob-history-from-date"
								class="min-h-[44px] w-full rounded-lg border border-gray-300 px-2.5 text-sm text-gray-900 bg-white"
								@change="applyDateRange"
							/>
						</label>
						<label class="flex flex-col gap-1">
							<span class="text-xs font-medium text-gray-600">{{ __("To Date") }}</span>
							<input
								v-model="toDate"
								type="date"
								data-testid="mob-history-to-date"
								class="min-h-[44px] w-full rounded-lg border border-gray-300 px-2.5 text-sm text-gray-900 bg-white"
								@change="applyDateRange"
							/>
						</label>
					</div>

					<p v-if="rangeError" class="text-xs text-red-600 font-medium">
						{{ rangeError }}
					</p>
				</div>

				<!-- Loading State -->
				<div
					v-if="loading && rows.length === 0"
					data-testid="mob-history-loading"
					class="bg-white rounded-xl border border-gray-200 p-8 flex flex-col items-center gap-2 text-gray-500"
				>
					<LoadingIndicator class="w-6 h-6 text-gray-700" />
					<span class="text-sm">{{ __("Loading check-in history...") }}</span>
				</div>

				<!-- Error State -->
				<div
					v-else-if="loadError"
					role="alert"
					data-testid="mob-history-error"
					class="bg-red-50 rounded-xl border border-red-200 p-4 flex flex-col items-center gap-3 text-center"
				>
					<FeatherIcon name="alert-circle" class="w-6 h-6 text-red-600" />
					<div class="text-sm font-semibold text-red-900">
						{{ __("Could not load check-in history") }}
					</div>
					<div class="text-xs text-red-700">{{ loadError }}</div>
					<Button
						variant="outline"
						data-testid="mob-history-retry-btn"
						class="min-h-[44px] px-4 border-red-300 text-red-700"
						@click="fetchHistory(1, false)"
					>
						{{ __("Retry") }}
					</Button>
				</div>

				<!-- Empty State -->
				<div
					v-else-if="groupedDays.length === 0"
					data-testid="mob-history-empty"
					class="bg-white rounded-xl border border-gray-200 p-8 flex flex-col items-center gap-2 text-center"
				>
					<FeatherIcon name="clock" class="w-7 h-7 text-gray-400" />
					<div class="text-sm font-semibold text-gray-800">
						{{ __("No check-ins found") }}
					</div>
					<div class="text-xs text-gray-500">
						{{ __("No check-in records found for this date range.") }}
					</div>
				</div>

				<!-- Grouped-by-Day Cards -->
				<div v-else data-testid="mob-history-list" class="flex flex-col gap-3">
					<div
						v-for="group in groupedDays"
						:key="group.date"
						:data-testid="`mob-history-day-${group.date}`"
						class="bg-white rounded-xl border border-gray-200 overflow-hidden"
					>
						<div
							class="px-3.5 py-2.5 bg-gray-50 border-b border-gray-200 flex items-center justify-between gap-2"
						>
							<div class="flex flex-col">
								<span class="text-sm font-bold text-gray-900">
									{{ formatDayHeader(group.date) }}
								</span>
								<span class="text-xs text-gray-500">
									{{ __("{0} check-in(s)", [group.items.length]) }}
								</span>
							</div>
							<div v-if="group.hasMissingPunch && hasCorrectionFeature" class="flex items-center gap-2">
								<Badge variant="subtle" theme="orange" :label="__('Missing punch')" size="sm" />
								<router-link
									:to="{ name: 'AttendanceCorrectionFormView', query: { date: group.date } }"
									v-slot="{ navigate }"
								>
									<button
										type="button"
										data-testid="mob-history-correct-btn"
										class="min-h-[44px] px-2.5 text-xs font-semibold text-blue-700 hover:underline flex items-center"
										@click="navigate"
									>
										{{ __("Correct") }}
									</button>
								</router-link>
							</div>
						</div>

						<div class="divide-y divide-gray-100">
							<div
								v-for="item in group.items"
								:key="item.name"
								class="px-3.5 py-3 flex items-center justify-between gap-3"
							>
								<div class="flex items-center gap-2.5 min-w-0">
									<Badge
										variant="subtle"
										:theme="item.log_type === 'IN' ? 'green' : 'blue'"
										:label="__(item.log_type, null, 'Employee Checkin')"
										size="md"
									/>
									<div class="flex flex-col min-w-0">
										<span class="text-sm font-semibold text-gray-900 font-mono">
											{{ dayjs(item.time).format("HH:mm:ss") }}
										</span>
										<span v-if="item.shift" class="text-xs text-gray-500 truncate">
											{{ item.shift }}
										</span>
									</div>
								</div>
								<div class="flex items-center gap-1.5 shrink-0">
									<Badge
										v-if="item.offshift"
										variant="outline"
										theme="gray"
										:label="__('Off-shift')"
										size="sm"
									/>
								</div>
							</div>
						</div>
					</div>

					<Button
						v-if="hasMore"
						variant="outline"
						data-testid="mob-history-load-more"
						class="min-h-[44px] w-full"
						:loading="loading"
						@click="fetchHistory(page + 1, true)"
					>
						{{ __("Load more") }}
					</Button>
				</div>
			</div>
		</ion-content>
	</ion-page>
</template>

<script setup>
import { computed, inject, onMounted, ref } from "vue"
import { useRouter } from "vue-router"
import { IonContent, IonHeader, IonPage } from "@ionic/vue"
import { Badge, FeatherIcon, frappeRequest, LoadingIndicator } from "frappe-ui"

import { getExtensionMethod, loadExtensions } from "@/data/extensions"

const __ = inject("$translate")
const dayjs = inject("$dayjs")
const router = useRouter()

const currentMonth = ref(dayjs().startOf("month"))
const fromDate = ref(currentMonth.value.startOf("month").format("YYYY-MM-DD"))
const toDate = ref(currentMonth.value.endOf("month").format("YYYY-MM-DD"))
const rangeError = ref("")
const loading = ref(false)
const loadError = ref("")
const rows = ref([])
const page = ref(1)
const hasMore = ref(false)

const historyMethod = computed(() =>
	getExtensionMethod("mobile_attendance", "checkin_history_method")
)
const hasCorrectionFeature = computed(() =>
	Boolean(getExtensionMethod("mobile_attendance", "correction_context_method"))
)

const groupedDays = computed(() => {
	const byDate = new Map()
	for (const row of rows.value) {
		const dateKey = dayjs(row.time).format("YYYY-MM-DD")
		if (!byDate.has(dateKey)) {
			byDate.set(dateKey, [])
		}
		byDate.get(dateKey).push(row)
	}
	const sortedEntries = Array.from(byDate.entries())
		.sort((a, b) => (a[0] < b[0] ? 1 : -1))
		.map(([date, items]) => [date, [...items].sort((a, b) => (a.time > b.time ? 1 : -1))])

	// Pair overnight cross-midnight punches (last IN of day D matched with first OUT of day D+1)
	const dayMap = new Map(sortedEntries)
	const oldestDate = sortedEntries.length ? sortedEntries[sortedEntries.length - 1][0] : null

	return sortedEntries.map(([date, sorted]) => {
		const nextDate = dayjs(date).add(1, "day").format("YYYY-MM-DD")
		const prevDate = dayjs(date).subtract(1, "day").format("YYYY-MM-DD")
		const nextItems = dayMap.get(nextDate) || []
		const prevItems = dayMap.get(prevDate) || []

		let effective = [...sorted]
		// If the day starts with an OUT that closes an overnight IN from the previous day, exclude it from this day's balance
		if (
			effective.length &&
			effective[0].log_type === "OUT" &&
			prevItems.length &&
			prevItems[prevItems.length - 1].log_type === "IN"
		) {
			effective = effective.slice(1)
		}
		// If the day ends with an IN that is closed by the first OUT on the next day, treat that IN as paired
		let overnightClosed = false
		if (
			effective.length &&
			effective[effective.length - 1].log_type === "IN" &&
			nextItems.length &&
			nextItems[0].log_type === "OUT"
		) {
			overnightClosed = true
			effective = effective.slice(0, -1)
		}

		const inCount = effective.filter((r) => r.log_type === "IN").length
		const outCount = effective.filter((r) => r.log_type === "OUT").length
		const isPaginationBoundary = hasMore.value && date === oldestDate
		const hasMissingPunch = isPaginationBoundary
			? false
			: effective.length === 0
				? !overnightClosed && !(sorted[0]?.log_type === "OUT" && prevItems[prevItems.length - 1]?.log_type === "IN")
				: inCount !== outCount || inCount === 0 || outCount === 0

		return {
			date,
			items: sorted,
			hasMissingPunch,
		}
	})
})

function formatDayHeader(dateStr) {
	return dayjs(dateStr).format("DD/MM/YYYY")
}

function goBack() {
	if (window.history.length > 1) {
		router.back()
	} else {
		router.push({ name: "Home" })
	}
}

function shiftMonth(delta) {
	currentMonth.value = currentMonth.value.add(delta, "month")
	fromDate.value = currentMonth.value.startOf("month").format("YYYY-MM-DD")
	toDate.value = currentMonth.value.endOf("month").format("YYYY-MM-DD")
	rangeError.value = ""
	fetchHistory(1, false)
}

function applyDateRange() {
	if (!fromDate.value || !toDate.value) return
	if (fromDate.value > toDate.value) {
		rangeError.value = __("From Date cannot be after To Date.")
		return
	}
	rangeError.value = ""
	currentMonth.value = dayjs(fromDate.value).startOf("month")
	fetchHistory(1, false)
}

let historyReqId = 0

async function fetchHistory(targetPage = 1, append = false) {
	if (!historyMethod.value) {
		loadError.value = __("Attendance history service is not configured.")
		return
	}
	if (fromDate.value > toDate.value) {
		rangeError.value = __("From Date cannot be after To Date.")
		return
	}

	const reqId = ++historyReqId
	loading.value = true
	loadError.value = ""
	try {
		const res = await frappeRequest({
			url: `/api/method/${historyMethod.value}`,
			params: {
				from_date: fromDate.value,
				to_date: toDate.value,
				page: targetPage,
				page_size: 30,
			},
		})
		if (reqId !== historyReqId) return
		const payload = res?.message ?? res ?? {}
		const incoming = Array.isArray(payload.rows) ? payload.rows : []
		rows.value = append ? [...rows.value, ...incoming] : incoming
		page.value = payload.page || targetPage
		hasMore.value = Boolean(payload.has_more)
	} catch (err) {
		if (reqId !== historyReqId) return
		if (!append) rows.value = []
		loadError.value = err?.messages?.[0] || err?.message || __("Request failed.")
	} finally {
		if (reqId === historyReqId) {
			loading.value = false
		}
	}
}

onMounted(async () => {
	await loadExtensions()
	await fetchHistory(1, false)
})
</script>
