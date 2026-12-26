// Hands on the Wheel (HOTW)
// See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"use strict"

const HOTW_STATE = "menu.hotw"
const HOTW_UI_CSS = "/ui/modModules/hotw/dist/hotw-ui.css"
const HOTW_SHIM_CSS = "/ui/modModules/hotw/hotw-shim.css"
const HOTW_UI_JS = "/ui/modModules/hotw/dist/hotw-ui.js"

let stylesInjected = false

function ensureStyles() {
  if (stylesInjected) return
  stylesInjected = true
  for (const href of [HOTW_SHIM_CSS, HOTW_UI_CSS]) {
    const link = document.createElement("link")
    link.rel = "stylesheet"
    link.href = href
    document.head.appendChild(link)
  }
}

angular.module("hotw", [])
  .config(["$stateProvider", function ($stateProvider) {
    $stateProvider.state(HOTW_STATE, {
      // Keep Angular and the Vue top bar on the same menu URL.
      url: "^/menu.hotw",
      template: '<div hotw-legacy-panel></div>',
      backState: "BACK_TO_MENU"
    })
  }])
  .directive("hotwLegacyPanel", ["$rootScope", function ($rootScope) {
    return {
      link(scope) {
        let disposed = false
        let host
        let unmount
        scope.$on("$destroy", () => {
          disposed = true
          try {
            unmount?.()
          } finally {
            host?.remove()
          }
        })

        const closeMenu = () => $rootScope.$broadcast("MenuToggle")
        ensureStyles()
        import(HOTW_UI_JS).then(mod => {
          if (disposed) return
          // Keep fixed positioning relative to the viewport outside the game's menu layout.
          host = document.createElement("div")
          host.id = "hotw-overlay"
          document.body.appendChild(host)
          unmount = mod.mountHotwPanel(host, { closeMenu })
        }).catch(error => {
          host?.remove()
          console.error("HOTW could not load its settings panel", error)
        })
      }
    }
  }])
  .run(["$rootScope", "$state", function ($rootScope, $state) {
    $rootScope.$on("HotwCloseMenu", () => {
      if ($state.is(HOTW_STATE)) $state.go("play")
    })
  }])
