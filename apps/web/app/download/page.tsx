import Link from "next/link";
import { androidRelease } from "../../lib/android-release";

export const dynamic = "force-dynamic";
export default async function Download() {
  const release = await androidRelease();
  return <main className="content"><h1>TraceBack for Android</h1>
    {release ? <section><p>Version {release.version} · Android 7.0 or later · {(release.size / 1048576).toFixed(1)} MB</p>
      <a className="button button-primary" href={`/download/apk?sha256=${release.sha256}`}>Download APK</a>
      <p style={{overflowWrap:"anywhere"}}>SHA-256 <code>{release.sha256}</code></p></section> :
      <p role="status">The signed Android APK is awaiting publication.</p>}
    <Link href="/">Back to TraceBack</Link></main>;
}
