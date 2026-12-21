<template>
	<div
		v-if="modelValue"
		role="dialog"
		aria-modal="true"
		data-testid="mob-shift-sheet"
		class="fixed inset-0 z-[10010] bg-gray-900/50 flex items-end justify-center"
		@click.self="closeSheet"
	>
		<div class="bg-white rounded-t-2xl w-full sm:max-w-xl sm:mx-auto max-h-[88vh] overflow-y-auto p-4 pb-6 flex flex-col gap-3 shadow-xl">
			<div class="flex items-center justify-between gap-2 pb-2 border-b border-gray-200">
				<div class="min-w-0">
					<h3 class="text-base font-bold text-gray-900 truncate">{{ shift?.shift_type || __("Shift Request") }}</h3>
					<p class="text-xs text-gray-500">
						{{ dayjs(date).format("DD/MM/YYYY") }}
						<span v-if="shift?.start_time"> &middot; {{ formatTime(shift.start_time) }} - {{ formatTime(shift.end_time) }}</span>
					</p>
				</div>
				<button type="button" data-testid="mob-shift-sheet-close" class="min-h-[44px] min-w-[44px] flex items-center justify-center rounded-lg text-gray-500 hover:bg-gray-100" :aria-label="__('Close')" @click="closeSheet">
					<FeatherIcon name="x" class="w-5 h-5" />
				</button>
			</div>

			<div class="grid grid-cols-2 gap-1.5">
				<button
					v-for="tab in MODE_TABS"
					:key="tab.id"
					type="button"
					:data-testid="`mob-shift-sheet-tab-${tab.id}`"
					class="min-h-[44px] px-2 rounded-lg border text-xs font-semibold transition"
					:class="mode === tab.id ? 'bg-gray-900 text-white border-gray-900' : 'bg-white text-gray-700 border-gray-300'"
					@click="mode = tab.id"
				>
					{{ tab.label }}
				</button>
			</div>

			<div v-if="hasDuplicatePending" role="alert" data-testid="mob-shift-sheet-duplicate-warning" class="rounded-lg bg-amber-50 border border-amber-300 p-3 text-xs text-amber-900 font-medium">
				{{ __("A pending request already exists for this date.") }}
			</div>

			<template v-if="mode === 'leave'">
				<label class="flex flex-col gap-1">
					<span class="text-xs font-semibold text-gray-700">{{ __("Leave Type") }} <span class="text-red-600">*</span></span>
					<select v-model="leaveType" data-testid="mob-shift-sheet-leave-type" class="min-h-[44px] rounded-lg border border-gray-300 px-3 text-sm bg-white">
						<option value="">{{ __("Select Leave Type") }}</option>
						<option v-for="lt in leaveTypeOptions" :key="lt" :value="lt">{{ __(lt, null, "Leave Type") }}</option>
					</select>
				</label>

				<label class="flex items-center gap-2.5 min-h-[44px] cursor-pointer select-none">
					<input v-model="hasMakeupShift" type="checkbox" data-testid="mob-shift-sheet-makeup-toggle" class="w-5 h-5 rounded border-gray-300 text-gray-900" />
					<span class="text-sm font-medium text-gray-800">{{ __("Has makeup shift") }}</span>
				</label>

				<div v-if="hasMakeupShift" class="grid grid-cols-1 gap-2">
					<label class="flex flex-col gap-1">
						<span class="text-xs font-semibold text-gray-700">{{ __("Makeup Date") }}</span>
						<input v-model="makeupDate" type="date" data-testid="mob-shift-sheet-makeup-date" class="min-h-[44px] rounded-lg border border-gray-300 px-2.5 text-sm bg-white" />
					</label>
					<div class="flex flex-col gap-1">
						<span class="text-xs font-semibold text-gray-700">{{ __("Makeup Shift") }}</span>
						<SearchableNativeSelect
							v-model="makeupShiftType"
							select-test-id="mob-shift-sheet-makeup-shift"
							search-test-id="mob-shift-sheet-makeup-shift-search"
							empty-test-id="mob-shift-sheet-makeup-shift-empty"
							:options="makeupShiftOptions"
							:placeholder-option="__('Select Shift Type')"
							:search-placeholder="__('Search shift type...')"
							:empty-message="__('No matching shift types')"
							:reset-key="selectResetKey"
						/>
					</div>
				</div>
			</template>

			<template v-else-if="mode === 'swap'">
				<label class="flex flex-col gap-1">
					<span class="text-xs font-semibold text-gray-700">{{ __("Colleague Date") }}</span>
					<input v-model="targetDate" type="date" data-testid="mob-shift-sheet-target-date" class="min-h-[44px] rounded-lg border border-gray-300 px-2.5 text-sm bg-white" />
				</label>

				<div class="flex flex-col gap-1">
					<span class="text-xs font-semibold text-gray-700">{{ __("Colleague") }} <span class="text-red-600">*</span></span>
					<input
						v-model="colleagueSearch"
						type="search"
						data-testid="mob-shift-sheet-colleague-search"
						:placeholder="__('Search colleague...')"
						class="min-h-[44px] rounded-lg border border-gray-300 px-3 text-sm bg-white"
					/>
					<label class="flex items-center gap-2 text-xs text-gray-700 min-h-[44px] cursor-pointer">
						<input
							v-model="includeOtherBranches"
							type="checkbox"
							data-testid="mob-shift-sheet-include-other-branches"
							class="w-4 h-4 rounded border-gray-300"
						/>
						<span>{{ __("Include other branches") }}</span>
					</label>
					<select v-model="targetEmployee" data-testid="mob-shift-sheet-target-employee" class="min-h-[44px] rounded-lg border border-gray-300 px-3 text-sm bg-white">
						<option value="">{{ __("Select employee...") }}</option>
						<option v-for="emp in filteredColleagues" :key="emp.name" :value="emp.name">
							{{ includeOtherBranches && emp.branch ? `${emp.employee_name || emp.name} (${emp.branch})` : emp.employee_name || emp.name }}
						</option>
					</select>
				</div>

				<p
					v-if="isCrossBranchSwap"
					data-testid="mob-shift-sheet-cross-branch-notice"
					class="text-xs text-blue-800 bg-blue-50 border border-blue-200 rounded-lg px-3 py-2"
				>
					{{ __("Cross-branch shift swap requires approval from both branch managers (2 steps).") }}
				</p>

				<label class="flex flex-col gap-1">
					<span class="text-xs font-semibold text-gray-700">{{ __("Colleague Shift") }} <span class="text-red-600">*</span></span>
					<select v-model="targetAssignment" data-testid="mob-shift-sheet-target-shift" class="min-h-[44px] rounded-lg border border-gray-300 px-2.5 text-sm bg-white">
						<option value="">{{ __("Select shift") }}</option>
						<option v-for="sa in targetShifts" :key="sa.name" :value="sa.name">{{ sa.shift_type }}</option>
					</select>
				</label>
				<p v-if="targetEmployee && !loadingTargetShifts && targetShifts.length === 0" data-testid="mob-shift-sheet-empty-colleague-shift" class="text-xs text-amber-700 bg-amber-50 border border-amber-200 rounded-lg px-3 py-2">
					{{ __("This colleague has no scheduled shift on the selected date.") }}
				</p>
			</template>

			<template v-else-if="mode === 'handover'">
				<div class="flex flex-col gap-1">
					<span class="text-xs font-semibold text-gray-700">{{ __("Handover to") }} <span class="text-red-600">*</span></span>
					<SearchableNativeSelect
						v-model="targetEmployee"
						select-test-id="mob-shift-sheet-handover-employee"
						search-test-id="mob-shift-sheet-handover-search"
						empty-test-id="mob-shift-sheet-handover-empty"
						:options="handoverOptions"
						:placeholder-option="__('Select employee...')"
						:search-placeholder="__('Search employee...')"
						:empty-message="__('No employees found')"
						:reset-key="selectResetKey"
					/>
					<span v-if="!loadingColleagues && freeColleagues.length === 0" class="text-xs text-gray-500">
						{{ __("No free colleagues available for this shift.") }}
					</span>
				</div>
			</template>

			<template v-else-if="mode === 'change_shift'">
				<div class="flex flex-col gap-1">
					<span class="text-xs font-semibold text-gray-700">{{ __("Proposed Shift") }} <span class="text-red-600">*</span></span>
					<SearchableNativeSelect
						v-model="newShiftType"
						select-test-id="mob-shift-sheet-new-shift"
						search-test-id="mob-shift-sheet-new-shift-search"
						empty-test-id="mob-shift-sheet-new-shift-empty"
						:options="changeShiftOptions"
						:placeholder-option="__('Select Shift Type')"
						:search-placeholder="__('Search shift type...')"
						:empty-message="__('No matching shift types')"
						:reset-key="selectResetKey"
					/>
				</div>
			</template>

			<div class="flex flex-col gap-1">
				<span class="text-xs font-semibold text-gray-700">{{ __("Approver") }}</span>
				<SearchableNativeSelect
					v-model="approver"
					select-test-id="mob-shift-sheet-approver"
					search-test-id="mob-shift-sheet-approver-search"
					empty-test-id="mob-shift-sheet-approver-empty"
					:options="approverOptions"
					:placeholder-option="__('Select approver')"
					:search-placeholder="__('Search approver...')"
					:empty-message="__('No matching approver')"
					:reset-key="selectResetKey"
				/>
			</div>

			<label class="flex flex-col gap-1">
				<span class="text-xs font-semibold text-gray-700">{{ __("Reason") }}</span>
				<textarea v-model="reason" rows="2" data-testid="mob-shift-sheet-reason" :placeholder="__('Enter reason...')" class="w-full rounded-lg border border-gray-300 p-2.5 text-sm bg-white"></textarea>
			</label>

			<div data-testid="mob-shift-sheet-summary" class="rounded-lg bg-blue-50 border border-blue-200 px-3 py-2.5 text-xs text-blue-950 font-medium leading-relaxed">
				{{ summaryLine }}
			</div>
			<p v-if="submitError" class="text-xs font-medium text-red-600 whitespace-pre-line">{{ submitError }}</p>

			<div class="flex items-center gap-2 pt-1">
				<Button
					variant="outline"
					data-testid="mob-shift-sheet-footer-close"
					class="min-h-[44px] flex-1 text-sm font-semibold"
					:disabled="submitting"
					@click="closeSheet"
				>
					{{ __("Close") }}
				</Button>
				<Button
					variant="solid"
					data-testid="mob-shift-sheet-submit"
					class="min-h-[44px] flex-1 text-sm font-semibold !bg-[#00873a] hover:!bg-[#006d2e] !text-white disabled:opacity-50"
					:loading="submitting"
					:disabled="submitting || hasDuplicatePending"
					@click="submitRequest"
				>
					{{ __("Submit Request") }}
				</Button>
			</div>
		</div>
	</div>
</template>

<script setup>
import { computed, inject, ref, watch } from "vue"
import { FeatherIcon, frappeRequest, toast } from "frappe-ui"
import { getExtensionMethod } from "@/data/extensions"
import { normalizeViText } from "@/utils/vietnameseSearch"
import SearchableNativeSelect from "./SearchableNativeSelect.vue"

const props = defineProps({
	modelValue: { type: Boolean, default: false },
	date: { type: String, default: "" },
	shift: { type: Object, default: null },
	initialMode: { type: String, default: "leave" },
})
const emit = defineEmits(["update:modelValue", "submitted"])

const __ = inject("$translate")
const dayjs = inject("$dayjs")
const employee = inject("$employee")

const mode = ref(props.initialMode || "leave")
const leaveType = ref("")
const hasMakeupShift = ref(false)
const makeupDate = ref("")
const makeupShiftType = ref("")
const targetEmployee = ref("")
const targetDate = ref("")
const targetAssignment = ref("")
const newShiftType = ref("")
const approver = ref("")
const reason = ref("")
const submitting = ref(false)
const submitError = ref("")

const leaveTypeOptions = ref([])
const shiftTypeOptions = ref([])
const leaveApprovers = ref([])
const shiftApprovers = ref([])
const colleagueOptions = ref([])
const colleagueSearch = ref("")
const includeOtherBranches = ref(false)
const freeColleagues = ref([])
const targetShifts = ref([])
const loadingColleagues = ref(false)
const loadingTargetShifts = ref(false)
let targetShiftReqId = 0
const pendingLeaveExists = ref(false)
const pendingShiftExists = ref(false)

const filteredColleagues = computed(() => {
	const q = normalizeViText(colleagueSearch.value)
	if (!q) return colleagueOptions.value
	return colleagueOptions.value.filter(
		(e) =>
			e.name === targetEmployee.value ||
			normalizeViText(e.employee_name).includes(q) ||
			normalizeViText(e.name).includes(q)
	)
})

const selectResetKey = computed(() => `${props.modelValue}-${mode.value}`)

const MODE_TABS = computed(() => [
	{ id: "leave", label: __("Leave") },
	{ id: "swap", label: __("Shift Swap") },
	{ id: "handover", label: __("Handover") },
	{ id: "change_shift", label: __("Change Shift") },
])
const activeApprovers = computed(() => (mode.value === "leave" ? leaveApprovers.value : shiftApprovers.value))
const availableChangeShiftTypes = computed(() => shiftTypeOptions.value.filter((st) => st.name !== props.shift?.shift_type))
const makeupShiftOptions = computed(() =>
	shiftTypeOptions.value.map((st) => ({ value: st.name, label: st.name, searchText: st.name }))
)
const handoverOptions = computed(() =>
	freeColleagues.value.map((emp) => ({
		value: emp.name,
		label: emp.employee_name || emp.name,
		searchText: `${emp.employee_name || ""} ${emp.name || ""}`,
	}))
)
const changeShiftOptions = computed(() =>
	availableChangeShiftTypes.value.map((st) => ({ value: st.name, label: st.name, searchText: st.name }))
)
const approverOptions = computed(() =>
	activeApprovers.value.map((ap) => ({
		value: ap.name,
		label: ap.full_name || ap.name,
		searchText: `${ap.full_name || ""} ${ap.name || ""}`,
	}))
)
const hasDuplicatePending = computed(() => (mode.value === "leave" ? pendingLeaveExists.value : pendingShiftExists.value))
const isCrossBranchSwap = computed(() => {
	if (mode.value !== "swap" || !targetEmployee.value) return false
	// The server asks for two approvals when the two employees' own branches differ, wherever the shift is worked.
	const ownBranch = employee.data?.branch || ""
	if (!ownBranch) return false
	const selectedCol = colleagueOptions.value.find((e) => e.name === targetEmployee.value)
	const otherBranch = selectedCol?.branch || ""
	return Boolean(otherBranch && otherBranch !== ownBranch)
})

const summaryLine = computed(() => {
	const meName = employee.data?.employee_name || employee.data?.name || __("You")
	const d = props.date ? dayjs(props.date).format("DD/MM/YYYY") : ""
	const st = props.shift?.shift_type || __("Shift")
	const ownBranch = props.shift?.branch || props.shift?.custom_work_branch || employee.data?.branch || ""
	const selectedApprover = activeApprovers.value.find((a) => a.name === approver.value)
	const approverLabel = selectedApprover
		? selectedApprover.full_name || selectedApprover.name
		: ownBranch
			? __("Branch manager of {0}", [ownBranch])
			: __("Branch manager")

	if (mode.value === "leave") {
		const leaveLabel = leaveType.value ? __(leaveType.value, null, "Leave Type") : __("Leave")
		if (hasMakeupShift.value && makeupDate.value) {
			return __(
				"{0} requests {1} for shift {2} on {3} with makeup shift {4} on {5}, sent to {6} for approval.",
				[
					meName,
					leaveLabel,
					st,
					d,
					makeupShiftType.value || "...",
					dayjs(makeupDate.value).format("DD/MM/YYYY"),
					approverLabel,
				]
			)
		}
		return __("{0} requests {1} for shift {2} on {3}, sent to {4} for approval.", [
			meName,
			leaveLabel,
			st,
			d,
			approverLabel,
		])
	}
	if (mode.value === "swap") {
		const col = colleagueOptions.value.find((e) => e.name === targetEmployee.value)
		const colShift = targetShifts.value.find((s) => s.name === targetAssignment.value)
		const colDate = targetDate.value ? dayjs(targetDate.value).format("DD/MM/YYYY") : d
		return __("{0} requests to swap shift {1} ({2}) with {3}'s shift {4} ({5}), sent to {6} for approval.", [
			meName,
			st,
			d,
			col?.employee_name || targetEmployee.value || "...",
			colShift?.shift_type || "...",
			colDate,
			approverLabel,
		])
	}
	if (mode.value === "handover") {
		const col = freeColleagues.value.find((e) => e.name === targetEmployee.value)
		return __("{0} requests to hand over shift {1} on {2} to {3}, sent to {4} for approval.", [
			meName,
			st,
			d,
			col?.employee_name || targetEmployee.value || "...",
			approverLabel,
		])
	}
	return __("{0} requests to change shift {1} on {2} to {3}, sent to {4} for approval.", [
		meName,
		st,
		d,
		newShiftType.value || "...",
		approverLabel,
	])
})

const formatTime = (t) => String(t || "").split(":").slice(0, 2).join(":")
const closeSheet = () => emit("update:modelValue", false)

function resetForm() {
	mode.value = props.initialMode || "leave"
	leaveType.value = ""
	hasMakeupShift.value = false
	makeupDate.value = ""
	makeupShiftType.value = ""
	targetEmployee.value = ""
	colleagueSearch.value = ""
	includeOtherBranches.value = false
	targetDate.value = props.date || ""
	targetAssignment.value = ""
	newShiftType.value = ""
	reason.value = ""
	submitError.value = ""
	targetShifts.value = []
	approver.value = activeApprovers.value[0]?.name || ""
}

let initDataReqId = 0
let duplicateReqId = 0
let swapColleaguesReqId = 0

async function loadSwapColleagues() {
	if (!props.modelValue || !employee.data?.name) return
	const reqId = ++swapColleaguesReqId
	const empName = employee.data.name
	const swapColleaguesMethod = getExtensionMethod("mobile_attendance", "swap_colleagues_method")
	const workBranch = props.shift?.branch || props.shift?.custom_work_branch || employee.data?.branch
	const swapParams = includeOtherBranches.value
		? { include_other_branches: 1 }
		: workBranch
			? { branch: workBranch }
			: {}
	if (targetDate.value) {
		swapParams.on_date = targetDate.value
	}
	try {
		const res = swapColleaguesMethod
			? await frappeRequest({
					url: `/api/method/${swapColleaguesMethod}`,
					params: swapParams,
			  })
			: await frappeRequest({ url: "/api/method/hrms.api.get_all_employees" })
		if (reqId !== swapColleaguesReqId) return
		const all = res?.message || res || []
		const nextColleagues = swapColleaguesMethod
			? all
			: all.filter(
					(e) =>
						e.status === "Active" &&
						e.name !== empName &&
						(includeOtherBranches.value || !workBranch || !e.branch || e.branch === workBranch)
				)
		colleagueOptions.value = nextColleagues
		if (targetEmployee.value && !nextColleagues.some((e) => e.name === targetEmployee.value)) {
			targetEmployee.value = ""
			targetAssignment.value = ""
			targetShifts.value = []
		}
	} catch {
		if (reqId === swapColleaguesReqId) colleagueOptions.value = []
	}
}

async function loadInitialData() {
	if (!props.modelValue || !props.date || !employee.data?.name) return
	const reqId = ++initDataReqId
	const empName = employee.data.name
	const targetDateStr = props.date
	const [ltRes, laRes, saRes, stRes] = await Promise.allSettled([
		frappeRequest({ url: "/api/method/hrms.api.get_leave_types", params: { employee: empName, date: targetDateStr } }),
		frappeRequest({ url: "/api/method/hrms.api.get_leave_approval_details", params: { employee: empName } }),
		frappeRequest({ url: "/api/method/hrms.api.get_shift_request_approvers", params: { employee: empName } }),
		frappeRequest({ url: "/api/method/frappe.client.get_list", params: { doctype: "Shift Type", fields: JSON.stringify(["name"]), limit_page_length: 100 } }),
		loadSwapColleagues(),
		checkDuplicates(empName, targetDateStr),
	])
	if (reqId !== initDataReqId) return
	if (ltRes.status === "fulfilled") {
		leaveTypeOptions.value = ltRes.value?.message || ltRes.value || []
		if (!leaveType.value && leaveTypeOptions.value.length) leaveType.value = leaveTypeOptions.value[0]
	}
	if (laRes.status === "fulfilled") leaveApprovers.value = (laRes.value?.message || laRes.value || {}).department_approvers || []
	if (saRes.status === "fulfilled") shiftApprovers.value = saRes.value?.message || saRes.value || []
	if (stRes.status === "fulfilled") shiftTypeOptions.value = stRes.value?.message || stRes.value || []
	if (!approver.value || !activeApprovers.value.some((a) => a.name === approver.value)) {
		approver.value = activeApprovers.value[0]?.name || ""
	}
}

async function checkDuplicates(empName, dateStr) {
	const reqId = ++duplicateReqId
	pendingLeaveExists.value = false
	pendingShiftExists.value = false
	try {
		const [lRes, sRes] = await Promise.all([
			frappeRequest({
				url: "/api/method/frappe.client.get_list",
				params: { doctype: "Leave Application", fields: JSON.stringify(["name"]), filters: JSON.stringify([["employee", "=", empName], ["docstatus", "=", 0], ["status", "=", "Open"], ["from_date", "<=", dateStr], ["to_date", ">=", dateStr]]), limit_page_length: 1 },
			}),
			frappeRequest({
				url: "/api/method/frappe.client.get_list",
				params: { doctype: "Shift Request", fields: JSON.stringify(["name"]), filters: JSON.stringify([["employee", "=", empName], ["docstatus", "=", 0], ["status", "not in", ["Rejected", "Cancelled"]], ["from_date", "<=", dateStr], ["to_date", ">=", dateStr]]), limit_page_length: 1 },
			}),
		])
		if (reqId !== duplicateReqId) return
		pendingLeaveExists.value = (lRes?.message || lRes || []).length > 0
		pendingShiftExists.value = (sRes?.message || sRes || []).length > 0
	} catch {
		// Server validation remains authoritative if list query is restricted.
	}
}

async function loadFreeColleagues() {
	const method = getExtensionMethod("mobile_attendance", "free_colleagues_method")
	if (!method || !props.date || !props.shift?.shift_type) {
		freeColleagues.value = colleagueOptions.value
		return
	}
	loadingColleagues.value = true
	try {
		const res = await frappeRequest({
			url: `/api/method/${method}`,
			params: { date: props.date, shift_type: props.shift.shift_type, branch: props.shift.custom_work_branch || employee.data?.branch },
		})
		freeColleagues.value = res?.message ?? res ?? []
	} catch {
		freeColleagues.value = []
	} finally {
		loadingColleagues.value = false
	}
}

async function loadTargetShifts() {
	const reqId = ++targetShiftReqId
	targetAssignment.value = ""
	targetShifts.value = []
	if (!targetEmployee.value || !targetDate.value) {
		loadingTargetShifts.value = false
		return
	}
	const customMethod = getExtensionMethod("mobile_attendance", "employee_assignments_method")
	loadingTargetShifts.value = true
	try {
		let rows = []
		if (customMethod) {
			const res = await frappeRequest({ url: `/api/method/${customMethod}`, params: { employee: targetEmployee.value, date: targetDate.value } })
			rows = res?.message ?? res ?? []
		} else {
			const res = await frappeRequest({ url: "/api/method/hrms.api.get_shifts", params: { employee: targetEmployee.value } })
			const allRows = res?.message ?? res ?? []
			rows = allRows.filter((r) => r.start_date <= targetDate.value && (!r.end_date || r.end_date >= targetDate.value))
		}
		if (reqId !== targetShiftReqId) return
		targetShifts.value = rows
		if (targetShifts.value.length === 1) targetAssignment.value = targetShifts.value[0].name
	} catch {
		if (reqId !== targetShiftReqId) return
		targetShifts.value = []
	} finally {
		if (reqId === targetShiftReqId) {
			loadingTargetShifts.value = false
		}
	}
}

watch(() => [props.modelValue, props.date, props.shift?.name], ([open]) => {
	if (open) {
		mode.value = "leave"
		resetForm()
		loadInitialData()
	}
})
watch(mode, (val) => {
	submitError.value = ""
	approver.value = activeApprovers.value[0]?.name || ""
	if (val === "handover") loadFreeColleagues()
})
watch(targetDate, () => {
	if (props.modelValue && mode.value === "swap") {
		loadSwapColleagues()
		loadTargetShifts()
	}
})
watch(targetEmployee, () => {
	if (mode.value === "swap") loadTargetShifts()
})
watch(includeOtherBranches, () => {
	if (props.modelValue && mode.value === "swap") {
		targetEmployee.value = ""
		targetAssignment.value = ""
		targetShifts.value = []
		loadSwapColleagues()
	}
})

function buildPayload() {
	if (mode.value === "leave") {
		if (!leaveType.value) return { error: __("Leave Type is required.") }
		if (hasMakeupShift.value && (!makeupDate.value || !makeupShiftType.value)) {
			return { error: __("Makeup date and shift type are required.") }
		}
		return {
			doc: {
				doctype: "Leave Application",
				employee: employee.data.name,
				leave_type: leaveType.value,
				from_date: props.date,
				to_date: props.date,
				leave_approver: approver.value || undefined,
				description: reason.value.trim(),
				custom_has_makeup_shift: hasMakeupShift.value ? 1 : 0,
				...(hasMakeupShift.value ? { custom_makeup_date: makeupDate.value, custom_makeup_shift_type: makeupShiftType.value } : {}),
			},
		}
	}
	const doc = {
		doctype: "Shift Request",
		employee: employee.data.name,
		from_date: props.date,
		to_date: props.date,
		custom_source_assignment: props.shift?.name,
		approver: approver.value || undefined,
		custom_reason: reason.value.trim() || undefined,
	}
	if (mode.value === "swap") {
		if (!targetEmployee.value || !targetAssignment.value) return { error: __("Choose the colleague's shift and its date.") }
		return { doc: { ...doc, custom_request_type: "Swap", custom_target_employee: targetEmployee.value, custom_target_date: targetDate.value, custom_target_assignment: targetAssignment.value } }
	}
	if (mode.value === "handover") {
		if (!targetEmployee.value) return { error: __("Choose the recipient or colleague.") }
		return { doc: { ...doc, custom_request_type: "Handover", custom_target_employee: targetEmployee.value } }
	}
	if (!newShiftType.value) return { error: __("Shift Type is required.") }
	return { doc: { ...doc, custom_request_type: "Change Shift", shift_type: newShiftType.value } }
}

function formatErrorMessage(err, fallback) {
	const raw =
		Array.isArray(err?.messages) && err.messages.length > 0
			? err.messages
					.map((m) => (typeof m === "string" ? m : m?.message))
					.filter(Boolean)
					.join("\n")
			: err?.message || ""
	if (!raw) return fallback
	const text = String(raw)
	if (typeof DOMParser !== "undefined") {
		const parsed = new DOMParser().parseFromString(text, "text/html")
		parsed.querySelectorAll("script, style, iframe, object, embed").forEach((el) => el.remove())
		parsed.querySelectorAll("br").forEach((el) => el.replaceWith(parsed.createTextNode("\n")))
		const plain = (parsed.body?.textContent || "")
			.replace(/[^\S\n]+/g, " ")
			.replace(/\n{3,}/g, "\n\n")
			.trim()
		return plain || fallback
	}
	const plain = text
		.replace(/<br\s*\/?>/gi, "\n")
		.replace(/<[^>]+>/g, " ")
		.replace(/[^\S\n]+/g, " ")
		.replace(/\n{3,}/g, "\n\n")
		.trim()
	return plain || fallback
}

async function submitRequest() {
	if (hasDuplicatePending.value || submitting.value) return
	submitError.value = ""
	const built = buildPayload()
	if (built.error) return (submitError.value = built.error)
	submitting.value = true
	try {
		const submitLeaveMethod =
			mode.value === "leave" ? getExtensionMethod("mobile_requests", "submit_leave_method") : null
		let submittedFlag = true
		if (submitLeaveMethod) {
			const res = await frappeRequest({
				url: `/api/method/${submitLeaveMethod}`,
				method: "POST",
				params: { doc: JSON.stringify(built.doc) },
			})
			const payload = res?.message ?? res ?? {}
			if (payload && payload.submitted === false) {
				submittedFlag = false
			}
		} else {
			await frappeRequest({
				url: "/api/method/frappe.client.insert",
				method: "POST",
				params: { doc: JSON.stringify(built.doc) },
			})
		}
		toast({
			title: submittedFlag ? __("Success") : __("Saved as Draft"),
			text: submittedFlag
				? __("Request submitted.")
				: __("Leave saved as Draft because your account lacks submission permission. Contact HR."),
			icon: submittedFlag ? "check-circle" : "alert-circle",
			position: "bottom-center",
			iconClasses: submittedFlag ? "text-green-500" : "text-amber-500",
		})
		resetForm()
		closeSheet()
		emit("submitted")
	} catch (err) {
		submitError.value = formatErrorMessage(err, __("Request failed."))
		if (employee.data?.name && props.date) {
			await checkDuplicates(employee.data.name, props.date)
		}
	} finally {
		submitting.value = false
	}
}
</script>
