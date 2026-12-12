import { cookies } from "next/headers";
import Link from "next/link";
import { redirect } from "next/navigation";
import AdminOverview from "./overview";

export const dynamic = "force-dynamic";

export default async function AdminPage() {
  const access = (await cookies()).get("traceback_access")?.value;
  if (!access) redirect("/login?next=admin");
  const api = process.env.TRACEBACK_API_URL;
  const status = api ? await fetch(new URL("/api/v1/auth/security-status", api), {
    headers: { Authorization: `Bearer ${access}` }, cache: "no-store", redirect: "error",
    signal: AbortSignal.timeout(8000),
  }).catch(() => null) : null;
  if (status?.status === 401) redirect("/login?next=admin");
  const data = status?.ok ? await status.json().catch(() => null) : null;
  if (data?.is_admin !== true) {
    if (data) redirect("/location");
    return <main className="content"><h1>Administration unavailable</h1><p role="status">The account service could not verify administrator access. Try again when the service is available.</p></main>;
  }
  return <main className="content"><h1>Administration</h1><p>Administrator account · sensitive counts require a fresh authenticator check.</p><AdminOverview/><p><Link href="/location">Open device recovery</Link></p></main>;
}
