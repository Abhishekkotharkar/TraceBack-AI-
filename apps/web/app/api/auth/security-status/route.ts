import { NextRequest } from "next/server";
import { proxyAuthenticatedJson } from "../../../../lib/secure-api";

export const dynamic = "force-dynamic";

export async function GET(req: NextRequest) {
  return proxyAuthenticatedJson(req, "/api/v1/auth/security-status");
}
