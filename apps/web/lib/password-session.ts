import { clearLocalView } from "./qa-config";
import { NextRequest, NextResponse } from "next/server";
import { trustedRequestOrigin } from "./request-origin";

export async function passwordSession(req: NextRequest, registering: boolean) {
  const reply = (error: string, status: number) => NextResponse.json({ error }, { status, headers: { "Cache-Control": "no-store" } });
  const origin = trustedRequestOrigin(req);
  if (!origin || req.headers.get("origin") !== origin || req.headers.get("sec-fetch-site") === "cross-site")
    return reply("Sign-in must start on this website.", 403);
  const body = await req.json().catch(() => null);
  if (!body || typeof body.email !== "string" || typeof body.password !== "string" ||
      body.email.length > 254 || body.password.length > 128) return reply("Check the email and password fields.", 422);
  const api = process.env.TRACEBACK_API_URL;
  if (!api) return reply("Account service is unavailable.", 503);
  const payload = registering
    ? { name: body.name, phone: body.phone, email: body.email, password: body.password }
    : { email: body.email, password: body.password };
  try {
    const upstream = await fetch(new URL(registering ? "/api/v1/auth/register/email" : "/api/v1/auth/login", api), {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload),
      redirect: "error", cache: "no-store", signal: AbortSignal.timeout(10000),
    });
    if (!upstream.ok) {
      if (upstream.status === 429) return reply("Too many requests. Try again later.", 429);
      const message = registering
        ? "Account creation failed. Check your details."
        : upstream.status === 401
          ? "Email or password is incorrect."
          : upstream.status >= 500
            ? "Sign-in service is temporarily unavailable. Try again shortly."
            : "Sign-in could not be completed. Check your account details.";
      return reply(message, upstream.status);
    }
    const session = await upstream.json();
    if (typeof session.access_token !== "string" || typeof session.refresh_token !== "string")
      return reply("Invalid account service response.", 502);
    const res = NextResponse.json({ signed_in: true }, { headers: { "Cache-Control": "no-store" } });
    const options = { httpOnly: true, secure: process.env.NODE_ENV === "production" };
    clearLocalView(res);
    res.cookies.set("traceback_access", session.access_token, { ...options, sameSite: "lax", path: "/", maxAge: 600 });
    res.cookies.set("traceback_refresh", session.refresh_token, { ...options, sameSite: "strict", path: "/api", maxAge: 2592000 });
    return res;
  } catch { return reply("Account service is unavailable.", 502); }
}
