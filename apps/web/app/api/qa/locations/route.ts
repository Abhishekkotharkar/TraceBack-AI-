import { NextRequest } from "next/server";
import { NextResponse } from "next/server";
import { qaAuthenticatedRequest } from "../../../../lib/qa-local-api";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function GET(req: NextRequest) {
  const deviceId = req.nextUrl.searchParams.get("device_id") ?? "";
  if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(deviceId)) {
    return NextResponse.json({ error: "Select a valid registered device." }, { status: 422, headers: { "Cache-Control": "no-store" } });
  }
  return (await qaAuthenticatedRequest(req, `/api/v1/devices/${deviceId}/locations?limit=50`)).response;
}
