"use client";

import { useEffect, useState } from "react";
import { Icon } from "@/components/design/icons";

const TOAST_EVENT = "canaryeye:toast";

/** Fire the single global toast (clipboard confirmations). */
export function showToast(message: string) {
  window.dispatchEvent(new CustomEvent<string>(TOAST_EVENT, { detail: message }));
}

export function Toaster() {
  const [message, setMessage] = useState("");

  useEffect(() => {
    let timer: number | undefined;
    const onToast = (event: Event) => {
      setMessage((event as CustomEvent<string>).detail);
      window.clearTimeout(timer);
      timer = window.setTimeout(() => setMessage(""), 1800);
    };
    window.addEventListener(TOAST_EVENT, onToast);
    return () => {
      window.clearTimeout(timer);
      window.removeEventListener(TOAST_EVENT, onToast);
    };
  }, []);

  if (!message) return null;

  return (
    <div className="toast" role="status">
      <Icon name="check" /> {message}
    </div>
  );
}
