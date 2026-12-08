import { NextRequest } from "next/server";
import { qaAuthenticatedRequest } from "../../../../lib/qa-local-api";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function GET(req: NextRequest) {
  return (await qaAuthenticatedRequest(req, "/api/v1/devices")).response;
}
