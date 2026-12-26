"use strict"

const HOTW_UI_CSS = "/ui/modModules/hotw/dist/hotw-ui.css"
const HOTW_SHIM_CSS = "/ui/modModules/hotw/hotw-shim.css"
const HOTW_UI_JS = "/ui/modModules/hotw/dist/hotw-ui.js"

let stylesInjected = false
let overlayEl = null
let unmountFn = null
let uiModulePromise = null

function ensureStyles() {
  if (stylesInjected) return
  stylesInjected = true
  for (const href of [HOTW_SHIM_CSS, HOTW_UI_CSS]) {
    const link = document.createElement("link")
    link.rel = "stylesheet"
    link.type = "text/css"
    link.href = href
    document.head.appendChild(link)
  }
}

async function openMenu() {
  if (overlayEl) return
  ensureStyles()
  if (!uiModulePromise) {
    uiModulePromise = import(HOTW_UI_JS)
  }
  const mod = await uiModulePromise
  if (overlayEl) return

  overlayEl = document.createElement("div")
  overlayEl.id = "hotw-overlay"

  document.body.appendChild(overlayEl)
  unmountFn = mod.mountHotwPanel(overlayEl, { closeMenu })
}

function closeMenu() {
  if (unmountFn) {
    try { unmountFn() } catch (_) {}
    unmountFn = null
  }
  if (overlayEl) {
    overlayEl.remove()
    overlayEl = null
  }
}

function toggleMenu() {
  if (overlayEl) closeMenu()
  else openMenu()
}

if (window.vueEventBus) {
  window.vueEventBus.on("HotwToggleMenu", toggleMenu)
  window.vueEventBus.on("HotwOpenMenu", openMenu)
  window.vueEventBus.on("HotwCloseMenu", closeMenu)
}

angular.module("hotw", [])
  .run(["$rootScope", function ($rootScope) {
    $rootScope.$on("HotwToggleMenu", toggleMenu)
    $rootScope.$on("HotwOpenMenu", openMenu)
    $rootScope.$on("HotwCloseMenu", closeMenu)
  }])
