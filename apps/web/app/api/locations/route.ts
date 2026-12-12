import { NextRequest, NextResponse } from "next/server";
import { proxyAuthenticatedJson } from "../../../lib/secure-api";

export const dynamic = "force-dynamic";
export async function GET(req: NextRequest) {
  const id = req.nextUrl.searchParams.get("device_id") ?? "";
  if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(id)) {
    return NextResponse.json({ error: "Select a valid registered device." }, { status: 422, headers: { "Cache-Control": "no-store" } });
  }
  const params = new URLSearchParams({ limit: "100" });
  for (const key of ["start_at", "end_at", "cursor"] as const) {
    const value = req.nextUrl.searchParams.get(key);
    if (value) params.set(key, value);
  }
  // FastAPI checks ownership, epoch and consent; a UUID grants no authority.
  return proxyAuthenticatedJson(req, `/api/v1/devices/${id}/locations?${params.toString()}`);
}

export async function DELETE(req: NextRequest) {
  const id = req.nextUrl.searchParams.get("device_id") ?? "";
  if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(id)) {
    return NextResponse.json({ error: "Select a valid registered device." }, { status: 422, headers: { "Cache-Control": "no-store" } });
  }
  return proxyAuthenticatedJson(req, `/api/v1/devices/${id}/locations`);
}
