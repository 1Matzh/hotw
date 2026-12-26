angular.module('beamng.apps')
.directive('hotwSettingsApp', ['$state', '$rootScope', function ($state, $rootScope) {
  return {
    templateUrl: '/ui/modules/apps/HotwSettings/app.html',
    replace: true,
    restrict: 'EA',
    link: function (scope) {
      scope.toggleHotw = function () {
        if ($state.is('menu.hotw')) $rootScope.$broadcast('MenuToggle')
        else if ($state.get('menu.hotw')) $state.go('menu.hotw')
      }
    }
  }
}])
