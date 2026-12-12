import { NextRequest, NextResponse } from "next/server";
import { proxyAuthenticatedJson } from "../../../lib/secure-api";

export const dynamic = "force-dynamic";
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
const ACTIONS = new Set(["ring", "stop_ringing", "lost_mode_enable", "lost_mode_disable", "lost_contact_message", "request_location", "complete_recovery"]);

export async function GET(request: NextRequest) {
  const deviceId = request.nextUrl.searchParams.get("device_id") ?? "";
  const limit = Number(request.nextUrl.searchParams.get("limit") ?? "50");
  if (!UUID.test(deviceId) || !Number.isInteger(limit) || limit < 1 || limit > 100) {
    return NextResponse.json({ error: "Choose a valid device and history limit." }, { status: 422, headers: { "Cache-Control": "no-store" } });
  }
  return proxyAuthenticatedJson(request, `/api/v1/devices/${deviceId}/remote-commands?limit=${limit}`);
}

export async function POST(request: NextRequest) {
  const deviceId = request.nextUrl.searchParams.get("device_id") ?? "";
  if (!UUID.test(deviceId)) return NextResponse.json({ error: "Choose a valid registered device." }, { status: 422, headers: { "Cache-Control": "no-store" } });
  const input = await request.json().catch(() => null) as null | { action?: unknown; message?: unknown; expires_in_seconds?: unknown; idempotency_key?: unknown };
  if (!input || typeof input.action !== "string" || !ACTIONS.has(input.action)) return NextResponse.json({ error: "Choose a supported recovery action." }, { status: 422, headers: { "Cache-Control": "no-store" } });
  const message = typeof input.message === "string" ? input.message.trim().replace(/\s+/g, " ") : undefined;
  if (input.action === "lost_contact_message" && (!message || message.length > 160)) return NextResponse.json({ error: "Contact messages must be 1–160 characters." }, { status: 422, headers: { "Cache-Control": "no-store" } });
  if (input.action !== "lost_contact_message" && input.message !== undefined) return NextResponse.json({ error: "This action does not accept a message." }, { status: 422, headers: { "Cache-Control": "no-store" } });
  const ttl = input.expires_in_seconds === undefined ? (input.action === "ring" ? 60 : 300) : Number(input.expires_in_seconds);
  if (!Number.isInteger(ttl) || ttl < 1 || ttl > (input.action === "ring" || input.action === "stop_ringing" ? 60 : 900)) return NextResponse.json({ error: "Command expiry is outside the allowed range." }, { status: 422, headers: { "Cache-Control": "no-store" } });
  const idempotency = typeof input.idempotency_key === "string" && UUID.test(input.idempotency_key) ? input.idempotency_key : crypto.randomUUID();
  const body = { action: input.action, ...(message ? { message } : {}), expires_in_seconds: ttl, idempotency_key: idempotency };
  return proxyAuthenticatedJson(request, `/api/v1/devices/${deviceId}/remote-commands`, body);
}
