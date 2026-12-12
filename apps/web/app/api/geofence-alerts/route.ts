import { NextRequest, NextResponse } from "next/server";
import { proxyAuthenticatedJson } from "../../../lib/secure-api";

export const dynamic = "force-dynamic";
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

export async function GET(req: NextRequest) {
  const id = req.nextUrl.searchParams.get("device_id") ?? "";
  if (!UUID.test(id)) return NextResponse.json({ error: "Select a valid registered device." }, { status: 422, headers: { "Cache-Control": "no-store" } });
  const limit = req.nextUrl.searchParams.get("limit") ?? "50";
  if (!/^\d{1,3}$/.test(limit) || Number(limit) < 1 || Number(limit) > 100) return NextResponse.json({ error: "Choose between 1 and 100 alerts." }, { status: 422, headers: { "Cache-Control": "no-store" } });
  return proxyAuthenticatedJson(req, `/api/v1/devices/${id}/geofence-alerts?limit=${limit}`);
}
