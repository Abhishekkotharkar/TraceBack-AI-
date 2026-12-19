import { NextRequest, NextResponse } from "next/server";
const base = process.env.TRACEBACK_API_URL;
const validPhone = (v: unknown): v is string => typeof v === "string" && /^\+[1-9]\d{7,14}$/.test(v);
export async function POST(req: NextRequest) {
  const body = await req.json().catch(() => null);
  if (!validPhone(body?.phone)) return NextResponse.json({ error: "Enter a phone number in international format." }, { status: 422 });
  if (!base) return NextResponse.json({ error: "Authentication service is not configured." }, { status: 503 });
  try {
    const upstream = await fetch(new URL("/api/v1/auth/otp/challenges", base), { method: "POST", headers: { "Content-Type": "application/json", "X-Request-ID": crypto.randomUUID() }, body: JSON.stringify({ phone: body.phone }), cache: "no-store", signal: AbortSignal.timeout(10000) });
    const data = await upstream.json().catch(() => ({}));
    const headers = new Headers({ "Cache-Control": "no-store" });
    const retryAfter = upstream.headers.get("Retry-After");
    if (retryAfter && /^\d+$/.test(retryAfter)) headers.set("Retry-After", retryAfter);
    if (!upstream.ok) {
      const detail = typeof data.detail === "string" ? data.detail : "Could not start phone verification.";
      return NextResponse.json({ error: detail }, { status: upstream.status, headers });
    }
    return NextResponse.json(data, { status: upstream.status, headers });
  } catch { return NextResponse.json({ error: "Authentication service is unavailable." }, { status: 502 }); }
}
