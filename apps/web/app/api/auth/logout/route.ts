import { NextRequest } from "next/server";
import { proxyAuthenticatedJson } from "../../../../lib/secure-api";

export async function POST(req: NextRequest) {
  const response = await proxyAuthenticatedJson(req, "/api/v1/auth/logout");
  if (response.status !== 403) {
    response.cookies.delete({ name: "traceback_access", path: "/" });
    response.cookies.delete({ name: "traceback_refresh", path: "/api" });
  }
  return response;
}
