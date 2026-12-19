import { clearLocalView } from "../../../../lib/qa-config";
import { NextRequest, NextResponse } from "next/server";
const base = process.env.TRACEBACK_API_URL;
export async function POST(req: NextRequest) {
  const body = await req.json().catch(() => null);
  if (!body || typeof body.challenge_id !== "string" || !/^[0-9a-f-]{36}$/i.test(body.challenge_id) || typeof body.code !== "string" || !/^\d{6}$/.test(body.code)) return NextResponse.json({ error: "Enter a valid six-digit code." }, { status: 422 });
  if (!base) return NextResponse.json({ error: "Authentication service is not configured." }, { status: 503 });
  try {
    const upstream = await fetch(new URL("/api/v1/auth/otp/verify", base), { method: "POST", headers: { "Content-Type": "application/json", "X-Request-ID": crypto.randomUUID() }, body: JSON.stringify(body), cache: "no-store", signal: AbortSignal.timeout(10000) });
    const result = await upstream.json().catch(() => ({}));
    if (!upstream.ok) {
      const headers = new Headers({ "Cache-Control": "no-store" });
      const retryAfter = upstream.headers.get("Retry-After");
      if (retryAfter && /^\d+$/.test(retryAfter)) headers.set("Retry-After", retryAfter);
      return NextResponse.json({ error: typeof result.detail === "string" ? result.detail : "Verification failed." }, { status: upstream.status, headers });
    }
    if (typeof result.access_token !== "string" || typeof result.refresh_token !== "string" || typeof result.user_id !== "string") return NextResponse.json({ error: "Unexpected authentication response." }, { status: 502 });
    const res = NextResponse.json({ user_id: result.user_id }, { headers: { "Cache-Control": "no-store" } });
    clearLocalView(res);
    res.cookies.set("traceback_access", result.access_token, { httpOnly: true, secure: process.env.NODE_ENV === "production", sameSite: "lax", path: "/", maxAge: 900 });
    res.cookies.set("traceback_refresh", result.refresh_token, { httpOnly: true, secure: process.env.NODE_ENV === "production", sameSite: "strict", path: "/api", maxAge: 2592000 });
    return res;
  } catch { return NextResponse.json({ error: "Authentication service is unavailable." }, { status: 502 }); }
}
