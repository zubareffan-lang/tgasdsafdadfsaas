// src/hooks/useAccounts.ts
import useSWR, { mutate } from "swr";
import { accountsApi } from "@/lib/api";
import type { TgAccount, Proxy } from "@/types";

const fetcher = (fn: () => Promise<any>) => fn().then((r) => r.data);

export function useAccounts() {
  const { data, error, isLoading } = useSWR<TgAccount[]>(
    "accounts",
    () => fetcher(accountsApi.list)
  );
  return {
    accounts:  data ?? [],
    loading:   isLoading,
    error,
    refresh:   () => mutate("accounts"),
    active:    (data ?? []).filter((a) => a.status === "active"),
  };
}

export function useProxies() {
  const { data, error, isLoading } = useSWR<Proxy[]>(
    "proxies",
    () => fetcher(accountsApi.listProxies)
  );
  return { proxies: data ?? [], loading: isLoading, error, refresh: () => mutate("proxies") };
}
