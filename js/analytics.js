// Loads Cloudflare Web Analytics only when js/analytics-config.js
// has provider "cloudflare" and a non-empty token. With the empty
// token, this file does nothing and does not contact Cloudflare.
(function () {
  var cfg = window.OLDCANAAN_ANALYTICS || {};
  var provider = String(cfg.provider || "").trim().toLowerCase();
  var token = String(cfg.token || "").trim();
  if (provider !== "cloudflare" || !token) return;

  var script = document.createElement("script");
  script.defer = true;
  script.src = "https://static.cloudflareinsights.com/beacon.min.js";
  script.setAttribute("data-cf-beacon", '{"token": ' + JSON.stringify(token) + "}");
  document.head.appendChild(script);
})();
