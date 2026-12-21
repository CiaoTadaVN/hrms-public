<template>
	<div v-if="shiftsMethod" class="flex flex-col gap-2 w-full" data-testid="mob-home-today-shift">
		<div class="text-lg font-medium text-gray-900">{{ __("Today's Shift") }}</div>

		<div v-if="loading || !employee.data?.name" class="bg-white rounded-lg border p-4 flex items-center justify-center gap-2 text-gray-600">
			<LoadingIndicator class="w-4 h-4" />
			<span class="text-xs">{{ __("Loading...") }}</span>
		</div>

		<div
			v-else-if="loadError"
			role="alert"
			data-testid="mob-home-today-shift-error"
			class="bg-red-50 rounded-lg border border-red-200 p-3 flex items-center justify-between gap-2"
		>
			<span class="text-xs text-red-800 font-medium">{{ loadError }}</span>
			<Button variant="outline" size="sm" data-testid="mob-home-today-shift-retry" @click="loadShifts">
				{{ __("Retry") }}
			</Button>
		</div>

		<router-link
			v-else
			:to="{ name: 'MyScheduleView' }"
			class="bg-white rounded-lg border border-gray-200 flex flex-col divide-y hover:border-gray-400 transition"
		>
			<div
				v-if="todayShifts.length === 0"
				data-testid="mob-home-today-shift-empty"
				class="p-4 flex items-center justify-between gap-2 text-sm text-gray-600"
			>
				<span>{{ __("You have no shift today") }}</span>
				<FeatherIcon name="chevron-right" class="h-5 w-5 text-gray-500 shrink-0" />
			</div>
			<div
				v-for="shift in todayShifts"
				:key="shift.name"
				data-testid="mob-home-today-shift-item"
				class="p-4 flex items-center justify-between gap-3"
			>
				<div class="flex flex-col gap-1 min-w-0">
					<span class="text-sm font-bold text-gray-900 truncate">{{ shift.shift_type }}</span>
					<span class="text-xs text-gray-500 font-mono">{{ formatTime(shift.start_time) }} - {{ formatTime(shift.end_time) }}</span>
					<div v-if="shift.shift_location || shift.branch" class="flex flex-wrap items-center gap-1.5 text-[11px] text-gray-600">
						<span v-if="shift.shift_location">{{ shift.shift_location }}</span>
						<span v-if="shift.shift_location && shift.branch">&middot;</span>
						<span v-if="shift.branch">{{ shift.branch }}</span>
						<span v-if="shift.is_support" class="px-1.5 py-0.5 rounded bg-blue-100 text-blue-800 text-[10px] font-semibold">
							{{ __("Support") }}
						</span>
					</div>
				</div>
				<FeatherIcon name="chevron-right" class="h-5 w-5 text-gray-500 shrink-0" />
			</div>
		</router-link>
	</div>
</template>

<script setup>
import { computed, inject, onBeforeUnmount, onMounted, ref, watch } from "vue"
import { useRoute } from "vue-router"
import { FeatherIcon, frappeRequest, LoadingIndicator } from "frappe-ui"

import { getExtensionMethod } from "@/data/extensions"

const __ = inject("$translate")
const dayjs = inject("$dayjs")
const employee = inject("$employee")
const route = useRoute()

const shiftsMethod = computed(() => getExtensionMethod("mobile_attendance", "my_shifts_method"))
const rows = ref([])
// The app can stay open for days, so the current time is kept up to date instead of read once.
const now = ref(dayjs())
const loading = ref(false)
const loadError = ref("")
let requestId = 0
let hasLoaded = false
// Day of the shifts on screen; empty when the last load of that day failed.
let loadedDay = ""
let loadedEmployee = ""
let clock = null

const formatTime = (t) => String(t || "").split(":").slice(0, 2).join(":")

const covers = (shift, date) => shift.start_date <= date && (!shift.end_date || shift.end_date >= date)

// A night shift that began yesterday is still today's shift until its end time has passed.
function isNightShiftStillRunning(shift, today, yesterday) {
	if (!covers(shift, yesterday)) return false
	const start = formatTime(shift.start_time)
	const end = formatTime(shift.end_time)
	if (!start || !end || end > start) return false
	return now.value.isBefore(dayjs(`${today} ${end}`))
}

const todayShifts = computed(() => {
	const today = now.value.format("YYYY-MM-DD")
	const yesterday = now.value.subtract(1, "day").format("YYYY-MM-DD")
	return rows.value
		.map((shift) => ({
			...shift,
			carriedOver: !covers(shift, today) && isNightShiftStillRunning(shift, today, yesterday),
		}))
		.filter((shift) => covers(shift, today) || shift.carriedOver)
		.sort(
			(a, b) =>
				Number(b.carriedOver) - Number(a.carriedOver) ||
				formatTime(a.start_time).localeCompare(formatTime(b.start_time))
		)
})

async function loadShifts() {
	if (!shiftsMethod.value || !employee.data?.name) return
	const currentRequest = ++requestId
	now.value = dayjs()
	const day = now.value.format("YYYY-MM-DD")
	// A reload on the same day runs behind the shifts already shown, and keeps them when the phone is offline.
	const keepShown = loadedDay === day && loadedEmployee === employee.data.name
	loading.value = !keepShown
	loadError.value = ""
	try {
		const res = await frappeRequest({
			url: `/api/method/${shiftsMethod.value}`,
			params: {
				from_date: now.value.subtract(1, "day").format("YYYY-MM-DD"),
				to_date: day,
			},
		})
		if (currentRequest !== requestId) return
		const list = res?.message ?? res ?? []
		rows.value = Array.isArray(list) ? list : []
		loadedDay = day
		loadedEmployee = employee.data?.name
	} catch (err) {
		if (currentRequest !== requestId || keepShown) return
		rows.value = []
		loadedDay = ""
		loadError.value = err?.messages?.[0] || err?.message || __("Request failed.")
	} finally {
		if (currentRequest === requestId) {
			loading.value = false
			hasLoaded = true
		}
	}
}

function refresh() {
	if (hasLoaded) loadShifts()
}

// A phone resumes the app from the background without entering the page again.
function refreshWhenVisible() {
	if (document.visibilityState === "visible") refresh()
}

// A screen that stays on passes midnight, and the end of a night shift, without any event.
// A failed load is tried again here too.
function tick() {
	if (!loadError.value && dayjs().isSame(now.value, "day")) now.value = dayjs()
	else refresh()
}

onMounted(() => {
	document.addEventListener("visibilitychange", refreshWhenVisible)
	clock = setInterval(tick, 60 * 1000)
})
onBeforeUnmount(() => {
	document.removeEventListener("visibilitychange", refreshWhenVisible)
	clearInterval(clock)
})

// Home stays mounted behind the other pages, so returning to it does not mount this card again.
watch(
	() => route.path,
	(path) => path === "/home" && refresh()
)
watch([shiftsMethod, () => employee.data?.name], loadShifts, { immediate: true })
</script>
