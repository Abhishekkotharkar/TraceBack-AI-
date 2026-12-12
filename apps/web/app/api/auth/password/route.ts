import { NextRequest } from "next/server";
import { passwordSession } from "../../../../lib/password-session";
export const POST = (req: NextRequest) => passwordSession(req, false);
