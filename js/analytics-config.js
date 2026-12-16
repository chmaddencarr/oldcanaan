// Old Canaan analytics
//
// Nothing is sent anywhere until both values below are filled in.
// Leave them as empty strings and the site loads no analytics script.
//
// provider: "plausible" or "fathom"
// siteId:
//   plausible — the domain you added in Plausible, for example "oldcanaan.com"
//   fathom    — the site code from the Fathom site settings
// scriptSrc: optional. Set this only if the script is hosted somewhere
//   other than the provider's default (a self-hosted Plausible instance,
//   for example). Leave it empty to use the default.
window.OLDCANAAN_ANALYTICS = {
  provider: "",
  siteId: "",
  scriptSrc: ""
};
