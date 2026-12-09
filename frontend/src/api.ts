// ---- optional dashboard password token and date/channel filters (both off by default) ----
let token = "";
try { token = localStorage.getItem("ct_token") || ""; } catch { /* storage blocked: stay logged-out in memory */ }
export const getToken = () => token;
export const setToken = (t: string) => { token = t; try { t ? localStorage.setItem("ct_token", t) : localStorage.removeItem("ct_token"); } catch { /* ignore */ } };

// ---- active platform: every analysis URL is automatically routed to /api/<platform>/... ----
export type Platform = "telegram" | "x";
let platform: Platform = "telegram";
export const getPlatform = () => platform;
export const setPlatform = (p: Platform) => { platform = p; filters.days = 0; filters.channels = []; };
const PLATFORM_ROUTES = /^\/api\/(overview|summary|sentiment|trends|audience|network|threats|alerts|posts|filters|schedule|data|evidence|export|notify)(?=[\/?]|$)/;
export const plat = (url: string) => url.replace(PLATFORM_ROUTES, (_m, r) => `/api/${platform}/${r}`);

export const filters: { days: number; channels: string[] } = { days: 0, channels: [] };
const FILTERED = ["/api/overview", "/api/summary", "/api/sentiment", "/api/trends", "/api/audience", "/api/network", "/api/threats", "/api/alerts", "/api/posts", "/api/export/"];   // matched BEFORE platform routing
export function withFilter(url: string, extra: Record<string, string> = {}) {
  if (!FILTERED.some((p) => url.startsWith(p))) return url;
  const p: string[] = [];
  if (filters.days) p.push("days=" + filters.days);
  if (filters.channels.length) p.push("channels=" + encodeURIComponent(filters.channels.join("|")));
  for (const [k, v] of Object.entries(extra)) p.push(k + "=" + encodeURIComponent(v));
  return p.length ? url + (url.includes("?") ? "&" : "?") + p.join("&") : url;
}
/** For plain <a href> links (CSV / report): applies filters and the login token. */
export const linkUrl = (url: string) => plat(withFilter(url, token ? { token } : {}));

export async function api<T = any>(url: string, body?: unknown): Promise<T> {
  const auth: Record<string, string> = token ? { Authorization: "Bearer " + token } : {};
  const r = await fetch(plat(withFilter(url)), body === undefined ? { headers: auth } : { method: "POST", headers: { "Content-Type": "application/json", ...auth }, body: JSON.stringify(body) });
  const j = await r.json().catch(() => ({}));
  if (r.status === 401 && url !== "/api/login") window.dispatchEvent(new Event("ct-login"));
  if (!r.ok) throw new Error(typeof j.detail === "string" ? j.detail : j.error || r.statusText);
  return j as T;
}
