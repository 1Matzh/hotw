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
      template: '<div id="hotw-overlay" hotw-legacy-panel></div>',
      backState: "BACK_TO_MENU"
    })
  }])
  .directive("hotwLegacyPanel", ["$rootScope", function ($rootScope) {
    return {
      link(scope, element) {
        let disposed = false
        let unmount
        scope.$on("$destroy", () => {
          disposed = true
          unmount?.()
        })

        const closeMenu = () => $rootScope.$broadcast("MenuToggle")
        ensureStyles()
        import(HOTW_UI_JS).then(mod => {
          if (!disposed) unmount = mod.mountHotwPanel(element[0], { closeMenu })
        }).catch(error => console.error("HOTW could not load its settings panel", error))
      }
    }
  }])
  .run(["$rootScope", "$state", function ($rootScope, $state) {
    $rootScope.$on("HotwCloseMenu", () => {
      if ($state.is(HOTW_STATE)) $state.go("play")
    })
  }])
