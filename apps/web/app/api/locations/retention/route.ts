import { NextRequest, NextResponse } from "next/server";
import { proxyAuthenticatedJson } from "../../../../lib/secure-api";

export const dynamic = "force-dynamic";
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

export async function PUT(req: NextRequest) {
  const id = req.nextUrl.searchParams.get("device_id") ?? "";
  const body = await req.json().catch(() => null);
  if (!UUID.test(id) || !body || ![1, 3, 7].includes(body.retention_days)) {
    return NextResponse.json({ error: "Choose a valid device and a retention period of 1, 3 or 7 days." }, { status: 422, headers: { "Cache-Control": "no-store" } });
  }
  return proxyAuthenticatedJson(req, `/api/v1/devices/${id}/locations/retention`, { retention_days: body.retention_days });
}
