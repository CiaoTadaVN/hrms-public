import dayjs from "dayjs"
import "dayjs/locale/vi"
import updateLocale from "dayjs/plugin/updateLocale"
import localizedFormat from "dayjs/plugin/localizedFormat"
import relativeTime from "dayjs/plugin/relativeTime"
import isToday from "dayjs/plugin/isToday"
import isYesterday from "dayjs/plugin/isYesterday"
import isBetween from "dayjs/plugin/isBetween"

dayjs.extend(updateLocale)
dayjs.extend(localizedFormat)
dayjs.extend(relativeTime)
dayjs.extend(isToday)
dayjs.extend(isYesterday)
dayjs.extend(isBetween)

const bootLang =
	typeof window !== "undefined"
		? window.frappe?.boot?.lang || document.documentElement?.lang || ""
		: ""
if (String(bootLang).toLowerCase().startsWith("vi")) {
	dayjs.locale("vi")
}

export default dayjs
