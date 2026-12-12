import { NextRequest, NextResponse } from "next/server";
import { qaAuthenticatedRequest } from "../../../../../lib/qa-local-api";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function PUT(req: NextRequest) {
  const deviceId = req.nextUrl.searchParams.get("device_id") ?? "";
  const body = await req.json().catch(() => null);
  if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(deviceId) || !body || ![1, 3, 7].includes(body.retention_days)) return NextResponse.json({ error: "Choose a valid device and a retention period of 1, 3 or 7 days." }, { status: 422, headers: { "Cache-Control": "no-store" } });
  return (await qaAuthenticatedRequest(req, `/api/v1/devices/${deviceId}/locations/retention`, { retention_days: body.retention_days })).response;
}
