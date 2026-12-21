<template>
	<ion-page>
		<template v-if="!extensionsReady">
			<ion-content :fullscreen="true">
				<div class="flex py-16 justify-center" data-testid="mob-payslip-detail-loading">
					<LoadingIndicator class="w-8 h-8 text-gray-800" />
				</div>
			</ion-content>
		</template>

		<template v-else-if="isInnoPayslips">
			<ion-header class="ion-no-border bg-white shadow-sm border-b">
				<div class="w-full sm:max-w-xl sm:mx-auto">
					<div class="flex flex-row py-3 px-3 items-center gap-1">
						<button
							type="button"
							class="min-h-[44px] min-w-[44px] flex items-center justify-center rounded-lg text-gray-700 hover:bg-gray-100"
							:aria-label="__('Back')"
							data-testid="mob-payslip-detail-back-btn"
							@click="goBack"
						>
							<FeatherIcon name="chevron-left" class="h-5 w-5" />
						</button>
						<h2 class="text-lg font-semibold text-gray-900 truncate" data-testid="mob-payslip-detail-title">
							{{ innoSlip ? innoPeriodLabel(innoSlip) : __("Salary Slip") }}
						</h2>
					</div>
				</div>
			</ion-header>

			<ion-content>
				<div class="flex flex-col gap-4 p-4 pb-12 w-full sm:max-w-xl sm:mx-auto">
					<div v-if="innoLoading" class="flex py-12 justify-center" data-testid="mob-payslip-detail-loading">
						<LoadingIndicator class="w-8 h-8 text-gray-800" />
					</div>

					<div
						v-else-if="innoError"
						class="bg-white rounded-lg p-6 text-center flex flex-col items-center gap-3 border border-red-100"
						data-testid="mob-payslip-detail-error"
					>
						<p class="text-sm text-red-600">{{ innoError }}</p>
						<Button
							variant="outline"
							class="min-h-[44px]"
							data-testid="mob-payslip-detail-retry-btn"
							@click="fetchInnoDetail"
						>
							{{ __("Retry") }}
						</Button>
					</div>

					<template v-else>
						<div
							v-if="innoSlip"
							class="bg-white rounded-lg p-4 border border-gray-200 flex flex-col gap-2"
							data-testid="mob-payslip-detail-summary"
						>
							<div class="flex flex-row items-center justify-between gap-2 pb-2 border-b">
								<span class="text-sm font-medium text-gray-700 min-w-0 break-words">{{ innoSlip.sheet_title || innoSlip.name }}</span>
								<Badge
									class="whitespace-nowrap shrink-0"
									variant="outline"
									:theme="paymentTheme(innoSlip.payment_status)"
									:label="__(innoSlip.payment_status || 'Unpaid')"
									size="md"
								/>
							</div>
							<div class="flex justify-between text-base font-bold text-gray-900">
								<span>{{ __("Net Pay") }}</span>
								<span data-testid="mob-payslip-net-pay">{{ formatVnd(innoSlip.net_pay) }}</span>
							</div>
							<div class="flex justify-between text-sm text-gray-600">
								<span>{{ __("Gross Pay") }}</span>
								<span class="font-medium text-gray-900">{{ formatVnd(innoSlip.gross_pay) }}</span>
							</div>
							<div class="flex justify-between text-sm text-gray-600">
								<span>{{ __("Total Deduction") }}</span>
								<span class="font-medium text-gray-900">{{ formatVnd(innoSlip.total_deduction) }}</span>
							</div>
							<div class="flex justify-between text-sm text-gray-600">
								<span>{{ __("Paid Amount") }}</span>
								<span class="font-medium text-gray-900">{{ formatVnd(innoSlip.paid_amount) }}</span>
							</div>
							<div class="flex justify-between text-sm text-gray-600">
								<span>{{ __("Outstanding Amount") }}</span>
								<span class="font-medium text-gray-900">{{ formatVnd(innoSlip.outstanding_amount) }}</span>
							</div>
						</div>

						<div class="bg-white rounded-lg p-4 border border-gray-200 flex flex-col gap-2" data-testid="mob-payslip-earnings">
							<h3 class="text-xs font-semibold uppercase tracking-wide text-gray-500">
								{{ __("Earnings") }}
							</h3>
							<template v-if="earningLines.length">
								<div
									v-for="(line, idx) in earningLines"
									:key="`earn-${idx}`"
									class="flex flex-row justify-between gap-3 text-sm py-1 border-b last:border-b-0 border-gray-100"
								>
									<span class="text-gray-700">{{ line.label }}</span>
									<span class="font-semibold text-gray-900 shrink-0">{{ formatVnd(line.final_amount) }}</span>
								</div>
							</template>
							<p v-else class="text-xs text-gray-500">{{ __("No earnings") }}</p>
						</div>

						<div class="bg-white rounded-lg p-4 border border-gray-200 flex flex-col gap-2" data-testid="mob-payslip-deductions">
							<h3 class="text-xs font-semibold uppercase tracking-wide text-gray-500">
								{{ __("Deductions") }}
							</h3>
							<template v-if="deductionLines.length">
								<div
									v-for="(line, idx) in deductionLines"
									:key="`ded-${idx}`"
									class="flex flex-row justify-between gap-3 text-sm py-1 border-b last:border-b-0 border-gray-100"
								>
									<span class="text-gray-700">{{ line.label }}</span>
									<span class="font-semibold text-gray-900 shrink-0">{{ formatVnd(line.final_amount) }}</span>
								</div>
							</template>
							<p v-else class="text-xs text-gray-500">{{ __("No deductions") }}</p>
						</div>
					</template>
				</div>
			</ion-content>
		</template>

		<ion-content v-else :fullscreen="true">
			<FormView
				v-if="formFields.data"
				doctype="Salary Slip"
				v-model="salarySlip"
				:fields="formFields.data"
				:id="props.id"
				:tabbedView="true"
				:tabs="tabs"
				:showFormButton="false"
			>
				<template #earnings="{ isFormReadOnly }">
					<SalaryDetailTable
						type="Earnings"
						:salarySlip="salarySlip"
						:isReadOnly="isFormReadOnly"
					/>
				</template>

				<template #deductions="{ isFormReadOnly }">
					<SalaryDetailTable
						type="Deductions"
						:salarySlip="salarySlip"
						:isReadOnly="isFormReadOnly"
					/>
				</template>

				<template #formButton>
					<ErrorMessage :message="downloadError" class="mt-2" />
					<Button
						class="w-full rounded py-5 text-base disabled:bg-gray-700 disabled:text-white"
						@click="downloadPDF"
						variant="solid"
						:loading="loading"
					>
						{{ __("Download PDF") }}
					</Button>
				</template>
			</FormView>
		</ion-content>
	</ion-page>
</template>

<script setup>
import { computed, inject, onMounted, ref, watch } from "vue"
import { useRouter } from "vue-router"
import { IonPage, IonHeader, IonContent } from "@ionic/vue"
import { Badge, FeatherIcon, LoadingIndicator, createResource, ErrorMessage, frappeRequest } from "frappe-ui"

import FormView from "@/components/FormView.vue"
import SalaryDetailTable from "@/components/SalaryDetailTable.vue"

import { getCompanyCurrency } from "@/data/currencies"
import { getExtensionMethod, getExtensions, loadExtensions } from "@/data/extensions"

const props = defineProps({
	id: {
		type: String,
		required: true,
	},
})

const __ = inject("$translate")
const dayjs = inject("$dayjs")
const router = useRouter()

const extensionsReady = ref(false)
const isInnoPayslips = computed(() => Boolean(getExtensions()?.inno_payslips?.enabled))
const innoSlip = ref(null)
const innoLines = ref([])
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

const earningLines = computed(() =>
	innoLines.value.filter((l) => l.row_type !== "Deduction" && Number(l.final_amount) !== 0)
)
const deductionLines = computed(() =>
	innoLines.value.filter((l) => l.row_type === "Deduction" && Number(l.final_amount) !== 0)
)

function goBack() {
	if (window.history.length > 1) {
		router.back()
	} else {
		router.push({ name: "SalarySlipsDashboard" })
	}
}

let innoDetailReqId = 0

async function fetchInnoDetail() {
	const targetId = props.id
	const detailMethod = getExtensionMethod("inno_payslips", "detail_method")
	const listMethod = getExtensionMethod("inno_payslips", "list_method")
	if (!detailMethod) {
		innoError.value = __("This feature is not enabled on this server.")
		return
	}
	const reqId = ++innoDetailReqId
	innoLoading.value = true
	innoError.value = ""
	try {
		const [linesRes, listRes] = await Promise.all([
			frappeRequest({ url: `/api/method/${detailMethod}`, params: { name: targetId } }),
			listMethod ? frappeRequest({ url: `/api/method/${listMethod}` }) : Promise.resolve({}),
		])
		if (reqId !== innoDetailReqId) return
		const linesPayload = linesRes?.message || linesRes || {}
		innoLines.value = linesPayload.lines || []
		const listPayload = listRes?.message || listRes || {}
		const allSlips = listPayload.payslips || []
		innoSlip.value = allSlips.find((s) => s.name === targetId) || null
	} catch (err) {
		if (reqId !== innoDetailReqId) return
		innoSlip.value = null
		innoLines.value = []
		innoError.value = err?.messages?.[0] || err?.message || __("Could not load payslip details.")
	} finally {
		if (reqId === innoDetailReqId) {
			innoLoading.value = false
		}
	}
}

const downloadError = ref("")
const loading = ref(false)
const salarySlip = ref({})

const formFields = createResource({
	url: "hrms.api.get_doctype_fields",
	params: { doctype: "Salary Slip" },
	transform(data) {
		return getFilteredFields(data)
	},
})

const tabs = [
	{ name: "Details", lastField: "payment_days" },
	{ name: "Earnings & Deductions", lastField: "base_total_deduction" },
	{ name: "Net Pay Info", lastField: "base_total_in_words" },
	{ name: "Income Tax Breakup", lastField: "total_income_tax" },
	{ name: "Bank Details", lastField: "bank_account_no" },
]

watch(
	() => salarySlip.value.company,
	async (company) => {
		if (!company || isInnoPayslips.value) return
		const companyCurrency = await getCompanyCurrency(company)
		formFields.data?.map((field) => {
			if (field.label?.includes("Company Currency")) {
				if (salarySlip.value.currency === companyCurrency) {
					field.hidden = true
				} else {
					field.label = field.label.replace("Company Currency", companyCurrency)
				}
			}
		})
	},
	{ immediate: true }
)

function getFilteredFields(fields) {
	const hasTimesheets = salarySlip.value?.timesheets?.length
	if (hasTimesheets) return fields

	const excludeFields = [
		"timesheets_section",
		"timesheets",
		"total_working_hours",
		"hour_rate",
		"base_hour_rate",
		"help_section",
		"earning_deduction_sb",
	]
	return fields.filter((field) => !excludeFields.includes(field.fieldname))
}

function downloadPDF() {
	const salarySlipName = salarySlip.value.name
	loading.value = true

	let headers = { "X-Frappe-Site-Name": window.location.hostname }
	if (window.csrf_token) {
		headers["X-Frappe-CSRF-Token"] = window.csrf_token
	}

	fetch("/api/method/hrms.api.download_salary_slip", {
		method: "POST",
		headers,
		body: new URLSearchParams({ name: salarySlipName }),
		responseType: "blob",
	})
		.then((response) => {
			if (response.ok) return response.blob()
			downloadError.value = __("Failed to download PDF")
		})
		.then((blob) => {
			if (!blob) return
			const blobUrl = window.URL.createObjectURL(blob)
			const link = document.createElement("a")
			link.href = blobUrl
			link.download = `${salarySlipName}.pdf`
			link.click()
			setTimeout(() => {
				window.URL.revokeObjectURL(blobUrl)
			}, 3000)
		})
		.catch((error) => {
			downloadError.value = `${__("Failed to download PDF")}: ${error.message}`
		})
		.finally(() => {
			loading.value = false
		})
}

watch(
	() => props.id,
	(nextId, prevId) => {
		if (nextId && nextId !== prevId && extensionsReady.value && isInnoPayslips.value) {
			innoSlip.value = null
			innoLines.value = []
			fetchInnoDetail()
		}
	}
)

onMounted(async () => {
	await loadExtensions()
	extensionsReady.value = true
	if (isInnoPayslips.value) {
		await fetchInnoDetail()
	} else {
		formFields.reload()
	}
})
</script>
