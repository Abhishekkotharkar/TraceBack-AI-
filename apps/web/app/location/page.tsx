import OwnerRecoveryViewer from "../../components/owner-recovery-viewer";
import { localQaPortalEnabled, QA_VIEW_COOKIE } from "../../lib/qa-config";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";

export const dynamic = "force-dynamic";

export default async function LocationPage() {
  // Keep the owner portal private even if this route is mounted without the
  // application middleware (for example, behind a misconfigured proxy).
  const jar = await cookies();
  const localView = localQaPortalEnabled() && jar.get(QA_VIEW_COOKIE)?.value === "1";
  if (!jar.has("traceback_access") && !localView) redirect("/login");
  return <OwnerRecoveryViewer allowQa={localView} baselineApi={!localView && process.env.TRACEBACK_WEB_BASELINE_API === "1"} />;
}
