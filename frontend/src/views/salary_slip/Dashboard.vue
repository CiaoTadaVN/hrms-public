<template>
	<BaseLayout :pageTitle="__('Salary Slips')">
		<template #body>
			<div v-if="!extensionsReady" class="flex py-16 justify-center" data-testid="mob-payslips-loading">
				<LoadingIndicator class="w-8 h-8 text-gray-800" />
			</div>

			<div v-else-if="isInnoPayslips" class="flex flex-col gap-3 p-4 pb-20 w-full" data-testid="mob-inno-payslips-list">
				<div v-if="innoLoading" class="flex py-12 justify-center" data-testid="mob-payslips-loading">
					<LoadingIndicator class="w-8 h-8 text-gray-800" />
				</div>

				<div
					v-else-if="innoError"
					class="bg-white rounded-lg p-6 text-center flex flex-col items-center gap-3 border border-red-100"
					data-testid="mob-payslips-error"
				>
					<p class="text-sm text-red-600">{{ innoError }}</p>
					<Button
						variant="outline"
						class="min-h-[44px]"
						data-testid="mob-payslips-retry-btn"
						@click="fetchInnoPayslips"
					>
						{{ __("Retry") }}
					</Button>
				</div>

				<template v-else-if="innoPayslips.length">
					<button
						v-for="slip in innoPayslips"
						:key="slip.name"
						type="button"
						:data-testid="`mob-payslip-card-${slip.name}`"
						class="w-full text-left bg-white rounded-lg p-4 border border-gray-200 flex flex-col gap-2 active:bg-gray-50 min-h-[44px]"
						@click="openInnoSlip(slip)"
					>
						<div class="flex flex-row items-center justify-between gap-2">
							<span class="text-base font-bold text-gray-900 min-w-0 break-words">{{ innoPeriodLabel(slip) }}</span>
							<Badge
								class="whitespace-nowrap shrink-0"
								variant="outline"
								theme="green"
								:label="__(slip.status || 'Locked')"
								size="md"
							/>
						</div>
						<div v-if="slip.sheet_title" class="text-xs text-gray-500 break-words">{{ slip.sheet_title }}</div>
						<div class="flex flex-row items-center justify-between text-sm pt-1 border-t">
							<span class="text-gray-600">{{ __("Net Pay") }}</span>
							<span class="font-bold text-gray-900">{{ formatVnd(slip.net_pay) }}</span>
						</div>
						<div class="flex flex-row items-center justify-between gap-2 text-xs">
							<span class="text-gray-500 min-w-0">{{ __("Payment Status") }}</span>
							<Badge
								class="whitespace-nowrap shrink-0"
								variant="outline"
								:theme="paymentTheme(slip.payment_status)"
								:label="__(slip.payment_status || 'Unpaid')"
								size="sm"
							/>
						</div>
						<div class="flex flex-row items-center justify-between text-xs text-gray-500">
							<span>{{ __("Paid Amount") }}: {{ formatVnd(slip.paid_amount) }}</span>
							<span>{{ __("Outstanding Amount") }}: {{ formatVnd(slip.outstanding_amount) }}</span>
						</div>
					</button>
				</template>

				<EmptyState
					v-else
					data-testid="mob-payslips-empty"
					:message="__('No salary slips found')"
				/>
			</div>

			<div v-else class="flex flex-col items-center my-7 p-4">
				<div class="flex flex-col w-full bg-white rounded py-5 px-3.5 gap-5">
					<div v-if="lastSalarySlip && lastSalarySlip.year_to_date" class="flex flex-col w-full gap-1.5">
						<span class="text-gray-600 text-sm font-medium leading-5">
							{{ __("Year To Date") }}
						</span>
						<span class="text-gray-800 text-xl font-bold leading-6">
							{{
								formatCurrency(
									lastSalarySlip.year_to_date,
									lastSalarySlip.currency
								)
							}}
						</span>
					</div>

					<Autocomplete
						:label="__('Payroll Period')"
						class="w-full"
						:placeholder="__('Select Payroll Period')"
						v-model="selectedPeriod"
						:options="payrollPeriods.data"
					/>
				</div>

				<div class="flex flex-col items-center mt-5 mb-7 w-full">
					<div
						v-if="documents.data?.length"
						class="flex flex-col bg-white rounded mt-5 overflow-auto w-full"
					>
						<div
							class="p-3.5 items-center justify-between border-b cursor-pointer"
							v-for="link in documents.data"
							:key="link.name"
						>
							<router-link
								:to="{
									name: 'SalarySlipDetailView',
									params: { id: link.name },
								}"
								v-slot="{ navigate }"
							>
								<SalarySlipItem :doc="link" @click="navigate" />
							</router-link>
						</div>
					</div>
					<EmptyState :message="__('No salary slips found')" v-else />
				</div>
			</div>
		</template>
	</BaseLayout>
</template>

<script setup>
import { inject, ref, computed, watch, onMounted, onBeforeUnmount } from "vue"
import { useRouter } from "vue-router"
import { Badge, LoadingIndicator, createListResource, frappeRequest } from "frappe-ui"

import Autocomplete from "@/components/Autocomplete.vue"
import BaseLayout from "@/components/BaseLayout.vue"
import EmptyState from "@/components/EmptyState.vue"
import SalarySlipItem from "@/components/SalarySlipItem.vue"

import { getExtensionMethod, getExtensions, loadExtensions } from "@/data/extensions"
import { formatCurrency } from "@/utils/formatters"

const router = useRouter()
const employee = inject("$employee")
const dayjs = inject("$dayjs")
const socket = inject("$socket")
const __ = inject("$translate")

const extensionsReady = ref(false)
const isInnoPayslips = computed(() => Boolean(getExtensions()?.inno_payslips?.enabled))
const innoPayslips = ref([])
const innoLoading = ref(false)
const innoError = ref("")

const vndFormatter = new Intl.NumberFormat("vi-VN")

function formatVnd(value) {
	return `${vndFormatter.format(Math.round(Number(value) || 0))} đ`
}

function innoPeriodLabel(slip) {
	if (!slip?.start_date || !slip?.end_date) return slip?.sheet_title || slip?.name || ""
	const start = dayjs(slip.start_date)
	const end = dayjs(slip.end_date)
	const isWholeMonth =
		start.date() === 1 &&
		start.isSame(end, "month") &&
		end.date() === end.daysInMonth()
	if (isWholeMonth) return start.format("MM/YYYY")
	return `${start.format("DD/MM/YYYY")} - ${end.format("DD/MM/YYYY")}`
}

function paymentTheme(status) {
	if (status === "Paid") return "green"
	if (status === "Partially Paid") return "blue"
	return "orange"
}

function openInnoSlip(slip) {
	router.push({ name: "SalarySlipDetailView", params: { id: slip.name } })
}

async function fetchInnoPayslips() {
	const method = getExtensionMethod("inno_payslips", "list_method")
	if (!method) {
		innoError.value = __("This feature is not enabled on this server.")
		return
	}
	innoLoading.value = true
	innoError.value = ""
	try {
		const res = await frappeRequest({ url: `/api/method/${method}` })
		const payload = res?.message || res || {}
		innoPayslips.value = payload.payslips || []
	} catch (err) {
		innoError.value = err?.messages?.[0] || err?.message || __("Could not load payslips.")
	} finally {
		innoLoading.value = false
	}
}

let selectedPeriod = ref({})
let periodsByName = ref({})

const payrollPeriods = createListResource({
	doctype: "Payroll Period",
	fields: ["name", "start_date", "end_date"],
	filters: {
		company: employee.data?.company,
	},
	orderBy: "start_date desc",
	auto: false,
	transform(data) {
		return data.map((period) => {
			periodsByName.value[period.name] = period
			return {
				label: getPeriodLabel(period),
				value: period.name,
			}
		})
	},
	onSuccess: (data) => {
		selectedPeriod.value = data[0]
	},
})

const documents = createListResource({
	doctype: "Salary Slip",
	fields: [
		"name",
		"start_date",
		"end_date",
		"currency",
		"gross_pay",
		"net_pay",
		"year_to_date",
	],
	filters: {
		employee: employee.data?.name,
		docstatus: 1,
	},
	orderBy: "end_date desc",
})

const lastSalarySlip = computed(() => documents.data?.[0])

function getPeriodLabel(period) {
	return `${dayjs(period?.start_date).format("MMM YYYY")} - ${dayjs(
		period?.end_date
	).format("MMM YYYY")}`
}

watch(
	() => selectedPeriod.value,
	(value) => {
		if (isInnoPayslips.value) return
		let period = periodsByName.value[value?.value]
		documents.filters.start_date = [
			"between",
			[period?.start_date, period?.end_date],
		]
		documents.reload()
	}
)

onMounted(async () => {
	await loadExtensions()
	extensionsReady.value = true
	if (isInnoPayslips.value) {
		await fetchInnoPayslips()
	} else {
		payrollPeriods.reload()
	}
	socket.on("hrms:update_salary_slips", (data) => {
		if (data.employee === employee.data.name) {
			if (isInnoPayslips.value) {
				fetchInnoPayslips()
			} else {
				documents.reload()
			}
		}
	})
})

onBeforeUnmount(() => {
	socket.off("hrms:update_salary_slips")
})
</script>
