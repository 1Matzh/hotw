angular.module('beamng.apps')
.directive('hotwSettingsApp', [function () {
  return {
    templateUrl: '/ui/modules/apps/HotwSettings/app.html',
    replace: true,
    restrict: 'EA',
    link: function (scope) {
      scope.toggleHotw = function () {
        if (window.vueEventBus) {
          window.vueEventBus.emit('HotwToggleMenu')
        }
      }
    }
  }
}])
