import OwnerRecoveryViewer from "../../components/owner-recovery-viewer";
import { localQaPortalEnabled } from "../../lib/qa-config";

export const dynamic = "force-dynamic";

export default function LocationPage() {
  return <OwnerRecoveryViewer allowQa={localQaPortalEnabled()} />;
}
