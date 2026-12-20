import type { Metadata } from "next";
import "./globals.css";
import "maplibre-gl/dist/maplibre-gl.css";
import { AppProvider } from "../components/app-provider";
// The middleware CSP supplies a request-scoped nonce. Next.js can attach it
// only while rendering a request, so nonce-sensitive routes cannot use static
// prerendered HTML.
export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "TraceBack AI — Recovery, with clarity", description: "A consent-first device ownership and recovery experience. Prototype with simulated data." };
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) { return <html lang="en"><body><AppProvider>{children}</AppProvider></body></html>; }
