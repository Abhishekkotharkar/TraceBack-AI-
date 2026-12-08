import { NextRequest } from "next/server";
import { qaRegister } from "../../../../lib/qa-local-api";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function POST(req: NextRequest) {
  return qaRegister(req);
}
