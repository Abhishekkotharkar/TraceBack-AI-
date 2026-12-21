import OwnerRecoveryViewer from "../../components/owner-recovery-viewer";
import { localQaPortalEnabled, QA_VIEW_COOKIE } from "../../lib/qa-config";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";

export const dynamic = "force-dynamic";

export default async function HistoryPage() {
  // Keep the real owner history behind the same session check as /location.
  // The local QA hint selects only the loopback API; API credentials remain
  // HttpOnly and scoped to /api/qa.
  const jar = await cookies();
  const localView = localQaPortalEnabled() && jar.get(QA_VIEW_COOKIE)?.value === "1";
  if (!jar.has("traceback_access") && !localView) redirect("/login");
  return <OwnerRecoveryViewer allowQa={localView} historyOnly baselineApi={!localView && process.env.TRACEBACK_WEB_BASELINE_API === "1"} />;
}
