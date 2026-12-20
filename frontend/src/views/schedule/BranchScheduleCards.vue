<template>
	<ion-page>
		<ion-header class="ion-no-border bg-white border-b border-gray-200">
			<div class="w-full sm:max-w-xl sm:mx-auto px-3 py-2 flex items-center justify-between gap-2">
				<div class="flex items-center gap-1 min-w-0">
					<button
						type="button"
						data-testid="mob-branch-back-btn"
						class="min-h-[44px] min-w-[44px] shrink-0 flex items-center justify-center rounded-lg text-gray-700 hover:bg-gray-100"
						:aria-label="__('Back')"
						@click="goBack"
					>
						<FeatherIcon name="chevron-left" class="w-5 h-5" />
					</button>
					<div class="inline-flex rounded-lg bg-gray-100 p-0.5 min-w-0" role="tablist">
						<router-link :to="{ name: 'MyScheduleView' }" v-slot="{ navigate }">
							<button
								type="button"
								role="tab"
								aria-selected="false"
								data-testid="mob-branch-tab-my"
								class="min-h-[44px] px-2.5 rounded-md text-gray-600 hover:text-gray-900 text-xs font-semibold whitespace-nowrap"
								@click="navigate"
							>
								{{ __("My Schedule") }}
							</button>
						</router-link>
						<button
							type="button"
							role="tab"
							aria-selected="true"
							data-testid="mob-branch-tab-branch"
							class="min-h-[44px] px-2.5 rounded-md bg-white text-gray-900 shadow-sm text-xs font-semibold whitespace-nowrap"
						>
							{{ __("Branch Schedule") }}
						</button>
					</div>
				</div>
				<Badge
					v-if="scheduleData?.total_employees !== undefined"
					data-testid="mob-branch-total-employees"
					variant="subtle"
					theme="blue"
					:label="__('{0} staff', [scheduleData.total_employees])"
					size="md"
				/>
			</div>
		</ion-header>

		<ion-content>
			<div class="w-full max-w-full sm:max-w-xl sm:mx-auto min-h-full bg-gray-50 p-4 flex flex-col gap-4 pb-8 overflow-x-hidden">
				<!-- Date & Branch Filter -->
				<div class="bg-white rounded-xl border border-gray-200 p-3 flex flex-col gap-3">
					<div class="flex items-center justify-between gap-2">
						<button
							type="button"
							data-testid="mob-branch-prev-day"
							class="min-h-[44px] min-w-[44px] flex items-center justify-center rounded-lg border border-gray-200 text-gray-700 shrink-0"
							:aria-label="__('Previous Day')"
							@click="shiftDay(-1)"
						>
							<FeatherIcon name="chevron-left" class="w-5 h-5" />
						</button>
						<input
							v-model="selectedDate"
							type="date"
							data-testid="mob-branch-date-input"
							class="min-h-[44px] flex-1 min-w-0 rounded-lg border border-gray-300 px-3 text-sm font-semibold text-gray-900 bg-white text-center"
							@change="fetchSchedule"
						/>
						<button
							type="button"
							data-testid="mob-branch-next-day"
							class="min-h-[44px] min-w-[44px] flex items-center justify-center rounded-lg border border-gray-200 text-gray-700 shrink-0"
							:aria-label="__('Next Day')"
							@click="shiftDay(1)"
						>
							<FeatherIcon name="chevron-right" class="w-5 h-5" />
						</button>
					</div>

					<div v-if="branches.length > 1" class="flex flex-col gap-1">
						<span class="text-xs font-semibold text-gray-600">{{ __("Branch") }}</span>
						<select
							v-model="selectedBranch"
							data-testid="mob-branch-select"
							class="min-h-[44px] w-full rounded-lg border border-gray-300 px-3 text-sm text-gray-900 bg-white"
							@change="fetchSchedule"
						>
							<option v-for="b in branches" :key="b" :value="b">{{ b }}</option>
						</select>
					</div>
					<div v-else-if="scheduleData?.branch" class="flex items-center justify-between text-xs text-gray-600">
						<span>{{ __("Branch") }}</span>
						<span data-testid="mob-branch-name" class="font-semibold text-gray-900">
							{{ scheduleData.branch }}
						</span>
					</div>
				</div>

				<!-- Loading State -->
				<div
					v-if="loading"
					data-testid="mob-branch-loading"
					class="bg-white rounded-xl border border-gray-200 p-8 flex items-center justify-center gap-2 text-gray-600"
				>
					<LoadingIndicator class="w-5 h-5" />
					<span class="text-sm">{{ __("Loading work schedule...") }}</span>
				</div>

				<!-- Error State -->
				<div
					v-else-if="loadError"
					role="alert"
					data-testid="mob-branch-error"
					class="bg-red-50 rounded-xl border border-red-200 p-4 flex flex-col items-center gap-3 text-center"
				>
					<FeatherIcon name="alert-circle" class="w-6 h-6 text-red-600" />
					<div class="text-xs font-medium text-red-800">{{ loadError }}</div>
					<Button variant="outline" class="min-h-[44px] border-red-300 text-red-700" @click="fetchSchedule">
						{{ __("Retry") }}
					</Button>
				</div>

				<!-- Empty State -->
				<div
					v-else-if="shifts.length === 0"
					data-testid="mob-branch-empty"
					class="bg-white rounded-xl border border-gray-200 p-8 flex flex-col items-center gap-2 text-center"
				>
					<FeatherIcon name="calendar" class="w-7 h-7 text-gray-400" />
					<div class="text-sm font-semibold text-gray-800">
						{{ __("No shifts scheduled") }}
					</div>
					<div class="text-xs text-gray-500">
						{{ __("No employees are scheduled for this branch on {0}.", [dayjs(selectedDate).format("DD/MM/YYYY")]) }}
					</div>
				</div>

				<!-- Vertical Shift Cards -->
				<div v-else data-testid="mob-branch-shifts" class="flex flex-col gap-3 w-full">
					<div
						v-for="card in shifts"
						:key="card.shift_type"
						:data-testid="`mob-branch-card-${card.shift_type}`"
						class="bg-white rounded-xl border border-gray-200 overflow-hidden w-full"
					>
						<div class="px-3.5 py-3 bg-gray-50 border-b border-gray-200 flex items-center justify-between gap-2">
							<div class="min-w-0">
								<div class="text-sm font-bold text-gray-900 truncate">{{ card.shift_type }}</div>
								<div v-if="card.start_time" class="text-xs text-gray-500 font-mono">
									{{ formatTime(card.start_time) }} - {{ formatTime(card.end_time) }}
								</div>
							</div>
							<Badge
								variant="outline"
								theme="gray"
								:label="__('{0} staff', [card.employee_count])"
								size="md"
							/>
						</div>

						<div class="divide-y divide-gray-100">
							<div
								v-for="emp in card.employees || []"
								:key="emp.assignment"
								class="px-3.5 py-3 flex items-center justify-between gap-2 min-w-0"
								:class="isCurrentEmployee(emp) ? 'bg-green-50/70' : ''"
							>
								<div class="flex flex-col min-w-0">
									<div class="flex items-center gap-1.5 min-w-0">
										<span
											class="text-sm truncate"
											:class="isCurrentEmployee(emp) ? 'font-semibold text-gray-900' : 'font-medium text-gray-900'"
										>
											{{ emp.employee_name || emp.employee }}
										</span>
										<Badge
											v-if="isCurrentEmployee(emp)"
											data-testid="mob-branch-self-badge"
											variant="subtle"
											theme="green"
											:label="__('(You)')"
											size="sm"
											class="shrink-0"
										/>
									</div>
									<span
										v-if="emp.designation || emp.shift_location"
										class="text-xs text-gray-500 truncate"
									>
										{{ [emp.designation, emp.shift_location].filter(Boolean).join(" · ") }}
									</span>
								</div>
								<Badge
									v-if="emp.is_support"
									data-testid="mob-branch-support-badge"
									variant="subtle"
									theme="orange"
									:label="emp.home_branch ? __('Support from {0}', [emp.home_branch]) : __('Support')"
									size="sm"
									class="shrink-0"
								/>
							</div>
						</div>
					</div>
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
const employee = inject("$employee")
const router = useRouter()

const selectedDate = ref(dayjs().format("YYYY-MM-DD"))
const selectedBranch = ref(employee.data?.branch || "")
const branches = ref([])
const scheduleData = ref(null)
const loading = ref(false)
const loadError = ref("")

const branchScheduleMethod = computed(() =>
	getExtensionMethod("mobile_attendance", "branch_schedule_method")
)
const shifts = computed(() => scheduleData.value?.shifts || [])

function isCurrentEmployee(emp) {
	return Boolean(emp?.employee && employee.data?.name && emp.employee === employee.data.name)
}

function formatTime(t) {
	return String(t || "").split(":").slice(0, 2).join(":")
}

function goBack() {
	if (window.history.length > 1) {
		router.back()
	} else {
		router.push({ name: "MyScheduleView" })
	}
}

function shiftDay(delta) {
	selectedDate.value = dayjs(selectedDate.value).add(delta, "day").format("YYYY-MM-DD")
	fetchSchedule()
}

let scheduleReqId = 0

async function fetchSchedule() {
	if (!branchScheduleMethod.value) {
		loadError.value = __("Branch schedule service is not configured.")
		return
	}
	const reqId = ++scheduleReqId
	const requestedBranch = selectedBranch.value || employee.data?.branch || undefined
	const requestedDate = selectedDate.value
	loading.value = true
	loadError.value = ""
	try {
		const res = await frappeRequest({
			url: `/api/method/${branchScheduleMethod.value}`,
			params: {
				branch: requestedBranch,
				date: requestedDate,
			},
		})
		if (reqId !== scheduleReqId) return
		scheduleData.value = res?.message ?? res ?? null
		if (scheduleData.value?.branch) {
			selectedBranch.value = scheduleData.value.branch
		}
		const permitted = scheduleData.value?.permitted_branches
		if (Array.isArray(permitted) && permitted.length) {
			branches.value = permitted
		} else if (scheduleData.value?.branch) {
			branches.value = [scheduleData.value.branch]
		}
	} catch (err) {
		if (reqId !== scheduleReqId) return
		scheduleData.value = null
		loadError.value = err?.messages?.[0] || err?.message || __("Request failed.")
	} finally {
		if (reqId === scheduleReqId) {
			loading.value = false
		}
	}
}

onMounted(async () => {
	await loadExtensions()
	await fetchSchedule()
})
</script>
