import { NextRequest, NextResponse } from "next/server";
import { proxyAuthenticatedJson } from "../../../lib/secure-api";

export const dynamic = "force-dynamic";
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

function deviceId(req: NextRequest) { return req.nextUrl.searchParams.get("device_id") ?? ""; }

export async function GET(req: NextRequest) {
  const id = deviceId(req);
  if (!UUID.test(id)) return NextResponse.json({ error: "Select a valid registered device." }, { status: 422, headers: { "Cache-Control": "no-store" } });
  return proxyAuthenticatedJson(req, `/api/v1/devices/${id}/safe-zones`);
}

export async function POST(req: NextRequest) {
  const id = deviceId(req);
  const body = await req.json().catch(() => null);
  if (!UUID.test(id) || !body || typeof body !== "object") return NextResponse.json({ error: "Select a device and provide a safe zone." }, { status: 422, headers: { "Cache-Control": "no-store" } });
  return proxyAuthenticatedJson(req, `/api/v1/devices/${id}/safe-zones`, body);
}

export async function PUT(req: NextRequest) {
  const id = deviceId(req);
  const zoneId = req.nextUrl.searchParams.get("zone_id") ?? "";
  const body = await req.json().catch(() => null);
  if (!UUID.test(id) || !UUID.test(zoneId) || !body || typeof body !== "object") return NextResponse.json({ error: "Select a valid device and safe zone." }, { status: 422, headers: { "Cache-Control": "no-store" } });
  return proxyAuthenticatedJson(req, `/api/v1/devices/${id}/safe-zones/${zoneId}`, body);
}

export async function DELETE(req: NextRequest) {
  const id = deviceId(req);
  const zoneId = req.nextUrl.searchParams.get("zone_id") ?? "";
  if (!UUID.test(id) || !UUID.test(zoneId)) return NextResponse.json({ error: "Select a valid device and safe zone." }, { status: 422, headers: { "Cache-Control": "no-store" } });
  return proxyAuthenticatedJson(req, `/api/v1/devices/${id}/safe-zones/${zoneId}`);
}
