import { NextRequest, NextResponse } from "next/server";

const API_BASE = process.env.TRACEBACK_API_URL;

export async function proxyAuthenticatedJson(req: NextRequest, path: string, body?: unknown) {
  let access = req.cookies.get("traceback_access")?.value;
  const refresh = req.cookies.get("traceback_refresh")?.value;
  if (!access) return NextResponse.json({ error: "Sign in required." }, { status: 401, headers: { "Cache-Control": "no-store" } });
  if (!API_BASE) return NextResponse.json({ error: "Recovery service is not configured." }, { status: 503, headers: { "Cache-Control": "no-store" } });
  if (req.method !== "GET") {
    const origin = req.headers.get("origin");
    const fetchSite = req.headers.get("sec-fetch-site");
    if (origin !== req.nextUrl.origin || fetchSite === "cross-site") {
      return NextResponse.json({ error: "Cross-site request rejected." }, { status: 403, headers: { "Cache-Control": "no-store" } });
    }
  }
  try {
    const requestUpstream = (token: string) => fetch(new URL(path, API_BASE), {
      method: req.method,
      headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json", "X-Request-ID": crypto.randomUUID() },
      ...(body === undefined ? {} : { body: JSON.stringify(body) }),
      cache: "no-store", redirect: "manual", signal: AbortSignal.timeout(10000),
    });
    let upstream = await requestUpstream(access);
    let rotated: { access_token: string; refresh_token: string } | undefined;
    if (upstream.status === 401 && refresh) {
      const refreshResponse = await fetch(new URL("/api/v1/auth/refresh", API_BASE), {
        method: "POST", headers: { "Content-Type": "application/json", "X-Request-ID": crypto.randomUUID() },
        body: JSON.stringify({ refresh_token: refresh }), cache: "no-store", signal: AbortSignal.timeout(10000),
      });
      if (refreshResponse.ok) {
        const data = await refreshResponse.json();
        if (typeof data.access_token === "string" && typeof data.refresh_token === "string") {
          rotated = { access_token: data.access_token, refresh_token: data.refresh_token };
          access = data.access_token;
          upstream = await requestUpstream(data.access_token);
        }
      }
    }
    const result = await upstream.json().catch(() => ({ error: "Recovery service returned an invalid response." }));
    const response = NextResponse.json(result, { status: upstream.status, headers: { "Cache-Control": "no-store" } });
    if (rotated) {
      response.cookies.set("traceback_access", rotated.access_token, { httpOnly: true, secure: process.env.NODE_ENV === "production", sameSite: "lax", path: "/", maxAge: 900 });
      response.cookies.set("traceback_refresh", rotated.refresh_token, { httpOnly: true, secure: process.env.NODE_ENV === "production", sameSite: "strict", path: "/api", maxAge: 2592000 });
    } else if (upstream.status === 401) {
      response.cookies.delete("traceback_access"); response.cookies.delete("traceback_refresh");
    }
    return response;
  } catch {
    return NextResponse.json({ error: "Recovery service is unavailable." }, { status: 502, headers: { "Cache-Control": "no-store" } });
  }
}
