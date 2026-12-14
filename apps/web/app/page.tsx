"use client";

import Link from "next/link";
import { Icon } from "../components/icons";
import { useApp } from "../components/app-provider";

export default function Landing() {
  const { dark, setDark, locale, setLocale } = useApp();
  return <main className="welcome">
    <section className="welcome-left">
      <Link className="brand" href="/"><span className="brand-icon"><Icon.Shield size={19}/></span><span className="brand-name">TraceBack AI</span></Link>
      <div className="sim-chip" style={{width:"max-content"}}><span className="sim-dot"/>OWNER-AUTHORIZED RECOVERY</div>
      <h1>Find your phone.<br/><span>Know what was saved.</span></h1>
      <p>Owners and administrators use this same TraceBack sign-in. Access is determined by the account role verified by the server.</p>
      <p>Use one TraceBack sign-in for owner or administrator access. Owners can check a registered phone’s last server-synced location, timestamp and accuracy. A phone-only location is never shown remotely.</p>
      <div style={{display:"flex",gap:10,marginTop:18,flexWrap:"wrap"}}>
        <Link href="/login" className="button button-primary">Find my phone <Icon.ArrowRight size={15}/></Link>
        <Link href="/login?register=1" className="button">Create account</Link>
        <Link href="/demo" className="button">Try Live Demo</Link>
      </div>
      <div style={{display:"flex",gap:10,marginTop:12,flexWrap:"wrap"}}>
        <Link href="/login?guest=1" className="text-link">Helping someone else?</Link>
        <Link href="/found-phone" className="text-link">I found a phone</Link>
      </div>
      <div style={{marginTop:"auto",paddingTop:36,display:"flex",gap:18}}>
        <Link href="/download">Download Android app</Link>
      </div>
    </section>
    <section className="welcome-right" aria-label="Recovery steps">
      <div className="welcome-card" style={{maxWidth:430}}>
        <div className="eyebrow">RECOVERY FLOW</div>
        <h2 style={{margin:"9px 0 16px",fontSize:23}}>Your account. Your devices.</h2>
        {["Sign in as the device owner", "Select the registered phone", "Review its last saved server report"].map((item,index)=><div key={item} className="settings-row"><span className="settings-icon" style={{color:"#168a91",fontWeight:800}}>{index+1}</span><div className="settings-main"><div className="settings-title">{item}</div></div></div>)}
        <p style={{fontSize:11,lineHeight:1.6,color:"#71818b",marginTop:15}}>Location is visible only to the authenticated owner. A helper must let the owner sign in; guest mode does not reveal devices to the helper.</p>
      </div>
      <div style={{position:"absolute",top:20,right:22,display:"flex",gap:8}}>
        <button className="button" onClick={()=>setDark(!dark)} aria-label="Toggle dark mode">{dark?<Icon.Sun size={15}/>:<Icon.Moon size={15}/>}</button>
        <button className="button" onClick={()=>setLocale(locale==="EN"?"HI":locale==="HI"?"MR":"EN")} aria-label="Change language">{locale}</button>
      </div>
    </section>
  </main>;
}
