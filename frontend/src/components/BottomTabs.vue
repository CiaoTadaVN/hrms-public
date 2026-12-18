<template>
	<ion-tab-bar
		slot="bottom"
		data-testid="mob-bottom-tabs"
		class="bg-white shadow-md w-full sm:max-w-xl sm:mx-auto py-1.5 pb-2 standalone:pb-safe-bottom"
	>
		<ion-tab-button
			v-for="item in tabItems"
			:key="item.id"
			:tab="item.id"
			:href="item.route"
			:data-testid="`mob-tab-${item.id}`"
			@click.prevent="router.push(item.route)"
			:class="[
				'min-h-[44px] bg-white text-xs space-y-1 !hover:border-gray-300 !hover:text-gray-700 transition active:scale-95',
				isActiveRoute(item.route)
					? 'border-gray-900 text-gray-900 font-semibold'
					: 'text-gray-600 font-normal',
			]"
		>
			<component :is="item.icon" class="h-5 w-5" />
			<div class="truncate max-w-full px-0.5">{{ item.title }}</div>
		</ion-tab-button>
	</ion-tab-bar>
</template>

<script setup>
import { computed, inject, onMounted } from "vue"
import { useRoute, useRouter } from "vue-router"
import { IonTabBar, IonTabButton } from "@ionic/vue"

import HomeIcon from "@/components/icons/HomeIcon.vue"
import LeaveIcon from "@/components/icons/LeaveIcon.vue"
import ExpenseIcon from "@/components/icons/ExpenseIcon.vue"
import EmployeeAdvanceIcon from "@/components/icons/EmployeeAdvanceIcon.vue"
import SalaryIcon from "@/components/icons/SalaryIcon.vue"
import AttendanceIcon from "@/components/icons/AttendanceIcon.vue"
import ShiftIcon from "@/components/icons/ShiftIcon.vue"
import { isModuleHidden, loadExtensions } from "@/data/extensions"

const __ = inject("$translate")
const route = useRoute()
const router = useRouter()

onMounted(() => {
	loadExtensions()
})

const tabItems = computed(() => {
	const items = [
		{
			id: "home",
			icon: HomeIcon,
			title: __("Home"),
			route: "/home",
		},
		{
			id: "schedule",
			icon: ShiftIcon,
			title: __("Schedule", null, "Work Schedule"),
			route: "/schedule",
		},
		{
			id: "requests",
			icon: LeaveIcon,
			title: __("Requests"),
			route: "/requests",
		},
		{
			id: "attendance",
			icon: AttendanceIcon,
			title: __("Attendance"),
			route: "/dashboard/attendance",
		},
		{
			id: "leaves",
			icon: LeaveIcon,
			title: __("Leaves"),
			route: "/dashboard/leaves",
			module: "Leaves",
			onlyWhenShownByConfig: true,
		},
		{
			id: "expenses",
			icon: ExpenseIcon,
			title: __("Expenses"),
			route: "/dashboard/expense-claims",
			module: "ExpenseClaims",
		},
		{
			id: "advances",
			icon: EmployeeAdvanceIcon,
			title: __("Advances"),
			route: "/dashboard/expense-claims",
			module: "EmployeeAdvances",
			onlyWhenShownByConfig: true,
		},
		{
			id: "salary",
			icon: SalaryIcon,
			title: __("Salary"),
			route: "/dashboard/salary-slips",
			module: "SalarySlips",
		},
	]

	return items
		.filter((item) => !item.onlyWhenShownByConfig && (!item.module || !isModuleHidden(item.module)))
		.slice(0, 6)
})

function isActiveRoute(targetRoute) {
	if (route.path === targetRoute) return true
	if (targetRoute !== "/home" && route.path.startsWith(`${targetRoute}/`)) return true
	return false
}
</script>
