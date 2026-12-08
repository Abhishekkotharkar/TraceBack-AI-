import { NextRequest } from "next/server";
import { proxyAuthenticatedJson } from "../../../../lib/secure-api";

export async function POST(req: NextRequest) {
  const body = await req.json().catch(() => null);
  if (!body || typeof body.token !== "string" || body.token.length < 40 || body.token.length > 128 || typeof body.imei !== "string" || !/^\d{15}$/.test(body.imei) || (body.escalate !== undefined && typeof body.escalate !== "boolean")) {
    return Response.json({ error: "Enter a valid seller authorization token and 15-digit IMEI." }, { status: 422, headers: { "Cache-Control": "no-store" } });
  }
  return proxyAuthenticatedJson(req, "/api/v1/retailer/device-checks", { token: body.token, imei: body.imei, escalate: body.escalate === true });
}
