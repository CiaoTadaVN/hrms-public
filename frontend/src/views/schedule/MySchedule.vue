<template>
	<ion-page>
		<ion-header class="ion-no-border bg-white border-b border-gray-200">
			<div class="w-full sm:max-w-xl sm:mx-auto px-3 py-2 flex items-center justify-between gap-2">
				<div class="flex items-center gap-1 min-w-0">
					<button
						type="button"
						data-testid="mob-schedule-back-btn"
						class="min-h-[44px] min-w-[44px] shrink-0 flex items-center justify-center rounded-lg text-gray-700 hover:bg-gray-100"
						:aria-label="__('Back')"
						@click="goBack"
					>
						<FeatherIcon name="chevron-left" class="w-5 h-5" />
					</button>
					<div class="inline-flex rounded-lg bg-gray-100 p-0.5 min-w-0" role="tablist">
						<button
							type="button"
							role="tab"
							aria-selected="true"
							data-testid="mob-schedule-tab-my"
							class="min-h-[44px] px-2.5 rounded-md bg-white text-gray-900 shadow-sm text-xs font-semibold whitespace-nowrap"
						>
							{{ __("My Schedule") }}
						</button>
						<router-link :to="{ name: 'BranchScheduleView' }" v-slot="{ navigate }">
							<button
								type="button"
								role="tab"
								aria-selected="false"
								data-testid="mob-schedule-branch-btn"
								class="min-h-[44px] px-2.5 rounded-md text-gray-600 hover:text-gray-900 text-xs font-semibold whitespace-nowrap"
								@click="navigate"
							>
								{{ __("Branch Schedule") }}
							</button>
						</router-link>
					</div>
				</div>
			</div>
		</ion-header>

		<ion-content>
			<div class="w-full sm:max-w-xl sm:mx-auto min-h-full bg-gray-50 p-3 sm:p-4 flex flex-col gap-4 pb-20">
				<div v-if="yesterdayMissingCheckout" role="alert" data-testid="mob-schedule-missing-checkout-banner" class="w-full rounded-xl border border-amber-300 bg-amber-50 p-3.5 flex flex-col gap-2">
					<div class="flex items-start gap-2">
						<FeatherIcon name="alert-triangle" class="w-5 h-5 text-amber-600 shrink-0 mt-0.5" />
						<div class="text-xs text-amber-900 leading-relaxed">
							<div class="font-bold">{{ __("Missing check-out yesterday") }}</div>
							<div v-if="yesterdayShift">
								{{ __("Shift {0} ({1} - {2}) is missing a check-out punch.", [yesterdayShift.shift_type, formatTime(yesterdayShift.start_time), formatTime(yesterdayShift.end_time)]) }}
							</div>
							<div v-else>{{ __("Tap to view yesterday's shift or submit an attendance correction.") }}</div>
						</div>
					</div>
					<div class="flex items-center gap-2">
						<Button variant="outline" data-testid="mob-schedule-jump-yesterday" class="min-h-[44px] text-xs border-amber-400 text-amber-900" @click="jumpToYesterday">
							{{ __("View Yesterday") }}
						</Button>
						<router-link :to="{ name: 'AttendanceCorrectionFormView', query: { date: yesterdayDate, shift_assignment: yesterdayShift?.name || undefined } }" v-slot="{ navigate }">
							<Button variant="solid" data-testid="mob-schedule-correct-yesterday" class="min-h-[44px] text-xs" @click="navigate">
								{{ __("Correct Attendance") }}
							</Button>
						</router-link>
					</div>
				</div>

				<div class="bg-white rounded-xl border border-gray-200 p-3 flex flex-col gap-3">
					<div class="flex items-center justify-between gap-1">
						<button type="button" data-testid="mob-schedule-prev-month" class="min-h-[44px] min-w-[44px] shrink-0 flex items-center justify-center rounded-lg border border-gray-200 text-gray-700" :aria-label="__('Previous Month')" @click="shiftMonth(-1)">
							<FeatherIcon name="chevron-left" class="w-5 h-5" />
						</button>
						<div class="flex items-center justify-center gap-1.5 min-w-0">
							<span data-testid="mob-schedule-month-label" class="text-[13px] sm:text-sm font-bold text-gray-900 whitespace-nowrap">{{ __("Month {0}", [currentMonth.format("MM/YYYY")]) }}</span>
							<button type="button" data-testid="mob-schedule-today-btn" class="min-h-[44px] px-2 sm:px-2.5 rounded-lg border border-gray-200 text-[11px] sm:text-xs font-semibold text-gray-700 hover:bg-gray-50 whitespace-nowrap shrink-0" @click="selectToday">
								{{ __("Today") }}
							</button>
						</div>
						<button type="button" data-testid="mob-schedule-next-month" class="min-h-[44px] min-w-[44px] shrink-0 flex items-center justify-center rounded-lg border border-gray-200 text-gray-700" :aria-label="__('Next Month')" @click="shiftMonth(1)">
							<FeatherIcon name="chevron-right" class="w-5 h-5" />
						</button>
					</div>

					<div class="grid grid-cols-7 gap-1 text-center text-[11px] font-semibold text-gray-500">
						<div v-for="wd in WEEKDAYS" :key="wd">{{ wd }}</div>
					</div>

					<div class="grid grid-cols-7 gap-1">
						<div v-for="blank in leadingBlanks" :key="`b-${blank}`" />
						<button
							v-for="cell in calendarDays"
							:key="cell.date"
							type="button"
							:data-testid="`mob-schedule-day-${cell.date}`"
							class="min-h-[46px] rounded-lg p-1 flex flex-col items-center justify-center gap-0.5 transition text-xs"
							:class="getDayCellClass(cell)"
							@click="selectedDate = cell.date"
						>
							<span class="font-bold leading-none">{{ cell.day }}</span>
							<span v-if="cell.shifts.length > 0" class="text-[10px] leading-none font-medium opacity-90">
								{{ __("{0} shift(s)", [cell.shifts.length]) }}
							</span>
						</button>
					</div>

					<div class="flex flex-wrap items-center gap-3 pt-2 border-t border-gray-100 text-[11px] text-gray-600">
						<span class="inline-flex items-center gap-1"><span class="w-3 h-3 rounded bg-green-800 inline-block"></span>{{ __("Worked") }}</span>
						<span class="inline-flex items-center gap-1"><span class="w-3 h-3 rounded bg-orange-100 border border-orange-300 inline-block"></span>{{ __("Needs review") }}</span>
						<span class="inline-flex items-center gap-1"><span class="w-3 h-3 rounded bg-purple-100 border border-purple-300 inline-block"></span>{{ __("On Leave") }}</span>
						<span class="inline-flex items-center gap-1"><span class="w-3 h-3 rounded border border-dashed border-gray-400 bg-gray-100 inline-block"></span>{{ __("Weekly Off") }}</span>
						<span class="inline-flex items-center gap-1"><span class="w-3 h-3 rounded bg-red-50 border border-red-200 inline-block"></span>{{ __("Holiday") }}</span>
					</div>
				</div>

				<div class="flex flex-col gap-2.5">
					<div class="flex items-center justify-between gap-2">
						<h2 class="text-sm font-bold text-gray-900">{{ __("Shifts on {0}", [dayjs(selectedDate).format("DD/MM/YYYY")]) }}</h2>
						<router-link :to="{ name: 'AttendanceCorrectionFormView', query: { date: selectedDate } }" v-slot="{ navigate }">
							<button type="button" data-testid="mob-schedule-correct-day" class="min-h-[44px] px-2 text-xs font-semibold text-blue-700 hover:underline" @click="navigate">
								{{ __("Correct Attendance") }}
							</button>
						</router-link>
					</div>

					<div v-if="loading" class="bg-white rounded-xl border border-gray-200 p-6 flex items-center justify-center gap-2 text-gray-600">
						<LoadingIndicator class="w-5 h-5" />
						<span class="text-sm">{{ __("Loading...") }}</span>
					</div>

					<div v-else-if="loadError" role="alert" data-testid="mob-schedule-error" class="bg-red-50 rounded-xl border border-red-200 p-4 flex flex-col items-center gap-2 text-center">
						<span class="text-xs text-red-800 font-medium">{{ loadError }}</span>
						<Button variant="outline" class="min-h-[44px]" @click="loadAll">{{ __("Retry") }}</Button>
					</div>

					<div v-else-if="selectedDayShifts.length === 0" data-testid="mob-schedule-empty-day" class="bg-white rounded-xl border border-gray-200 p-6 text-center text-xs text-gray-500">
						{{ __("No shifts scheduled for this date.") }}
					</div>

					<button
						v-for="shift in selectedDayShifts"
						:key="shift.name"
						type="button"
						data-testid="mob-schedule-shift-card"
						class="min-h-[56px] w-full bg-white rounded-xl border border-gray-200 p-3.5 flex items-center justify-between gap-3 text-left hover:border-gray-400 active:scale-[0.99] transition"
						@click="openShiftSheet(shift)"
					>
						<div class="flex flex-col gap-1 min-w-0">
							<div class="flex items-center gap-2 min-w-0">
								<span class="text-sm font-bold text-gray-900 truncate">{{ shift.shift_type }}</span>
								<span
									v-if="shiftPunchMap[shift.name]?.statusLabel"
									data-testid="mob-schedule-shift-status"
									class="inline-flex items-center px-1.5 py-0.5 rounded text-[11px] font-semibold shrink-0"
									:class="shiftPunchMap[shift.name]?.isComplete ? 'bg-green-100 text-green-800' : 'bg-amber-100 text-amber-800'"
								>
									{{ shiftPunchMap[shift.name]?.statusLabel }}
								</span>
							</div>
							<span class="text-xs text-gray-500 font-mono">{{ formatTime(shift.start_time) }} - {{ formatTime(shift.end_time) }}</span>
							<div v-if="shift.shift_location || shift.branch" class="flex flex-wrap items-center gap-1.5 text-[11px] text-gray-600">
								<span v-if="shift.shift_location">{{ shift.shift_location }}</span>
								<span v-if="shift.shift_location && shift.branch">&middot;</span>
								<span v-if="shift.branch">{{ shift.branch }}</span>
								<span v-if="shift.is_support" class="px-1.5 py-0.5 rounded bg-blue-100 text-blue-800 text-[10px] font-semibold">
									{{ __("Support") }}
								</span>
							</div>
							<span v-if="shiftPunchMap[shift.name]?.showPunches" data-testid="mob-schedule-shift-punches" class="text-[11px] text-gray-600 font-mono">
								{{ __("Shift check-in") }}: {{ shiftPunchMap[shift.name]?.inTime || "--:--" }} &middot; {{ __("Shift check-out") }}: {{ shiftPunchMap[shift.name]?.outTime || "--:--" }}
							</span>
						</div>
						<div class="flex items-center gap-1.5 text-xs font-semibold text-gray-600 shrink-0">
							<span>{{ __("Request") }}</span>
							<FeatherIcon name="chevron-right" class="w-4 h-4" />
						</div>
					</button>
				</div>
			</div>

			<ShiftRequestSheet v-model="sheetOpen" :date="selectedDate" :shift="activeShift" @submitted="loadAll" />
		</ion-content>
	</ion-page>
</template>

<script setup>
import { computed, inject, onMounted, ref, watch } from "vue"
import { useRouter } from "vue-router"
import { IonContent, IonHeader, IonPage, onIonViewWillEnter, onIonViewWillLeave } from "@ionic/vue"
import { FeatherIcon, frappeRequest, LoadingIndicator } from "frappe-ui"
import ShiftRequestSheet from "@/components/ShiftRequestSheet.vue"
import { getExtensionMethod, loadExtensions } from "@/data/extensions"

const __ = inject("$translate")
const dayjs = inject("$dayjs")
const employee = inject("$employee")
const router = useRouter()

const todayStr = dayjs().format("YYYY-MM-DD")
const yesterdayDate = dayjs().subtract(1, "day").format("YYYY-MM-DD")

const currentMonth = ref(dayjs().startOf("month"))
const selectedDate = ref(todayStr)
const shifts = ref([])
const yesterdayShifts = ref([])
const calendarEvents = ref({})
const publicHolidayDates = ref(new Set())
const yesterdayMissingCheckout = ref(false)
const yesterdayMissingShiftType = ref("")
const selectedDayCheckins = ref([])
let dayCheckinReqId = 0
let shiftsReqId = 0

function normalizeHm(t) {
	const parts = String(t || "").split(":")
	if (parts.length < 2) return null
	return `${parts[0].padStart(2, "0")}:${parts[1].padStart(2, "0")}`
}

const shiftPunchMap = computed(() => {
	const map = {}
	const isFuture = selectedDate.value > todayStr
	const dayShifts = selectedDayShifts.value || []
	if (isFuture || dayShifts.length === 0) return map

	const windows = dayShifts
		.map((shift) => {
			const startHm = normalizeHm(shift?.start_time)
			const endHm = normalizeHm(shift?.end_time)
			if (!startHm || !endHm) return null
			const startDt = dayjs(`${selectedDate.value} ${startHm}`)
			let endDt = dayjs(`${selectedDate.value} ${endHm}`)
			if (!endDt.isAfter(startDt)) endDt = endDt.add(1, "day")
			return {
				shift,
				startDt,
				endDt,
				winStart: startDt.subtract(3, "hour"),
				winEnd: endDt.add(4, "hour"),
			}
		})
		.filter(Boolean)
		.sort((a, b) => a.startDt.valueOf() - b.startDt.valueOf())

	// Clamp adjacent windows at midpoints on multi-shift days so unlinked punches don't bleed across shifts.
	for (let i = 0; i < windows.length - 1; i++) {
		const curr = windows[i]
		const next = windows[i + 1]
		const midMs = Math.floor((curr.endDt.valueOf() + next.startDt.valueOf()) / 2)
		const mid = dayjs(midMs)
		if (curr.winEnd.isAfter(mid)) curr.winEnd = mid
		if (next.winStart.isBefore(mid)) next.winStart = mid
	}

	for (const w of windows) {
		const matched = selectedDayCheckins.value.filter((row) => {
			if (row.shift && w.shift.shift_type && row.shift !== w.shift.shift_type) return false
			const t = dayjs(row.time)
			return t.isValid() && !t.isBefore(w.winStart) && !t.isAfter(w.winEnd)
		})
		const inRow = matched.find((r) => r.log_type === "IN")
		const outRow = [...matched].reverse().find((r) => r.log_type === "OUT")
		const inTime = inRow ? dayjs(inRow.time).format("HH:mm") : ""
		const outTime = outRow ? dayjs(outRow.time).format("HH:mm") : ""
		const isComplete = Boolean(inRow && outRow)
		const shiftEnded = selectedDate.value < todayStr || dayjs().isAfter(w.endDt)
		const statusLabel = isComplete
			? __("Complete")
			: shiftEnded || inRow || outRow
				? __("Needs review")
				: ""
		map[w.shift.name] = {
			showPunches: Boolean(inRow || outRow || shiftEnded),
			inTime,
			outTime,
			isComplete,
			statusLabel,
		}
	}
	return map
})

async function loadSelectedDayCheckins() {
	const historyMethod = getExtensionMethod("mobile_attendance", "checkin_history_method")
	if (!historyMethod || !selectedDate.value || selectedDate.value > todayStr) {
		selectedDayCheckins.value = []
		return
	}
	const reqId = ++dayCheckinReqId
	const hasEarlyShift = (selectedDayShifts.value || []).some((s) => {
		const hm = normalizeHm(s?.start_time)
		return hm && hm < "03:00"
	})
	const fromDate = hasEarlyShift
		? dayjs(selectedDate.value).subtract(1, "day").format("YYYY-MM-DD")
		: selectedDate.value
	const nextDate = dayjs(selectedDate.value).add(1, "day").format("YYYY-MM-DD")
	try {
		const res = await frappeRequest({
			url: `/api/method/${historyMethod}`,
			params: { from_date: fromDate, to_date: nextDate, page: 1, page_size: 80 },
		})
		if (reqId !== dayCheckinReqId) return
		const rows = (res?.message ?? res ?? {}).rows || []
		selectedDayCheckins.value = [...rows].sort((a, b) => (String(a.time || "") > String(b.time || "") ? 1 : -1))
	} catch {
		if (reqId === dayCheckinReqId) selectedDayCheckins.value = []
	}
}
const loading = ref(false)
const loadError = ref("")
const sheetOpen = ref(false)
const activeShift = ref(null)

const WEEKDAYS = computed(() => [__("Mon"), __("Tue"), __("Wed"), __("Thu"), __("Fri"), __("Sat"), __("Sun")])
const leadingBlanks = computed(() => {
	const jsDay = currentMonth.value.day()
	return jsDay === 0 ? 6 : jsDay - 1
})

const calendarDays = computed(() => {
	const total = currentMonth.value.daysInMonth()
	const list = []
	for (let day = 1; day <= total; day += 1) {
		const date = currentMonth.value.date(day).format("YYYY-MM-DD")
		const ev = calendarEvents.value[date] || ""
		const isPublicHoliday = publicHolidayDates.value.has(date)
		list.push({
			day,
			date,
			shifts: shiftsForDate(date),
			event: ev,
			isWorked: ["Present", "Work From Home", "Half Day"].includes(ev),
			isPublicHoliday,
			isWeeklyOff: ev === "Holiday" && !isPublicHoliday,
		})
	}
	return list
})

const selectedDayShifts = computed(() => shiftsForDate(selectedDate.value))
const yesterdayShift = computed(() => {
	const yShifts = shiftsForDate(yesterdayDate, yesterdayShifts.value)
	if (!yShifts.length) return null
	if (yesterdayMissingShiftType.value) {
		const matched = yShifts.find((s) => s.shift_type === yesterdayMissingShiftType.value)
		if (matched) return matched
	}
	return yShifts[0]
})

const shiftsForDate = (dateStr, source = shifts.value) =>
	source.filter((s) => s.start_date <= dateStr && (!s.end_date || s.end_date >= dateStr))
const formatTime = (t) => String(t || "").split(":").slice(0, 2).join(":")
const goBack = () => (window.history.length > 1 ? router.back() : router.push({ name: "Home" }))
const shiftMonth = (delta) => (currentMonth.value = currentMonth.value.add(delta, "month"))

function selectToday() {
	currentMonth.value = dayjs().startOf("month")
	selectedDate.value = todayStr
}

function jumpToYesterday() {
	currentMonth.value = dayjs(yesterdayDate).startOf("month")
	selectedDate.value = yesterdayDate
}

function openShiftSheet(shift) {
	activeShift.value = shift
	sheetOpen.value = true
}

function getDayCellClass(cell) {
	const ring = cell.date === selectedDate.value ? "ring-2 ring-gray-900 ring-offset-1" : ""
	if (cell.isWorked) return `bg-green-800 text-white ${ring}`
	if (cell.event === "Absent") return `bg-orange-100 text-orange-900 border border-orange-300 ${ring}`
	if (cell.isWeeklyOff) return `border border-dashed border-gray-300 bg-gray-100 text-gray-500 ${ring}`
	if (cell.event === "On Leave") return `bg-purple-100 text-purple-900 border border-purple-200 ${ring}`
	if (cell.isPublicHoliday) return `bg-red-50 text-red-800 border border-red-200 ${ring}`
	if (cell.date === todayStr) return `bg-amber-50 text-amber-900 border border-amber-300 ${ring}`
	return `bg-white text-gray-800 border border-gray-200 ${ring}`
}

async function loadCalendarEvents() {
	if (!employee.data?.name) return
	const res = await frappeRequest({
		url: "/api/method/hrms.api.get_attendance_calendar_events",
		params: {
			employee: employee.data.name,
			from_date: currentMonth.value.startOf("month").format("YYYY-MM-DD"),
			to_date: currentMonth.value.endOf("month").format("YYYY-MM-DD"),
		},
	})
	calendarEvents.value = res?.message ?? res ?? {}
}

async function checkYesterdayMissingCheckout() {
	const historyMethod = getExtensionMethod("mobile_attendance", "checkin_history_method")
	if (!historyMethod) return
	try {
		const res = await frappeRequest({
			url: `/api/method/${historyMethod}`,
			params: { from_date: yesterdayDate, to_date: todayStr, page: 1, page_size: 60 },
		})
		const rows = [...((res?.message ?? res ?? {}).rows || [])].sort((a, b) =>
			String(a.time || "") > String(b.time || "") ? 1 : -1
		)
		let openYesterdayIn = false
		let hasMissing = false
		for (const row of rows) {
			const rowDate = dayjs(row.time).format("YYYY-MM-DD")
			if (rowDate === yesterdayDate) {
				if (row.log_type === "IN") {
					if (openYesterdayIn) hasMissing = true
					openYesterdayIn = true
				} else if (row.log_type === "OUT") {
					openYesterdayIn = false
				}
			} else if (rowDate === todayStr && openYesterdayIn) {
				if (row.log_type === "OUT") {
					// Overnight shift checked out on today before the next check-in.
					openYesterdayIn = false
				} else if (row.log_type === "IN") {
					hasMissing = true
					openYesterdayIn = false
				}
			}
		}
		let missingShift = ""
		if (openYesterdayIn) {
			// If an overnight shift from yesterday is still within its shift_actual_end, don't flag yet.
			const lastYestIn = [...rows]
				.reverse()
				.find((r) => dayjs(r.time).format("YYYY-MM-DD") === yesterdayDate && r.log_type === "IN")
			const stillActiveShift =
				lastYestIn?.shift_actual_end && dayjs().isBefore(dayjs(lastYestIn.shift_actual_end))
			if (!stillActiveShift) {
				hasMissing = true
				missingShift = lastYestIn?.shift || ""
			}
		}
		yesterdayMissingCheckout.value = hasMissing
		yesterdayMissingShiftType.value = hasMissing ? missingShift : ""
	} catch {
		yesterdayMissingCheckout.value = false
		yesterdayMissingShiftType.value = ""
	}
}

function getMonthShiftRange(monthVal = currentMonth.value) {
	return {
		fromDate: monthVal.startOf("month").subtract(1, "day").format("YYYY-MM-DD"),
		toDate: monthVal.endOf("month").add(1, "day").format("YYYY-MM-DD"),
	}
}

async function loadShifts(fromDate, toDate) {
	if (!employee.data?.name) return []
	const myShiftsMethod = getExtensionMethod("mobile_attendance", "my_shifts_method")
	if (myShiftsMethod) {
		const range = fromDate && toDate ? { fromDate, toDate } : getMonthShiftRange()
		const res = await frappeRequest({
			url: `/api/method/${myShiftsMethod}`,
			params: { from_date: range.fromDate, to_date: range.toDate },
		})
		return res?.message ?? res ?? []
	}
	const res = await frappeRequest({ url: "/api/method/hrms.api.get_shifts", params: { employee: employee.data.name } })
	return res?.message ?? res ?? []
}

async function loadAll() {
	if (!employee.data?.name) return
	loading.value = true
	loadError.value = ""
	const { fromDate, toDate } = getMonthShiftRange()
	const coversYesterday = yesterdayDate >= fromDate && yesterdayDate <= toDate
	const reqId = ++shiftsReqId
	try {
		const [loadedShifts, holidaysRes, , , fetchedYesterdayShifts] = await Promise.all([
			loadShifts(fromDate, toDate),
			frappeRequest({ url: "/api/method/hrms.api.get_holidays_for_employee", params: { employee: employee.data.name } }),
			loadCalendarEvents(),
			checkYesterdayMissingCheckout(),
			coversYesterday ? Promise.resolve(null) : loadShifts(yesterdayDate, yesterdayDate).catch(() => null),
		])
		if (reqId === shiftsReqId) {
			shifts.value = loadedShifts
		}
		if (coversYesterday) {
			yesterdayShifts.value = shiftsForDate(yesterdayDate, loadedShifts)
		} else if (Array.isArray(fetchedYesterdayShifts)) {
			yesterdayShifts.value = shiftsForDate(yesterdayDate, fetchedYesterdayShifts)
		}
		publicHolidayDates.value = new Set((holidaysRes?.message ?? holidaysRes ?? []).map((h) => h.holiday_date))
		await loadSelectedDayCheckins()
	} catch (err) {
		if (reqId === shiftsReqId) loadError.value = err?.messages?.[0] || err?.message || __("Request failed.")
	} finally {
		if (reqId === shiftsReqId) loading.value = false
	}
}

let hasMounted = false
watch(currentMonth, (month) => {
	// Only the shown month is loaded, so the day panel must show a day of that month.
	if (!dayjs(selectedDate.value).isSame(month, "month")) {
		selectedDate.value = dayjs(todayStr).isSame(month, "month")
			? todayStr
			: month.startOf("month").format("YYYY-MM-DD")
	}
	loadCalendarEvents().catch(() => {})
	const { fromDate, toDate } = getMonthShiftRange()
	const coversYesterday = yesterdayDate >= fromDate && yesterdayDate <= toDate
	const reqId = ++shiftsReqId
	shifts.value = []
	loading.value = true
	loadError.value = ""
	loadShifts(fromDate, toDate)
		.then((rows) => {
			if (coversYesterday) yesterdayShifts.value = shiftsForDate(yesterdayDate, rows)
			if (reqId !== shiftsReqId) return
			shifts.value = rows
			loadSelectedDayCheckins()
		})
		.catch((err) => {
			if (reqId === shiftsReqId) {
				loadError.value = err?.messages?.[0] || err?.message || __("Request failed.")
			}
		})
		.finally(() => {
			if (reqId === shiftsReqId) loading.value = false
		})
})
watch(selectedDate, () => loadSelectedDayCheckins().catch(() => {}))
onMounted(async () => {
	await loadExtensions()
	await loadAll()
	hasMounted = true
})
// The sheet is mounted on the body, so it does not hide together with this page.
onIonViewWillLeave(() => (sheetOpen.value = false))

onIonViewWillEnter(() => {
	if (hasMounted) loadAll()
})
</script>
