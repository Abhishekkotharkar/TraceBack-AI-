import { createReadStream } from "node:fs";
import { Readable } from "node:stream";
import { NextRequest } from "next/server";
import { androidRelease } from "../../../lib/android-release";

export const dynamic = "force-dynamic";
export async function GET(req: NextRequest) {
  const release = await androidRelease();
  if (!release || release.sha256 !== req.nextUrl.searchParams.get("sha256"))
    return new Response("Release unavailable", { status: 404, headers: { "Cache-Control": "no-store" } });
  return new Response(Readable.toWeb(createReadStream(release.file)) as ReadableStream<Uint8Array>, {
    headers: {
      "Content-Type": "application/vnd.android.package-archive",
      "Content-Length": String(release.size), "X-Content-Type-Options": "nosniff",
      "Content-Disposition": `attachment; filename="TraceBack-${release.version}.apk"`,
      "Cache-Control": "public, max-age=86400, immutable",
    },
  });
}
