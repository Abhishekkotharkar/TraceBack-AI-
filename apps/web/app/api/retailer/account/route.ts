import { NextRequest } from "next/server";
import { proxyAuthenticatedJson } from "../../../../lib/secure-api";

export async function GET(req: NextRequest) {
  return proxyAuthenticatedJson(req, "/api/v1/retailer/account");
}

export async function POST(req: NextRequest) {
  const body = await req.json().catch(() => null);
  if (!body || typeof body.business_name !== "string" || body.business_name.trim().length < 2 || body.business_name.trim().length > 120) {
    return Response.json({ error: "Enter a business name between 2 and 120 characters." }, { status: 422, headers: { "Cache-Control": "no-store" } });
  }
  return proxyAuthenticatedJson(req, "/api/v1/retailer/accounts", { business_name: body.business_name.trim() });
}
