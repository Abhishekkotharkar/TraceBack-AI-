import { NextRequest, NextResponse } from "next/server";
import { proxyAuthenticatedJson } from "../../../../lib/secure-api";
export async function POST(req: NextRequest) {
  const input = await req.json().catch(() => null);
  if (typeof input?.code !== "string" || !/^\d{6}$/.test(input.code)) return NextResponse.json({ error: "Enter six digits." }, { status: 422 });
  return proxyAuthenticatedJson(req, "/api/v1/auth/mfa/totp/verify", { code: input.code });
}
