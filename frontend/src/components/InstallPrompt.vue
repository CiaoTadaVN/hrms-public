<template>
	<!-- Install PWA dialog -->
	<Dialog v-model="showDialog">
		<template #body-title>
			<h2 class="text-lg font-bold">{{ __("Install Frappe HR") }} </h2>
		</template>
		<template #body-content>
			<p>{{ __("Get the app on your device for easy access & a better experience!") }} </p>
		</template>
		<template #actions>
			<Button variant="solid" @click="() => install()" class="py-5 w-full">
				<template #prefix><FeatherIcon name="download" class="w-4" /></template>
				{{ __("Install") }}
			</Button>
		</template>
	</Dialog>

	<!-- iOS installation info message -->
	<Popover :show="iosInstallMessage" placement="bottom">
		<template #body>
			<div
				class="mt-[calc(100vh-15rem)] flex flex-col gap-3 mx-2 rounded py-5 bg-blue-100 drop-shadow-xl"
			>
				<div
					class="flex flex-row text-center items-center justify-between mb-1 px-3"
				>
					<span class="text-base text-gray-900 font-bold">
						{{ __("Install Frappe HR") }}
					</span>
					<span class="inline-flex items-baseline">
						<FeatherIcon
							name="x"
							class="ml-auto h-4 w-4 text-gray-700"
							@click="dismissIosPrompt"
						/>
					</span>
				</div>
				<div class="text-xs text-gray-800 px-3">
					<span class="flex flex-col gap-2">
						<span>
							{{ __("Get the app on your iPhone for easy access & a better experience") }}
						</span>
						<span class="inline-flex items-start whitespace-nowrap">
							<span>Tap&nbsp;</span>
							<FeatherIcon name="share" class="h-4 w-4 text-blue-600" />
							<span>&nbsp;and then "Add to Home Screen"</span>
						</span>
					</span>
				</div>
			</div>
		</template>
	</Popover>
</template>

<script setup>
import { onBeforeUnmount, ref, watch } from "vue"

import { Dialog, Popover, FeatherIcon } from "frappe-ui"

const DISMISS_KEY = "hrms_pwa_install_dismissed_at"
const DISMISS_TTL_MS = 30 * 24 * 60 * 60 * 1000
let dismissedInMemory = false

function isDismissed() {
	if (dismissedInMemory) return true
	try {
		const raw = window.localStorage?.getItem(DISMISS_KEY)
		if (!raw) return false
		const ts = Number(raw)
		return Number.isFinite(ts) && Date.now() - ts < DISMISS_TTL_MS
	} catch {
		return false
	}
}

function markDismissed() {
	dismissedInMemory = true
	try {
		window.localStorage?.setItem(DISMISS_KEY, String(Date.now()))
	} catch {
		// ignore storage restriction
	}
}

// Initialize deferredPrompt for use later to show browser install prompt.
const deferredPrompt = ref(null)
const showDialog = ref(false)
const iosInstallMessage = ref(false)

const isIos = () => {
	// Detects if device is on iOS
	const userAgent = window.navigator.userAgent.toLowerCase()
	return /iphone|ipad|ipod/.test(userAgent)
}

// Detects if device is in standalone mode
const isInStandaloneMode = () =>
	"standalone" in window.navigator && window.navigator.standalone

// Checks if should display install popup notification (only on Home route):
const isHomeRoute = () =>
	typeof window !== "undefined" &&
	(window.location.pathname === "/hrms" ||
		window.location.pathname === "/hrms/" ||
		window.location.pathname === "/hrms/home")

if (isIos() && !isInStandaloneMode() && !isDismissed() && isHomeRoute()) {
	iosInstallMessage.value = true
}

function dismissIosPrompt() {
	iosInstallMessage.value = false
	markDismissed()
}

function onBeforeInstallPrompt(e) {
	e.preventDefault()
	deferredPrompt.value = e
	if (isDismissed() || !isHomeRoute()) return
	if (isIos() && !isInStandaloneMode()) {
		iosInstallMessage.value = true
	} else {
		showDialog.value = true
	}
}

function onAppInstalled() {
	showDialog.value = false
	deferredPrompt.value = null
	markDismissed()
}

watch(showDialog, (val, prev) => {
	if (prev && !val) {
		markDismissed()
	}
})

window.addEventListener("beforeinstallprompt", onBeforeInstallPrompt)
window.addEventListener("appinstalled", onAppInstalled)

onBeforeUnmount(() => {
	window.removeEventListener("beforeinstallprompt", onBeforeInstallPrompt)
	window.removeEventListener("appinstalled", onAppInstalled)
})

async function install() {
	deferredPrompt.value?.prompt()
	showDialog.value = false
	markDismissed()
}
</script>
