import { NextRequest, NextResponse } from "next/server";
import { trustedRequestOrigin } from "./lib/request-origin";
import { localQaPortalEnabled, QA_VIEW_COOKIE } from "./lib/qa-config";

const protectedPrefixes = [
  "/admin", "/dashboard", "/devices", "/passport", "/history", "/lost-mode",
  "/offline", "/factory-reset", "/transfer", "/rescue", "/contacts", "/cases",
  "/privacy", "/security", "/notifications", "/profile", "/retailer", "/location",
];

function isProtectedPath(pathname: string) {
  return protectedPrefixes.some((prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`));
}

function securityPolicy(nonce: string) {
  const development = process.env.NODE_ENV !== "production";
  return [
    "default-src 'self'",
    `script-src 'self' 'nonce-${nonce}' 'strict-dynamic'${development ? " 'unsafe-eval'" : ""}`,
    "style-src 'self' 'unsafe-inline' https:",
    "img-src 'self' data: blob: https:",
    "font-src 'self' data: https:",
    "connect-src 'self' https: wss:",
    "worker-src 'self' blob:",
    "child-src 'self' blob:",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
    "object-src 'none'",
    ...(development ? [] : ["upgrade-insecure-requests"]),
  ].join("; ");
}

function applySecurityHeaders(response: NextResponse, req?: NextRequest) {
  const nonceBytes = crypto.getRandomValues(new Uint8Array(18));
  const nonce = btoa(String.fromCharCode(...nonceBytes));
  const csp = securityPolicy(nonce);
  if (req) {
    const requestHeaders = new Headers(req.headers);
    requestHeaders.set("x-nonce", nonce);
    requestHeaders.set("Content-Security-Policy", csp);
    response = NextResponse.next({ request: { headers: requestHeaders } });
  }
  response.headers.set("Content-Security-Policy", csp);
  response.headers.set("X-Content-Type-Options", "nosniff");
  response.headers.set("X-Frame-Options", "DENY");
  response.headers.set("Referrer-Policy", "no-referrer");
  response.headers.set("Permissions-Policy", "camera=(), microphone=(), geolocation=()");
  if (!process.env.NODE_ENV || process.env.NODE_ENV === "production") {
    response.headers.set("Strict-Transport-Security", "max-age=31536000; includeSubDomains");
  }
  return response;
}

export function middleware(req: NextRequest) {
  const path = req.nextUrl.pathname;
  if (process.env.NODE_ENV === "production" &&
      (path === "/qa-location" || path.startsWith("/qa-location/") || path === "/api/qa" || path.startsWith("/api/qa/"))) {
    return applySecurityHeaders(new NextResponse(null, {
      status: 404,
      headers: { "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff" },
    }));
  }
  const localView = (path === "/location" || path === "/history") && localQaPortalEnabled() && req.cookies.get(QA_VIEW_COOKIE)?.value === "1";
  if (isProtectedPath(req.nextUrl.pathname) && !req.cookies.has("traceback_access") && !localView) {
    const origin = trustedRequestOrigin(req);
    if (!origin) return applySecurityHeaders(new NextResponse("Web origin is not configured for this host.", {
      status: process.env.NODE_ENV === "production" ? 503 : 400,
      headers: { "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff" },
    }));
    const response = new NextResponse(null, { status: 307 });
    response.headers.set("Location", new URL("/login", origin).toString());
    response.headers.set("Cache-Control", "no-store");
    response.headers.set("Referrer-Policy", "no-referrer");
    response.headers.set("X-Content-Type-Options", "nosniff");
    return applySecurityHeaders(response);
  }
  return applySecurityHeaders(NextResponse.next(), req);
}

export const config = { matcher: ["/((?!_next/static|_next/image|favicon.ico).*)"] };
