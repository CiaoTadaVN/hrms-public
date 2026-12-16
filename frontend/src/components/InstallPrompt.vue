<template>
	<!-- Install PWA dialog -->
	<Dialog v-model="visibleDialog">
		<template #body-title>
			<h2 class="text-lg font-bold" data-install-prompt-dialog="1">{{ __("Add app to Home Screen") }}</h2>
		</template>
		<template #body-content>
			<p>{{ __("Get the app on your device for easy access & a better experience!") }}</p>
		</template>
		<template #actions>
			<Button variant="solid" @click="() => install()" class="py-5 w-full">
				<template #prefix><FeatherIcon name="download" class="w-4" /></template>
				{{ __("Add to Home Screen") }}
			</Button>
		</template>
	</Dialog>

	<!-- iOS installation info banner -->
	<Teleport to="body">
		<div
			v-if="visibleIosPrompt"
			role="region"
			:aria-label="__('Add app to Home Screen')"
			data-testid="mob-ios-install-prompt"
			class="fixed inset-x-2 bottom-[calc(4.5rem+env(safe-area-inset-bottom))] z-[100] sm:max-w-md sm:mx-auto flex flex-col gap-3 rounded-lg py-4 bg-blue-100 drop-shadow-xl"
		>
			<div class="flex flex-row items-center justify-between px-3">
				<span class="text-base text-gray-900 font-bold">
					{{ __("Add app to Home Screen") }}
				</span>
				<button
					type="button"
					class="min-h-[44px] min-w-[44px] -mr-2 -my-2 flex items-center justify-center rounded-lg text-gray-700 hover:bg-blue-200/50"
					:aria-label="__('Close')"
					@click="dismissIosPrompt"
				>
					<FeatherIcon name="x" class="h-4 w-4" />
				</button>
			</div>
			<div class="text-xs text-gray-800 px-3">
				<span class="flex flex-col gap-2">
					<span>
						{{ __("Get the app on your iPhone for easy access & a better experience") }}
					</span>
					<span class="inline-flex flex-wrap items-center gap-1">
						<span>{{ __("Tap") }}</span>
						<FeatherIcon name="share" class="h-4 w-4 text-blue-600 inline-block shrink-0" />
						<span>{{ __('and then "Add to Home Screen"') }}</span>
					</span>
				</span>
			</div>
		</div>
	</Teleport>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue"
import { useRoute } from "vue-router"

import { Dialog, FeatherIcon } from "frappe-ui"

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

const route = useRoute()

// Initialize deferredPrompt for use later to show browser install prompt.
const deferredPrompt = ref(null)
const showDialog = ref(false)
const iosInstallMessage = ref(false)
const hasOpenModal = ref(false)
let isPresentingIonicOverlay = false
let modalObserver = null
let modalSyncRaf = null

function disconnectModalObserver() {
	if (modalSyncRaf !== null && typeof cancelAnimationFrame === "function") {
		cancelAnimationFrame(modalSyncRaf)
		modalSyncRaf = null
	}
	modalObserver?.disconnect()
	modalObserver = null
}

function markDismissed() {
	dismissedInMemory = true
	disconnectModalObserver()
	try {
		window.localStorage?.setItem(DISMISS_KEY, String(Date.now()))
	} catch {
		// ignore storage restriction
	}
}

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

const isHome = computed(() => {
	if (route?.name) {
		return route.name === "Home"
	}
	return route?.path === "/home" || route?.path === "/" || isHomeRoute()
})

const visibleIosPrompt = computed(
	() => iosInstallMessage.value && isHome.value && !hasOpenModal.value
)

const visibleDialog = computed({
	get: () => showDialog.value && isHome.value && !hasOpenModal.value,
	set: (val) => {
		if (!val) {
			if (!isHome.value || hasOpenModal.value) return
			showDialog.value = false
			markDismissed()
		}
	},
})

function isElementVisibleModal(el) {
	if (!el) return false
	if (el.hasAttribute("data-install-prompt-dialog") || el.querySelector?.("[data-install-prompt-dialog]")) {
		return false
	}
	if (el.tagName === "ION-MODAL" || el.tagName === "ION-ACTION-SHEET" || el.tagName === "ION-ALERT") {
		return (
			el.classList.contains("show-modal") ||
			(!el.classList.contains("overlay-hidden") &&
				el.getAttribute("aria-hidden") !== "true" &&
				window.getComputedStyle(el).display !== "none")
		)
	}
	return window.getComputedStyle(el).display !== "none"
}

function syncModalState() {
	if (typeof document === "undefined") {
		hasOpenModal.value = false
		return
	}
	const candidates = document.querySelectorAll(
		"ion-modal, ion-action-sheet, ion-alert, [role='dialog'][aria-modal='true']"
	)
	const anyVisible = Array.from(candidates).some(isElementVisibleModal)
	hasOpenModal.value = isPresentingIonicOverlay || anyVisible
}

function scheduleModalSync() {
	if (typeof requestAnimationFrame !== "function") {
		syncModalState()
		return
	}
	if (modalSyncRaf !== null) return
	modalSyncRaf = requestAnimationFrame(() => {
		modalSyncRaf = null
		syncModalState()
	})
}

function ensureModalObserver() {
	if (modalObserver || typeof MutationObserver === "undefined" || !document.body) return
	if (!isHome.value || isDismissed()) return
	modalObserver = new MutationObserver(() => scheduleModalSync())
	modalObserver.observe(document.body, {
		childList: true,
		subtree: true,
		attributes: true,
		attributeFilter: ["class", "style", "aria-hidden", "aria-modal"],
	})
}

function handleModalWillPresent() {
	isPresentingIonicOverlay = true
	hasOpenModal.value = true
}

function handleModalDidPresent() {
	isPresentingIonicOverlay = false
	syncModalState()
}

function handleModalDismiss() {
	isPresentingIonicOverlay = false
	syncModalState()
}

function syncPromptVisibilityForRoute() {
	syncModalState()
	if (!isHome.value) {
		iosInstallMessage.value = false
		showDialog.value = false
		disconnectModalObserver()
		return
	}
	if (isDismissed()) {
		disconnectModalObserver()
		return
	}
	ensureModalObserver()
	if (hasOpenModal.value) return
	if (isIos() && !isInStandaloneMode()) {
		iosInstallMessage.value = true
	} else if (deferredPrompt.value) {
		showDialog.value = true
	}
}

watch([isHome, hasOpenModal], ([home, modalOpen]) => {
	if (!home) {
		iosInstallMessage.value = false
		showDialog.value = false
		disconnectModalObserver()
		return
	}
	if (!modalOpen) {
		syncPromptVisibilityForRoute()
	}
})

if (isIos() && !isInStandaloneMode() && !isDismissed() && isHome.value) {
	iosInstallMessage.value = true
}

function dismissIosPrompt() {
	iosInstallMessage.value = false
	markDismissed()
}

function onBeforeInstallPrompt(e) {
	e.preventDefault()
	deferredPrompt.value = e
	if (isDismissed() || !isHome.value || hasOpenModal.value) return
	if (isIos() && !isInStandaloneMode()) {
		iosInstallMessage.value = true
	} else {
		showDialog.value = true
	}
}

function onAppInstalled() {
	showDialog.value = false
	iosInstallMessage.value = false
	deferredPrompt.value = null
	markDismissed()
}

onMounted(() => {
	syncModalState()
	syncPromptVisibilityForRoute()
	window.addEventListener("beforeinstallprompt", onBeforeInstallPrompt)
	window.addEventListener("appinstalled", onAppInstalled)
	document.addEventListener("ionModalWillPresent", handleModalWillPresent)
	document.addEventListener("ionModalDidPresent", handleModalDidPresent)
	document.addEventListener("ionModalWillDismiss", handleModalDismiss)
	document.addEventListener("ionModalDidDismiss", handleModalDismiss)
	document.addEventListener("ionActionSheetWillPresent", handleModalWillPresent)
	document.addEventListener("ionActionSheetDidPresent", handleModalDidPresent)
	document.addEventListener("ionActionSheetDidDismiss", handleModalDismiss)
})

onBeforeUnmount(() => {
	window.removeEventListener("beforeinstallprompt", onBeforeInstallPrompt)
	window.removeEventListener("appinstalled", onAppInstalled)
	document.removeEventListener("ionModalWillPresent", handleModalWillPresent)
	document.removeEventListener("ionModalDidPresent", handleModalDidPresent)
	document.removeEventListener("ionModalWillDismiss", handleModalDismiss)
	document.removeEventListener("ionModalDidDismiss", handleModalDismiss)
	document.removeEventListener("ionActionSheetWillPresent", handleModalWillPresent)
	document.removeEventListener("ionActionSheetDidPresent", handleModalDidPresent)
	document.removeEventListener("ionActionSheetDidDismiss", handleModalDismiss)
	disconnectModalObserver()
})

async function install() {
	const promptEvent = deferredPrompt.value
	deferredPrompt.value = null
	showDialog.value = false
	markDismissed()
	await promptEvent?.prompt?.()
}
</script>
