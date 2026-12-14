import OwnerRecoveryViewer from "../../components/owner-recovery-viewer";
import { localQaPortalEnabled } from "../../lib/qa-config";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";

export const dynamic = "force-dynamic";

export default async function LocationPage() {
  // Keep the owner portal private even if this route is mounted without the
  // application middleware (for example, behind a misconfigured proxy).
  if (!(await cookies()).has("traceback_access")) redirect("/login");
  return <OwnerRecoveryViewer allowQa={localQaPortalEnabled()} />;
}
