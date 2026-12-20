<template>
	<div data-testid="mob-checkin-panel" class="flex flex-col bg-white rounded w-full py-6 px-4 border-none">
		<h2 class="text-lg font-bold text-gray-900">
			{{ __("Hey, {0} 👋", [employee?.data?.first_name]) }}
		</h2>

		<template v-if="settings.data?.allow_employee_checkin_from_mobile_app">
			<div v-if="lastLog?.time" class="font-medium text-sm text-gray-500 mt-1.5 flex flex-wrap items-center">
				<span>{{ __("Last {0} was at {1}", [__(lastLogType), formatTimestamp(lastLog.time)]) }}</span>
				<span class="whitespace-pre"> &middot; </span>
				<router-link :to="{ name: historyRouteName }" v-slot="{ navigate }">
					<button
						type="button"
						data-testid="mob-checkin-history-link"
						class="underline min-h-[44px] inline-flex items-center text-gray-700"
						@click="navigate"
					>
						{{ __("View List", null, "Employee Checkin") }}
					</button>
				</router-link>
			</div>
			<div
				v-if="hasStaleUnclosedIn"
				role="alert"
				data-testid="mob-stale-checkin-warning"
				class="mt-3 rounded-lg border border-amber-200 bg-amber-50 p-3 flex flex-col gap-1.5"
			>
				<span class="text-xs font-medium text-amber-900">
					{{ __("You forgot to check out on {0}. Submit an attendance correction if needed.", [dayjs(lastLog.time).format("DD/MM")]) }}
				</span>
				<router-link
					:to="{ name: 'AttendanceCorrectionFormView', query: { date: dayjs(lastLog.time).format('YYYY-MM-DD') } }"
					v-slot="{ navigate }"
				>
					<button
						type="button"
						class="self-start text-xs font-semibold text-amber-900 underline min-h-[36px]"
						@click="navigate"
					>
						{{ __("Submit Attendance Correction") }}
					</button>
				</router-link>
			</div>
			<Button
				id="open-checkin-modal"
				data-testid="mob-checkin-open-btn"
				variant="solid"
				class="mt-3 mb-1 drop-shadow-sm min-h-[44px] py-3 text-base"
				@click="openCheckinModal"
			>
				<template #prefix>
					<FeatherIcon :name="nextAction.action === 'IN' ? 'arrow-right-circle' : 'arrow-left-circle'" class="w-4" />
				</template>
				{{ nextAction.label }}
			</Button>
		</template>

		<div v-else class="font-medium text-sm text-gray-500 mt-1.5">
			{{ dayjs().format("ddd, D MMMM, YYYY") }}
		</div>
	</div>

	<ion-modal
		v-if="settings.data?.allow_employee_checkin_from_mobile_app"
		ref="modal"
		:is-open="isModalOpen"
		:initial-breakpoint="1"
		:breakpoints="[0, 1]"
		@didDismiss="handleModalDismiss"
	>
		<div class="ion-content-scroll-host max-h-[85vh] overflow-y-auto w-full">
			<div data-testid="mob-checkin-modal" class="w-full flex flex-col items-center justify-start gap-3 p-4 pb-8">
			<div class="flex flex-col gap-1.5 mt-2 items-center justify-center">
				<div class="font-bold text-xl">{{ dayjs(checkinTimestamp).format("HH:mm:ss") }}</div>
				<div class="font-medium text-gray-500 text-sm">{{ dayjs().format("DD/MM/YYYY") }}</div>
			</div>

			<template v-if="settings.data?.allow_geolocation_tracking">
				<span v-if="locationStatus" data-testid="mob-checkin-location-status" class="font-medium text-gray-600 text-sm text-center">
					{{ locationStatus }}
				</span>

				<div
					v-if="showGpsError"
					role="alert"
					data-testid="mob-checkin-location-error"
					class="w-full rounded-lg border border-red-200 bg-red-50 p-3 flex flex-col items-center gap-2 text-center"
				>
					<span class="text-xs text-red-700 leading-relaxed">{{ locationError }}</span>
					<Button variant="outline" data-testid="mob-checkin-retry-gps" class="min-h-[44px] px-4 border-red-300 text-red-700" @click="fetchLocation">
						{{ __("Retry") }}
					</Button>
				</div>

				<div v-if="hasValidLocation" class="rounded border-4 translate-z-0 block overflow-hidden w-full h-170">
					<iframe
						width="100%"
						height="170"
						frameborder="0"
						scrolling="no"
						marginheight="0"
						marginwidth="0"
						style="border: 0"
						:src="`https://maps.google.com/maps?q=${latitude},${longitude}&hl=en&z=15&amp;output=embed`"
					></iframe>
				</div>
				<div v-else class="w-full h-[170px] rounded border border-dashed border-gray-300 bg-gray-50 flex items-center justify-center text-xs text-gray-500 px-4 text-center">
					{{ __("Waiting for GPS coordinates...") }}
				</div>
			</template>

			<div
				v-if="submitError"
				role="alert"
				data-testid="mob-checkin-submit-error"
				class="w-full rounded-lg border border-red-200 bg-red-50 px-3 py-2.5 text-xs font-medium text-red-700 text-center leading-relaxed"
			>
				{{ submitError }}
			</div>

			<Button
				:loading="checkins.insert.loading"
				:disabled="isConfirmDisabled"
				variant="solid"
				data-testid="mob-checkin-confirm-btn"
				class="w-full min-h-[44px] py-3 text-sm shrink-0 disabled:opacity-50"
				@click="submitLog(nextAction.action)"
			>
				{{ __("Confirm {0}", [nextAction.label]) }}
			</Button>
			</div>
		</div>
	</ion-modal>
</template>

<script setup>
import { createResource, createListResource, toast, FeatherIcon } from "frappe-ui"
import { computed, inject, ref, onMounted, onBeforeUnmount } from "vue"
import { IonModal } from "@ionic/vue"

import { formatTimestamp } from "@/utils/formatters"
import { getExtensionMethod } from "@/data/extensions"

const DOCTYPE = "Employee Checkin"
const GPS_TIMEOUT_MS = 10000
const GPS_PROMPT_TIMEOUT_MS = 30000

const props = defineProps({
	deviceUnregistered: { type: Boolean, default: false },
})
const emit = defineEmits(["require-device-registration"])

const socket = inject("$socket")
const employee = inject("$employee")
const dayjs = inject("$dayjs")
const __ = inject("$translate")

const isModalOpen = ref(false)
const checkinTimestamp = ref(null)
const latitude = ref(0)
const longitude = ref(0)
const locationStatus = ref("")
const locationError = ref("")
const locationState = ref("idle")
const locationTimedOut = ref(false)
const submitError = ref("")
let activeRequestId = 0
let gpsTimer = null

const settings = createResource({ url: "hrms.api.get_hr_settings", auto: true })
const checkins = createListResource({
	doctype: DOCTYPE,
	fields: ["name", "employee", "employee_name", "log_type", "time", "device_id", "shift_actual_end"],
	filters: { employee: employee.data.name },
	orderBy: "time desc",
})
checkins.reload()

const historyRouteName = computed(() =>
	getExtensionMethod("mobile_attendance", "checkin_history_method")
		? "AttendanceHistoryView"
		: "EmployeeCheckinListView"
)
const lastLog = computed(() => (checkins.list.loading || !checkins.data ? {} : checkins.data[0]))
const hasStaleUnclosedIn = computed(() => {
	const log = lastLog.value
	if (!log || log.log_type !== "IN" || !log.time) return false
	if (dayjs(log.time).isToday()) return false
	if (log.shift_actual_end && dayjs().isBefore(dayjs(log.shift_actual_end))) return false
	return true
})
const lastLogType = computed(() => (lastLog?.value?.log_type === "IN" ? "check-in" : "check-out"))
const nextAction = computed(() =>
	lastLog?.value?.log_type === "IN" && !hasStaleUnclosedIn.value
		? { action: "OUT", label: __("Check Out") }
		: { action: "IN", label: __("Check In") }
)
const hasValidLocation = computed(
	() =>
		locationState.value === "ok" &&
		Number.isFinite(latitude.value) &&
		Number.isFinite(longitude.value) &&
		!(latitude.value === 0 && longitude.value === 0)
)
const showGpsError = computed(
	() => locationState.value === "failed" || (locationState.value === "pending" && locationTimedOut.value)
)
const isConfirmDisabled = computed(
	() => checkins.insert.loading || (Boolean(settings.data?.allow_geolocation_tracking) && !hasValidLocation.value)
)

const GPS_ERRORS = {
	1: "Could not get your location. Allow this browser to use Location (lock icon next to the address > Location > Allow), then try again.",
	2: "Could not get your location. Turn on Location (GPS) on your device, then try again.",
	3: "Could not get your location. Locating is taking too long, please try again.",
}

function clearGpsTimer() {
	if (gpsTimer) {
		clearTimeout(gpsTimer)
		gpsTimer = null
	}
}

function resetLocationState() {
	clearGpsTimer()
	activeRequestId += 1
	latitude.value = 0
	longitude.value = 0
	locationStatus.value = ""
	locationError.value = ""
	locationState.value = "idle"
	locationTimedOut.value = false
}

function armGpsTimer(requestId, ms = GPS_TIMEOUT_MS) {
	clearGpsTimer()
	gpsTimer = setTimeout(() => {
		gpsTimer = null
		if (requestId !== activeRequestId || locationState.value !== "pending") return
		locationTimedOut.value = true
		locationError.value = __(GPS_ERRORS[3])
	}, ms)
}

function armGpsTimerAfterPrompt(requestId) {
	const permissions = navigator.permissions
	if (!permissions || typeof permissions.query !== "function") return armGpsTimer(requestId)
	try {
		permissions
			.query({ name: "geolocation" })
			.then((status) => {
				if (requestId !== activeRequestId || locationState.value !== "pending") return
				if (status.state !== "prompt") return armGpsTimer(requestId)
				armGpsTimer(requestId, GPS_PROMPT_TIMEOUT_MS)
				status.onchange = () => {
					status.onchange = null
					if (requestId === activeRequestId && locationState.value === "pending") armGpsTimer(requestId)
				}
			})
			.catch(() => {
				if (requestId === activeRequestId && locationState.value === "pending") armGpsTimer(requestId)
			})
	} catch {
		armGpsTimer(requestId)
	}
}

function handleLocationSuccess(requestId, position) {
	if (requestId !== activeRequestId) return
	const lat = Number(position?.coords?.latitude)
	const lng = Number(position?.coords?.longitude)
	if (!Number.isFinite(lat) || !Number.isFinite(lng) || (lat === 0 && lng === 0)) {
		return handleLocationError(requestId, { code: 2 })
	}
	clearGpsTimer()
	latitude.value = lat
	longitude.value = lng
	locationState.value = "ok"
	locationTimedOut.value = false
	locationError.value = ""
	locationStatus.value = [__("Latitude: {0}°", [lat.toFixed(5)]), __("Longitude: {0}°", [lng.toFixed(5)])].join(", ")
}

function handleLocationError(requestId, error) {
	if (requestId !== activeRequestId) return
	clearGpsTimer()
	latitude.value = 0
	longitude.value = 0
	locationState.value = "failed"
	locationTimedOut.value = false
	locationStatus.value = __("Unable to retrieve your location")
	locationError.value = __(GPS_ERRORS[error?.code] || "Unable to retrieve your location")
}

function fetchLocation() {
	resetLocationState()
	if (!navigator.geolocation) {
		locationState.value = "failed"
		locationStatus.value = __("Geolocation is not supported by your current browser")
		locationError.value = locationStatus.value
		return
	}
	const requestId = ++activeRequestId
	locationState.value = "pending"
	locationStatus.value = __("Locating...")
	armGpsTimerAfterPrompt(requestId)
	navigator.geolocation.getCurrentPosition(
		(pos) => handleLocationSuccess(requestId, pos),
		(err) => handleLocationError(requestId, err),
		{ enableHighAccuracy: true, timeout: GPS_PROMPT_TIMEOUT_MS, maximumAge: 0 }
	)
}

function openCheckinModal() {
	if (props.deviceUnregistered) return emit("require-device-registration")
	submitError.value = ""
	resetLocationState()
	checkinTimestamp.value = dayjs().format("YYYY-MM-DD HH:mm:ss")
	isModalOpen.value = true
	if (settings.data?.allow_geolocation_tracking) fetchLocation()
}

function handleModalDismiss() {
	isModalOpen.value = false
	submitError.value = ""
	resetLocationState()
}

function isNetworkError(error) {
	if (typeof navigator !== "undefined" && navigator.onLine === false) return true
	if (!error) return false
	if (error?.response || (typeof error?.httpStatus === "number" && error.httpStatus > 0) || error?.exc_type)
		return false
	if (error?.status === 0 || error?.httpStatus === 0) return true
	const raw = [error?.message, error?.exc, error?.statusText]
		.filter((v) => typeof v === "string")
		.join(" ")
		.toLowerCase()
	return (
		raw.includes("failed to fetch") ||
		raw.includes("networkerror") ||
		raw.includes("network request failed") ||
		raw.includes("err_internet_disconnected") ||
		raw.includes("load failed") ||
		raw.includes("fetch failed") ||
		raw.includes("the internet connection appears to be offline") ||
		raw.includes("network connection was lost")
	)
}

function submitLog(logType) {
	if (isConfirmDisabled.value) return
	submitError.value = ""
	const actionLabel = logType === "IN" ? __("Check-in") : __("Check-out")
	const offlineMsg = __("No internet connection. Check-in/out has not been recorded, please try again.")
	checkins.insert
		.submit(
			{
				employee: employee.data.name,
				log_type: logType,
				time: checkinTimestamp.value,
				latitude: latitude.value,
				longitude: longitude.value,
			},
			{
				onSuccess() {
					submitError.value = ""
					isModalOpen.value = false
					toast({ title: __("Success"), text: __("{0} successful!", [actionLabel]), icon: "check-circle", position: "bottom-center", iconClasses: "text-green-500" })
				},
				onError(error) {
					const rawMessages = Array.isArray(error?.messages)
						? error.messages.filter((m) => typeof m === "string" && m.trim())
						: []
					const messages = isNetworkError(error)
						? [offlineMsg]
						: rawMessages.length > 0
							? rawMessages
							: [__("{0} failed!", [actionLabel])]
					submitError.value = messages.join(" ")
					for (const msg of messages) {
						toast({ title: __("Error"), text: msg, icon: "alert-circle", position: "bottom-center", iconClasses: "text-red-500" })
					}
				},
			}
		)
		?.catch?.(() => {})
}

onMounted(() => {
	socket.emit("doctype_subscribe", DOCTYPE)
	socket.on("list_update", (data) => {
		if (data.doctype == DOCTYPE) checkins.reload()
	})
})

onBeforeUnmount(() => {
	clearGpsTimer()
	socket.emit("doctype_unsubscribe", DOCTYPE)
	socket.off("list_update")
})
</script>
