import { createDocumentResource } from "frappe-ui"

import dayjs from "@/utils/dayjs"
import { translate as __ } from "@/plugins/translationsPlugin"

const settings = createDocumentResource({
	doctype: "System Settings",
	name: "System Settings",
	auto: false,
})

export const formatCurrency = (value, currency) => {
	if (!currency) return value

	// hack: if value contains a space, it is already formatted
	if (value?.toString().trim().includes(" ")) return value

	const locale = settings.doc?.country == "India" ? "en-IN" : settings.doc?.language

	const formatter = Intl.NumberFormat(locale, {
		style: "currency",
		currency: currency,
		trailingZeroDisplay: "stripIfInteger",
		currencyDisplay: "narrowSymbol",
	})
	return (
		formatter
			.format(value)
			// add space between the digits and symbol
			.replace(/^(\D+)/, "$1 ")
			// remove extra spaces if any (added by some browsers)
			.replace(/\s+/, " ")
	)
}

export const formatTimestamp = (timestamp) => {
	const formattedTime = dayjs(timestamp).format("HH:mm")

	if (dayjs(timestamp).isToday()) return formattedTime
	else if (dayjs(timestamp).isYesterday()) return __("{0} yesterday", [formattedTime])
	else if (dayjs(timestamp).isSame(dayjs(), "year"))
		return __("{0} on {1}", [formattedTime, dayjs(timestamp).format("DD/MM")])

	return __("{0} on {1}", [formattedTime, dayjs(timestamp).format("DD/MM/YYYY")])
}

const NETWORK_ERROR_RE =
	/(failed to fetch|load failed|networkerror\b|the internet connection appears to be offline|network connection was lost|network request failed|err_internet_disconnected|fetch failed)/i

export const isNetworkError = (err) => {
	if (!err) return false
	if (
		Array.isArray(err.messages) &&
		err.messages.some((m) => (typeof m === "string" ? m.trim() : Boolean(m)))
	) {
		return false
	}
	if (
		err?.exc_type ||
		err?.response ||
		(typeof err?.httpStatus === "number" && err.httpStatus > 0)
	) {
		return false
	}
	const msg = typeof err === "string" ? err : String(err?.message || "")
	if (NETWORK_ERROR_RE.test(msg.trim())) return true
	if (
		typeof navigator !== "undefined" &&
		navigator.onLine === false &&
		!err?.httpStatus &&
		!err?.status
	) {
		return true
	}
	return false
}
