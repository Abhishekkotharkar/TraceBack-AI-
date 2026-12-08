import { NextRequest } from "next/server";
import { qaLogin } from "../../../../lib/qa-local-api";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function POST(req: NextRequest) {
  return qaLogin(req);
}
