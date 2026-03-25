// src/components/Providers.tsx
"use client";
import { SWRConfig } from "swr";
import { ReactNode } from "react";
import { api } from "@/lib/api";

// Global SWR fetcher using our axios instance
const fetcher = (url: string) => api.get(url).then((r) => r.data);

export default function Providers({ children }: { children: ReactNode }) {
  return (
    <SWRConfig
      value={{
        fetcher,
        revalidateOnFocus: false,
        dedupingInterval: 5000,
        errorRetryCount: 2,
      }}
    >
      {children}
    </SWRConfig>
  );
}
