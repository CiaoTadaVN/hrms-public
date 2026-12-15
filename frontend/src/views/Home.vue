<template>
	<BaseLayout>
		<template #body>
			<div class="flex flex-col items-center my-4 p-4 gap-4">
				<DeviceRegistrationBanner
					v-if="showDeviceBanner"
					@register="showDeviceModal = true"
				/>
				<CheckInPanel
					:device-unregistered="showDeviceBanner"
					@require-device-registration="showDeviceModal = true"
				/>
				<QuickLinks :items="visibleQuickLinks" :title="__('Quick Links')" />
				<RequestPanel />
			</div>

			<DeviceRegistrationModal
				v-model="showDeviceModal"
				:register-method="registerMethod"
				@registered="handleDeviceRegistered"
			/>
		</template>
	</BaseLayout>
</template>

<script setup>
import { computed, inject, markRaw, onMounted, ref } from "vue"
import { frappeRequest } from "frappe-ui"

import CheckInPanel from "@/components/CheckInPanel.vue"
import DeviceRegistrationBanner from "@/components/DeviceRegistrationBanner.vue"
import DeviceRegistrationModal from "@/components/DeviceRegistrationModal.vue"
import QuickLinks from "@/components/QuickLinks.vue"
import BaseLayout from "@/components/BaseLayout.vue"
import RequestPanel from "@/components/RequestPanel.vue"
import AttendanceIcon from "@/components/icons/AttendanceIcon.vue"
import ShiftIcon from "@/components/icons/ShiftIcon.vue"
import LeaveIcon from "@/components/icons/LeaveIcon.vue"
import ExpenseIcon from "@/components/icons/ExpenseIcon.vue"
import EmployeeAdvanceIcon from "@/components/icons/EmployeeAdvanceIcon.vue"
import SalaryIcon from "@/components/icons/SalaryIcon.vue"
import { getExtensionMethod, isModuleHidden, loadExtensions } from "@/data/extensions"

const __ = inject("$translate")

const deviceStatus = ref(null)
const showDeviceModal = ref(false)

const statusMethod = computed(() => getExtensionMethod("attendance_device", "status_method"))
const registerMethod = computed(() => getExtensionMethod("attendance_device", "register_method"))
const hasCorrectionModule = computed(() =>
	Boolean(getExtensionMethod("mobile_attendance", "correction_context_method"))
)
const hasHistoryModule = computed(() =>
	Boolean(getExtensionMethod("mobile_attendance", "checkin_history_method"))
)

const showDeviceBanner = computed(() => {
	const s = deviceStatus.value
	return Boolean(s && s.has_employee && s.enabled && !s.registered_here)
})

const visibleQuickLinks = computed(() => {
	const links = [
		{
			icon: markRaw(ShiftIcon),
			title: __("My Schedule"),
			route: "MyScheduleView",
		},
		hasHistoryModule.value && {
			icon: markRaw(AttendanceIcon),
			featherIcon: "clock",
			title: __("Attendance History"),
			route: "AttendanceHistoryView",
		},
		hasCorrectionModule.value && {
			icon: markRaw(AttendanceIcon),
			featherIcon: "edit-3",
			title: __("Correct Attendance"),
			route: "AttendanceCorrectionFormView",
		},
		{
			icon: markRaw(AttendanceIcon),
			featherIcon: "user-check",
			title: __("Request Attendance"),
			route: "AttendanceRequestFormView",
			module: "AttendanceRequests",
		},
		{
			icon: markRaw(ShiftIcon),
			featherIcon: "repeat",
			title: __("Request a Shift"),
			route: "ShiftChangeStandaloneView",
		},
		{
			icon: markRaw(LeaveIcon),
			title: __("Request Leave"),
			route: "LeaveApplicationFormView",
		},
		{
			icon: markRaw(AttendanceIcon),
			featherIcon: "plus-circle",
			title: __("Request Overtime"),
			route: "OvertimeRequestFormView",
		},
		{
			icon: markRaw(ExpenseIcon),
			title: __("Claim an Expense"),
			route: "ExpenseClaimFormView",
			module: "ExpenseClaims",
		},
		{
			icon: markRaw(EmployeeAdvanceIcon),
			title: __("Request an Advance"),
			route: "EmployeeAdvanceFormView",
			module: "EmployeeAdvances",
		},
		{
			icon: markRaw(SalaryIcon),
			title: __("View Salary Slips"),
			route: "SalarySlipsDashboard",
			module: "SalarySlips",
		},
	].filter(Boolean)

	return links.filter((item) => !item.module || !isModuleHidden(item.module))
})

async function fetchDeviceStatus() {
	if (!statusMethod.value) return
	try {
		const res = await frappeRequest({
			url: `/api/method/${statusMethod.value}`,
		})
		deviceStatus.value = res?.message ?? res ?? null
	} catch {
		deviceStatus.value = null
	}
}

function handleDeviceRegistered() {
	if (deviceStatus.value) {
		deviceStatus.value = {
			...deviceStatus.value,
			status: "Registered",
			registered_here: true,
		}
	}
	fetchDeviceStatus()
}

onMounted(async () => {
	await loadExtensions()
	await fetchDeviceStatus()
})
</script>
