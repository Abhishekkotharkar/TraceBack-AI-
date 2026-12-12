import { NextRequest } from "next/server";

/** Resolve the trusted browser origin without emitting an internal proxy URL. */
export function trustedRequestOrigin(req: NextRequest | Request): string | null {
  const configured = process.env.TRACEBACK_WEB_ORIGIN;
  const production = process.env.NODE_ENV === "production";
  if (production) {
    if (!configured) return null;
    try {
      const trusted = new URL(configured);
      const host = req.headers.get("host")?.toLowerCase();
      const protocol = req.headers.get("x-forwarded-proto")?.split(",")[0]?.trim().toLowerCase();
      if (trusted.protocol !== "https:" || trusted.username || trusted.password || trusted.pathname !== "/" ||
          trusted.search || trusted.hash || host !== trusted.host.toLowerCase() || (protocol && protocol !== "https")) return null;
      return trusted.origin;
    } catch {
      return null;
    }
  }

  try {
    const host = req.headers.get("host");
    if (host) {
      const protocol = req.headers.get("x-forwarded-proto")?.split(",")[0]?.trim().toLowerCase() || new URL(req.url).protocol.slice(0, -1);
      if (protocol !== "http" && protocol !== "https") return null;
      const origin = new URL(`${protocol}://${host}`);
      if (origin.username || origin.password || origin.pathname !== "/" || origin.search || origin.hash) return null;
      return origin.origin;
    }
    return new URL(req.url).origin;
  } catch {
    return null;
  }
}
