<template>
	<ListItem
		data-testid="mob-attendance-request-item"
		:isTeamRequest="props.isTeamRequest"
		:employee="props.doc.employee"
		:employeeName="props.doc.employee_name"
	>
		<template #left>
			<AttendanceIcon class="h-5 w-5 text-gray-500" />
			<div class="flex flex-col items-start gap-1.5">
				<div class="text-base font-normal text-gray-800">
					{{ __(props.doc.reason) }}
				</div>
				<div class="text-xs font-normal text-gray-500">
					<span>{{ formattedDates }}</span>
					<span v-if="props.doc.to_date">
						<span class="whitespace-pre"> &middot; </span>
						<span class="whitespace-nowrap">{{
							__("{0}d", [props.doc.total_attendance_days || getTotalDays(props.doc)])
						}}</span>
					</span>
				</div>
			</div>
		</template>
		<template #right>
			<Badge
				variant="outline"
				:theme="colorMap[status] || 'gray'"
				:label="__(status, null, 'Attendance Request')"
				size="md"
			/>
			<FeatherIcon name="chevron-right" class="h-5 w-5 text-gray-500" />
		</template>
	</ListItem>
</template>

<script setup>
import { computed, inject } from "vue"
import { Badge, FeatherIcon } from "frappe-ui"

import ListItem from "@/components/ListItem.vue"
import AttendanceIcon from "@/components/icons/AttendanceIcon.vue"
import { getDates, getTotalDays } from "@/data/attendance"

const __ = inject("$translate")
const dayjs = inject("$dayjs")

const props = defineProps({
	doc: {
		type: Object,
		required: true,
	},
	isTeamRequest: {
		type: Boolean,
		default: false,
	},
	workflowStateField: {
		type: String,
		required: false,
	},
})

const status = computed(() => {
	if (props.workflowStateField) return props.doc[props.workflowStateField]
	return props.doc.docstatus ? "Submitted" : "Draft"
})

const formattedDates = computed(() => {
	if (props.doc.from_date) {
		const fromStr = dayjs(props.doc.from_date).format("DD/MM")
		if (!props.doc.to_date) return `${fromStr} - ${__("Ongoing")}`
		const toStr = dayjs(props.doc.to_date).format("DD/MM")
		return fromStr === toStr ? fromStr : `${fromStr} - ${toStr}`
	}
	return props.doc.attendance_dates || getDates(props.doc)
})

const colorMap = {
	Draft: "gray",
	Submitted: "blue",
}
</script>
