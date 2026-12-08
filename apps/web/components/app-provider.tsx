"use client";
import { createContext, useContext, useEffect, useMemo, useState } from "react";
type AppState={dark:boolean;setDark:(v:boolean)=>void;toast:string;showToast:(s:string)=>void;locale:string;setLocale:(s:string)=>void};
const Context=createContext<AppState|null>(null);
export function AppProvider({children}:{children:React.ReactNode}){const[dark,setDark]=useState(false),[toast,setToast]=useState(""),[locale,setLocale]=useState("EN");useEffect(()=>{document.documentElement.classList.toggle("dark",dark)},[dark]);useEffect(()=>{if(!toast)return;const id=setTimeout(()=>setToast(""),2800);return()=>clearTimeout(id)},[toast]);const value=useMemo(()=>({dark,setDark,toast,showToast:setToast,locale,setLocale}),[dark,toast,locale]);return <Context.Provider value={value}>{children}{toast&&<div className="toast" role="status">{toast}</div>}</Context.Provider>}
export function useApp(){const value=useContext(Context);if(!value)throw new Error("AppProvider missing");return value}
