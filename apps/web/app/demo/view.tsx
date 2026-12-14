"use client";

import Link from "next/link";
import { useState } from "react";
import styles from "./demo.module.css";

const devices = [
  { id: "phone", name: "Demo phone", model: "Android · Sample device", place: "Riverside district · Fictional", time: "12 minutes ago", accuracy: "±28 m" },
  { id: "tablet", name: "Demo tablet", model: "Android · Sample device", place: "North park · Fictional", time: "Yesterday · 4:20 PM", accuracy: "±64 m" },
];

export default function DemoView() {
  const [selectedId, setSelectedId] = useState(devices[0].id);
  const [ringNotice, setRingNotice] = useState(false);
  const selected = devices.find((device) => device.id === selectedId) ?? devices[0];

  return <main className={styles.page}>
    <header className={styles.header}>
      <Link href="/" className={styles.brand}>TraceBack <span>AI</span></Link>
      <nav><Link href="/login">Sign in</Link><Link href="/download" className={styles.download}>Download app</Link></nav>
    </header>
    <section className={styles.intro}>
      <span className={styles.badge}>SYNTHETIC DEMO · NO ACCOUNT REQUIRED</span>
      <h1>Recovery, with clarity.</h1>
      <p>Explore the owner experience using fictional devices and locations. This preview is isolated: it does not contact a phone, save data, or call TraceBack APIs.</p>
    </section>
    <section className={styles.workspace} aria-label="Synthetic recovery demo">
      <aside className={styles.panel}>
        <div className={styles.panelHeading}><div><strong>Your devices</strong><small>Sample data only</small></div><span aria-hidden="true">⌖</span></div>
        <div className={styles.deviceList}>
          {devices.map((device) => <button key={device.id} className={`${styles.device} ${selected.id === device.id ? styles.selected : ""}`} onClick={() => { setSelectedId(device.id); setRingNotice(false); }} aria-pressed={selected.id === device.id}>
            <span className={styles.deviceIcon} aria-hidden="true">▯</span><span><strong>{device.name}</strong><small>{device.model}</small></span><span className={styles.chevron}>›</span>
          </button>)}
        </div>
        <div className={styles.deviceDetail}>
          <span className={styles.overline}>LAST SAVED REPORT · DEMO</span>
          <h2>{selected.name}</h2>
          <p className={styles.place}><span aria-hidden="true">●</span> {selected.place}</p>
          <dl><div><dt>Reported</dt><dd>{selected.time}</dd></div><div><dt>Accuracy</dt><dd>{selected.accuracy}</dd></div><div><dt>Connection</dt><dd>Unknown</dd></div><div><dt>Battery</dt><dd>Not reported</dd></div></dl>
        </div>
        <button className={styles.ring} onClick={() => setRingNotice(true)}>Preview ring command</button>
        {ringNotice && <p className={styles.notice} role="status">Demo only. No device was contacted.</p>}
      </aside>
      <div className={styles.mapPanel} aria-label="Illustration of a fictional location; not a real map">
        <div className={styles.mapTop}><strong>Location history</strong><span>DEMO DATA</span></div>
        <div className={styles.map}>
          <div className={styles.water} />
          <div className={`${styles.road} ${styles.roadOne}`} /><div className={`${styles.road} ${styles.roadTwo}`} /><div className={`${styles.road} ${styles.roadThree}`} />
          <span className={`${styles.neighborhood} ${styles.north}`}>North park</span><span className={`${styles.neighborhood} ${styles.south}`}>Riverside district</span>
          <span className={styles.path} /><span className={styles.oldPin} aria-label="Earlier fictional report" /><span className={styles.pin} aria-label="Selected fictional report" />
          <div className={styles.mapCaption}><b>{selected.place}</b><small>Illustrative location · no coordinates</small></div>
        </div>
        <div className={styles.timeline}><span className={styles.timelineDot} /><div><strong>{selected.place}</strong><small>{selected.time} · reported by sample device</small></div><span>{selected.accuracy}</span></div>
        <p className={styles.disclaimer}>The map illustration and all device reports are fictional. This public preview has no connection to an owner account or a live device.</p>
      </div>
    </section>
  </main>;
}
