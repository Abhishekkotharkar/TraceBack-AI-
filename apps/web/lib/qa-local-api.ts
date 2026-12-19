import { NextRequest, NextResponse } from "next/server";
import { getLocalQaApiBase, QA_VIEW_COOKIE } from "./qa-config";

const ACCESS_COOKIE = "traceback_qa_access";
const REFRESH_COOKIE = "traceback_qa_refresh";
const GUEST_COOKIE = "traceback_qa_guest";
const COOKIE_PATH = "/api/qa";

function sameOrigin(req: NextRequest) {
  const origin = req.headers.get("origin");
  const host = req.headers.get("host");
  if (!origin || !host || req.headers.get("sec-fetch-site") === "cross-site") return false;
  try {
    const parsed = new URL(origin);
    return parsed.host === host && parsed.protocol === req.nextUrl.protocol;
  } catch {
    return false;
  }
}

function setSessionCookies(response: NextResponse, access: string, refresh: string, guest = false) {
  const common = { httpOnly: true, secure: process.env.NODE_ENV === "production", sameSite: "strict" as const, path: COOKIE_PATH };
  response.cookies.set(ACCESS_COOKIE, access, { ...common, maxAge: 15 * 60 });
  // This non-credential hint selects the isolated local viewer on /location
  // and /history. API tokens stay HttpOnly under /api/qa.
  response.cookies.set(QA_VIEW_COOKIE, "1", { ...common, path: "/", maxAge: 15 * 60 });
  response.cookies.set(REFRESH_COOKIE, refresh, { ...common, maxAge: guest ? 30 * 60 : 30 * 24 * 60 * 60 });
  response.cookies.set(GUEST_COOKIE, guest ? "1" : "0", { ...common, maxAge: guest ? 30 * 60 : 30 * 24 * 60 * 60 });
}

export async function qaLogin(req: NextRequest) {
  if (!sameOrigin(req)) return NextResponse.json({ error: "Cross-site request rejected." }, { status: 403 });
  const base = getLocalQaApiBase();
  if (!base) return NextResponse.json({ error: "Local QA viewer is available only when TRACEBACK_QA_API_URL targets the loopback QA API on port 8102." }, { status: 503 });
  const body = await req.json().catch(() => null);
  if (!body || typeof body.email !== "string" || body.email.length > 254 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(body.email) || typeof body.password !== "string" || body.password.length < 1 || body.password.length > 1024) {
    return NextResponse.json({ error: "Enter the QA account email and password." }, { status: 422 });
  }
  try {
    const upstream = await fetch(new URL("api/v1/auth/login", base), {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Request-ID": crypto.randomUUID() },
      body: JSON.stringify({ email: body.email.trim(), password: body.password }),
      cache: "no-store",
      redirect: "manual",
      signal: AbortSignal.timeout(10000),
    });
    const data = await upstream.json().catch(() => ({}));
    if (!upstream.ok) return NextResponse.json({ error: data.detail ?? "Sign-in failed." }, { status: upstream.status, headers: { "Cache-Control": "no-store" } });
    if (typeof data.access_token !== "string" || typeof data.refresh_token !== "string" || typeof data.user_id !== "string") {
      return NextResponse.json({ error: "The QA API returned an incomplete session." }, { status: 502 });
    }
    const response = NextResponse.json({ user_id: data.user_id }, { headers: { "Cache-Control": "no-store" } });
    response.cookies.delete({ name: "traceback_access", path: "/" });
    response.cookies.delete({ name: "traceback_refresh", path: "/api" });
    setSessionCookies(response, data.access_token, data.refresh_token, body.guest === true);
    return response;
  } catch {
    return NextResponse.json({ error: "The local QA API is unavailable." }, { status: 502 });
  }
}

export async function qaRegister(req: NextRequest) {
  if (!sameOrigin(req)) return NextResponse.json({ error: "Cross-site request rejected." }, { status: 403 });
  const base = getLocalQaApiBase();
  if (!base) return NextResponse.json({ error: "Registration is available only against the isolated loopback QA API." }, { status: 503 });
  const body = await req.json().catch(() => null);
  const name = typeof body?.name === "string" ? body.name.trim() : "";
  const email = typeof body?.email === "string" ? body.email.trim() : "";
  const password = typeof body?.password === "string" ? body.password : "";
  const phone = typeof body?.phone === "string" ? body.phone.trim() : "";
  if (!name || name.length > 100 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) || email.length > 254 || password.length < 12 || password.length > 128 || !/^\+[1-9]\d{7,14}$/.test(phone)) {
    return NextResponse.json({ error: "Enter a name, valid email, phone in international format, and password with at least 12 characters." }, { status: 422 });
  }
  try {
    const upstream = await fetch(new URL("api/v1/auth/register/email", base), {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Request-ID": crypto.randomUUID() },
      body: JSON.stringify({ name, email, password, phone }),
      cache: "no-store",
      redirect: "manual",
      signal: AbortSignal.timeout(10000),
    });
    const data = await upstream.json().catch(() => ({}));
    if (!upstream.ok) return NextResponse.json({ error: data.detail ?? "Account could not be created." }, { status: upstream.status, headers: { "Cache-Control": "no-store" } });
    if (typeof data.access_token !== "string" || typeof data.refresh_token !== "string" || typeof data.user_id !== "string") return NextResponse.json({ error: "The QA API returned an incomplete session." }, { status: 502 });
    const response = NextResponse.json({ user_id: data.user_id, phone_verified: data.phone_verified === true }, { headers: { "Cache-Control": "no-store" } });
    response.cookies.delete({ name: "traceback_access", path: "/" });
    response.cookies.delete({ name: "traceback_refresh", path: "/api" });
    setSessionCookies(response, data.access_token, data.refresh_token);
    return response;
  } catch {
    return NextResponse.json({ error: "The local QA API is unavailable." }, { status: 502 });
  }
}

async function refreshSession(base: URL, refresh: string) {
  const response = await fetch(new URL("api/v1/auth/refresh", base), {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Request-ID": crypto.randomUUID() },
    body: JSON.stringify({ refresh_token: refresh }),
    cache: "no-store",
    signal: AbortSignal.timeout(10000),
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok || typeof data.access_token !== "string" || typeof data.refresh_token !== "string") return null;
  return { access: data.access_token as string, refresh: data.refresh_token as string };
}

export async function qaAuthenticatedRequest(req: NextRequest, path: string, body?: unknown) {
  const base = getLocalQaApiBase();
  if (!base) return { response: NextResponse.json({ error: "Local QA API is not configured." }, { status: 503, headers: { "Cache-Control": "no-store" } }), rotated: null as { access: string; refresh: string } | null };
  if (req.method !== "GET" && !sameOrigin(req)) return { response: NextResponse.json({ error: "Cross-site request rejected." }, { status: 403, headers: { "Cache-Control": "no-store" } }), rotated: null };
  const refresh = req.cookies.get(REFRESH_COOKIE)?.value;
  let access = req.cookies.get(ACCESS_COOKIE)?.value;
  if (!access) return { response: NextResponse.json({ error: "Sign in to the local QA viewer." }, { status: 401, headers: { "Cache-Control": "no-store" } }), rotated: null };
  const call = (token: string) => fetch(new URL(path, base), {
    method: req.method,
    headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json", "X-Request-ID": crypto.randomUUID() },
    ...(body === undefined ? {} : { body: JSON.stringify(body) }),
    cache: "no-store",
    redirect: "manual",
    signal: AbortSignal.timeout(10000),
  });
  try {
    let upstream = await call(access);
    let rotated: { access: string; refresh: string } | null = null;
    if (upstream.status === 401 && refresh) {
      rotated = await refreshSession(base, refresh);
      if (rotated) {
        access = rotated.access;
        upstream = await call(access);
      }
    }
    const data = await upstream.json().catch(() => ({ error: "The QA API returned an invalid response." }));
    const response = NextResponse.json(data, { status: upstream.status, headers: { "Cache-Control": "no-store" } });
    if (rotated) setSessionCookies(response, rotated.access, rotated.refresh, req.cookies.get(GUEST_COOKIE)?.value === "1");
    if (upstream.status === 401) {
      response.cookies.delete({ name: QA_VIEW_COOKIE, path: "/" });
      response.cookies.delete({ name: ACCESS_COOKIE, path: COOKIE_PATH });
      response.cookies.delete({ name: REFRESH_COOKIE, path: COOKIE_PATH });
      response.cookies.delete({ name: GUEST_COOKIE, path: COOKIE_PATH });
    }
    return { response, rotated };
  } catch {
    return { response: NextResponse.json({ error: "The local QA API is unavailable." }, { status: 502, headers: { "Cache-Control": "no-store" } }), rotated: null };
  }
}

export async function qaLogout(req: NextRequest) {
  if (!sameOrigin(req)) return NextResponse.json({ error: "Cross-site request rejected." }, { status: 403 });
  const base = getLocalQaApiBase();
  let access = req.cookies.get(ACCESS_COOKIE)?.value;
  const refresh = req.cookies.get(REFRESH_COOKIE)?.value;
  try {
    if (base && refresh) {
      if (!access) access = (await refreshSession(base, refresh))?.access;
      else {
        const test = await fetch(new URL("api/v1/auth/logout", base), { method: "POST", headers: { Authorization: `Bearer ${access}`, "X-Request-ID": crypto.randomUUID() }, cache: "no-store", signal: AbortSignal.timeout(10000) });
        if (test.status === 401) access = (await refreshSession(base, refresh))?.access;
        else access = undefined;
      }
      if (access) await fetch(new URL("api/v1/auth/logout", base), { method: "POST", headers: { Authorization: `Bearer ${access}`, "X-Request-ID": crypto.randomUUID() }, cache: "no-store", signal: AbortSignal.timeout(10000) });
    }
  } catch {
    // Local cookies are still cleared if API revocation cannot be reached.
  }
  const response = NextResponse.json({ status: "signed_out" }, { headers: { "Cache-Control": "no-store" } });
  response.cookies.delete({ name: QA_VIEW_COOKIE, path: "/" });
  response.cookies.delete({ name: ACCESS_COOKIE, path: COOKIE_PATH });
  response.cookies.delete({ name: REFRESH_COOKIE, path: COOKIE_PATH });
  response.cookies.delete({ name: GUEST_COOKIE, path: COOKIE_PATH });
  return response;
}
