// Loads a cookieless analytics script only when js/analytics-config.js
// has both a provider and a site id. With the empty defaults, this file
// does nothing and does not contact a third party.
(function () {
  var cfg = window.OLDCANAAN_ANALYTICS || {};
  var provider = String(cfg.provider || "").trim().toLowerCase();
  var siteId = String(cfg.siteId || "").trim();
  if (!provider || !siteId) return;

  var src = String(cfg.scriptSrc || "").trim();
  var script = document.createElement("script");
  script.async = true;

  if (provider === "plausible") {
    script.src = src || "https://plausible.io/js/script.js";
    script.setAttribute("data-domain", siteId);
  } else if (provider === "fathom") {
    script.src = src || "https://cdn.usefathom.com/script.js";
    script.setAttribute("data-site", siteId);
  } else {
    return;
  }

  document.head.appendChild(script);
})();
