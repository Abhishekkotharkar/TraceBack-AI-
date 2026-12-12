import LoginForm from "./login-form";
import { localQaPortalEnabled } from "../../lib/qa-config";

export const dynamic = "force-dynamic";

export default function LoginPage() {
  return <LoginForm allowLocalQa={localQaPortalEnabled()} />;
}
