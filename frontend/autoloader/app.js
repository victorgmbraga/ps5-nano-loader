// Minimal silent page runtime: renders no logs or UI elements and exposes a
// browser-close helper for the orchestrator when execution finishes.
(function () {
  'use strict';

  var config = window.WKAL_PAGE || {};
  var appName = config.appName || 'WebKit Autoloader';
  if (config.version) {
    document.title = appName + ' v' + config.version +
      (config.buildTime ? ' (built ' + config.buildTime + ')' : '');
  }

  function tryClose() {
    try { window.close(); } catch (_) {}
    try {
      if (window.top && window.top !== window) window.top.close();
    } catch (_) {}
  }

  window.WKAL_CLOSE_BROWSER = function () {
    tryClose();
    try { setTimeout(tryClose, 150); } catch (_) {}
  };
}());
