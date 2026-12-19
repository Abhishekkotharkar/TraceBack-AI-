import type { NextResponse } from "next/server";

export const QA_VIEW_COOKIE = "traceback_local_view";

/** Local-only QA is allowed only through the isolated loopback API on port 8102. */
export function getLocalQaApiBase(): URL | null {
  if (process.env.NODE_ENV === "production") return null;
  const configured = process.env.TRACEBACK_QA_API_URL;
  if (!configured) return null;
  try {
    const url = new URL(configured);
    if (url.protocol !== "http:" || !["localhost", "127.0.0.1"].includes(url.hostname) || url.port !== "8102" || url.pathname !== "/" || url.username || url.password || url.search || url.hash) return null;
    return url;
  } catch {
    return null;
  }
}

export function localQaPortalEnabled() {
  return getLocalQaApiBase() !== null;
}

export function clearLocalView(response: NextResponse) {
  if (!localQaPortalEnabled()) return;
  response.cookies.delete({ name: QA_VIEW_COOKIE, path: "/" });
  for (const name of ["traceback_qa_access", "traceback_qa_refresh", "traceback_qa_guest"]) {
    response.cookies.delete({ name, path: "/api/qa" });
  }
}
