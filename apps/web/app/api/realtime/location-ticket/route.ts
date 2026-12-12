import { NextRequest, NextResponse } from "next/server";
import { proxyAuthenticatedJson } from "../../../../lib/secure-api";

export const dynamic = "force-dynamic";
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

export async function POST(req: NextRequest) {
  const body = await req.json().catch(() => null);
  if (!body || typeof body.device_id !== "string" || !UUID.test(body.device_id)) {
    return NextResponse.json({ error: "Select a valid registered device." }, { status: 422, headers: { "Cache-Control": "no-store" } });
  }
  // The browser's HttpOnly session stays in this BFF. FastAPI returns a short,
  // single-use socket ticket; neither access nor refresh tokens enter a URL.
  return proxyAuthenticatedJson(req, "/api/v1/realtime/location-ticket", { device_id: body.device_id });
}
