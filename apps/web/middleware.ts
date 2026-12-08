import { NextRequest, NextResponse } from "next/server";
export function middleware(req: NextRequest) {
  if (["/dashboard", "/devices", "/passport", "/history", "/lost-mode", "/offline", "/factory-reset", "/transfer", "/rescue", "/contacts", "/cases", "/privacy", "/security", "/notifications", "/profile", "/retailer"].some(p => req.nextUrl.pathname === p || req.nextUrl.pathname.startsWith(p + "/")) && !req.cookies.has("traceback_access")) return NextResponse.redirect(new URL("/login", req.url));
  return NextResponse.next();
}
export const config = { matcher: ["/dashboard/:path*", "/devices/:path*", "/passport/:path*", "/history/:path*", "/lost-mode/:path*", "/offline/:path*", "/factory-reset/:path*", "/transfer/:path*", "/rescue/:path*", "/contacts/:path*", "/cases/:path*", "/privacy/:path*", "/security/:path*", "/notifications/:path*", "/profile/:path*", "/retailer/:path*"] };
