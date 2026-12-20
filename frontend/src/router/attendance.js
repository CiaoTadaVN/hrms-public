import { getExtensionMethod, isModuleHidden, loadExtensions } from "@/data/extensions"

async function guardRetiredAttendanceRequest(fallbackRouteName) {
	await loadExtensions()
	if (isModuleHidden("AttendanceRequests")) {
		return { name: fallbackRouteName, replace: true }
	}
}

async function guardLegacyShiftRequestForm(to) {
	await loadExtensions()
	if (
		getExtensionMethod("mobile_attendance", "employee_assignments_method") ||
		getExtensionMethod("mobile_attendance", "swap_colleagues_method") ||
		getExtensionMethod("mobile_requests", "detail_method")
	) {
		return { name: "ShiftChangeStandaloneView", query: to.query, replace: true }
	}
}

const routes = [
	{
		name: "AttendanceRequestListView",
		path: "/attendance-requests",
		beforeEnter: () => guardRetiredAttendanceRequest("RequestsHubView"),
		component: () => import("@/views/attendance/AttendanceRequestList.vue"),
	},
	{
		name: "AttendanceRequestFormView",
		path: "/attendance-requests/new",
		beforeEnter: () => guardRetiredAttendanceRequest("AttendanceCorrectionFormView"),
		component: () => import("@/views/attendance/AttendanceRequestForm.vue"),
	},
	{
		name: "AttendanceRequestDetailView",
		path: "/attendance-requests/:id",
		props: true,
		beforeEnter: () => guardRetiredAttendanceRequest("RequestsHubView"),
		component: () => import("@/views/attendance/AttendanceRequestForm.vue"),
	},
	{
		name: "ShiftRequestListView",
		path: "/shift-requests",
		component: () => import("@/views/attendance/ShiftRequestList.vue"),
	},
	{
		name: "ShiftChangeStandaloneView",
		path: "/shift-change/new",
		component: () => import("@/views/attendance/ShiftChangeStandaloneView.vue"),
	},
	{
		name: "ShiftRequestFormView",
		path: "/shift-requests/new",
		beforeEnter: guardLegacyShiftRequestForm,
		component: () => import("@/views/attendance/ShiftRequestForm.vue"),
	},
	{
		name: "ShiftRequestDetailView",
		path: "/shift-requests/:id",
		props: true,
		component: () => import("@/views/attendance/ShiftRequestForm.vue"),
	},
	{
		name: "ShiftAssignmentListView",
		path: "/shift-assignments",
		component: () => import("@/views/attendance/ShiftAssignmentList.vue"),
	},
	{
		name: "ShiftAssignmentFormView",
		path: "/shift-assignments/new",
		component: () => import("@/views/attendance/ShiftAssignmentForm.vue"),
	},
	{
		name: "ShiftAssignmentDetailView",
		path: "/shift-assignments/:id",
		props: true,
		component: () => import("@/views/attendance/ShiftAssignmentForm.vue"),
	},
	{
		name: "EmployeeCheckinListView",
		path: "/employee-checkins",
		component: () => import("@/views/attendance/EmployeeCheckinList.vue"),
	},
	{
		name: "AttendanceHistoryView",
		path: "/attendance/history",
		component: () => import("@/views/attendance/AttendanceHistory.vue"),
	},
	{
		name: "AttendanceCorrectionFormView",
		path: "/attendance/correction/new",
		component: () => import("@/views/attendance/AttendanceCorrectionForm.vue"),
	},
	{
		name: "InnoAttendanceCorrectionDetailView",
		path: "/attendance/correction/:name",
		props: true,
		component: () => import("@/views/attendance/AttendanceCorrectionDetail.vue"),
	},
]

export default routes
