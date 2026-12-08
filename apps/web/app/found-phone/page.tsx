import Link from "next/link";

export default function FoundPhonePage() {
  return <main className="welcome">
    <section className="welcome-left">
      <Link className="brand" href="/">TraceBack AI</Link>
      <div className="eyebrow">SAFE FOUND-PHONE GUIDANCE</div>
      <h1>Found a phone?</h1>
      <p>Keep the phone secure. Don’t try to unlock it or inspect private information. If the lock screen shows owner-provided contact details, use those. Otherwise hand it to a nearby staffed lost-property desk, carrier store, or local authorities.</p>
      <div className="security-banner"><div className="security-copy"><strong>Guest privacy</strong><p>A finder cannot search for a device, see its location, or look up its owner in this portal. Public QR/contact relay is not connected in this local QA build.</p></div></div>
      <div style={{display:"flex",gap:10,marginTop:18,flexWrap:"wrap"}}>
        <Link href="/login?guest=1" className="button button-primary">Help the owner sign in</Link>
        <Link href="/" className="button">Back to portal</Link>
      </div>
    </section>
    <section className="welcome-right" aria-label="Owner recovery option">
      <div className="welcome-card"><div className="eyebrow">LOST YOUR OWN PHONE?</div><h2>Use your owner account</h2><p>Open the recovery portal from another device and sign in as the owner. The location shown is the last authorized report received by the server; it may be stale or unavailable.</p><Link href="/login" className="button button-primary">Find my phone</Link></div>
    </section>
  </main>;
}
