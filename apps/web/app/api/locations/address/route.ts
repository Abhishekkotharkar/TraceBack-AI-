import { NextRequest, NextResponse } from "next/server";
import { proxyAuthenticatedJson } from "../../../../lib/secure-api";

export const dynamic = "force-dynamic";

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

export async function GET(request: NextRequest) {
  const deviceId = request.nextUrl.searchParams.get("device_id") ?? "";
  const locationId = request.nextUrl.searchParams.get("location_id") ?? "";
  if (!UUID.test(deviceId) || !UUID.test(locationId)) {
    return NextResponse.json({ error: "Select a saved location for an enrolled device." }, { status: 422, headers: { "Cache-Control": "no-store" } });
  }
  return proxyAuthenticatedJson(request, `/api/v1/devices/${deviceId}/locations/${locationId}/address`);
}
