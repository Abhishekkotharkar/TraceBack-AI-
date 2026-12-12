import { NextRequest } from "next/server";
import { proxyAuthenticatedJson } from "../../../../lib/secure-api";
export const GET = (req: NextRequest) => proxyAuthenticatedJson(req, "/api/v1/admin/overview");
