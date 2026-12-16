// Old Canaan analytics — Cloudflare Web Analytics.
//
// Nothing is loaded until token is filled in.
//
// Where to paste the token:
//   Cloudflare dashboard → Web Analytics → the oldcanaan.com site →
//   the JS snippet. Copy only the token value from data-cf-beacon
//   and paste it between the quotes below.
//
// Leave token as an empty string and the beacon script is not requested.
window.OLDCANAAN_ANALYTICS = {
  provider: "cloudflare",
  token: ""
};
