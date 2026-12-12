import { NextRequest, NextResponse } from "next/server";
import { proxyAuthenticatedJson } from "../../../lib/secure-api";

export const dynamic = "force-dynamic";
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

export async function POST(request: NextRequest) {
  const deviceId = request.nextUrl.searchParams.get("device_id") ?? "";
  if (!UUID.test(deviceId)) return NextResponse.json({ error: "Choose a valid registered device." }, { status: 422, headers: { "Cache-Control": "no-store" } });
  const input = await request.json().catch(() => null) as null | { question?: unknown; use_local_ollama?: unknown; include_incident_report?: unknown };
  if (!input || typeof input.question !== "string" || input.question.trim().length < 2 || input.question.length > 800 ||
      (input.use_local_ollama !== undefined && typeof input.use_local_ollama !== "boolean") ||
      (input.include_incident_report !== undefined && typeof input.include_incident_report !== "boolean")) {
    return NextResponse.json({ error: "Enter a recovery question of 2–800 characters." }, { status: 422, headers: { "Cache-Control": "no-store" } });
  }
  return proxyAuthenticatedJson(request, `/api/v1/devices/${deviceId}/recovery-assistant`, {
    question: input.question.trim(), use_local_ollama: input.use_local_ollama === true,
    include_incident_report: input.include_incident_report === true,
  });
}
