// src/hooks/useChannels.ts
import useSWR, { mutate } from "swr";
import { channelsApi } from "@/lib/api";
import type { Channel } from "@/types";

const fetcher = (fn: () => Promise<any>) => fn().then((r) => r.data);

export function useChannels() {
  const { data, error, isLoading } = useSWR<Channel[]>(
    "channels",
    () => fetcher(channelsApi.list)
  );
  return {
    channels:   data ?? [],
    loading:    isLoading,
    error,
    refresh:    () => mutate("channels"),
    monitored:  (data ?? []).filter((c) => c.is_monitored),
  };
}

// src/hooks/useAutomation.ts
import { automationApi } from "@/lib/api";
import type { AutomationTask, ActivityLog } from "@/types";

export function useTasks() {
  const { data, error, isLoading } = useSWR<AutomationTask[]>(
    "tasks",
    () => fetcher(automationApi.listTasks)
  );
  return {
    tasks:   data ?? [],
    loading: isLoading,
    error,
    refresh: () => mutate("tasks"),
    running: (data ?? []).filter((t) => t.status === "running").length,
    paused:  (data ?? []).filter((t) => t.status === "paused").length,
  };
}

export function useLogs(limit = 50) {
  const { data, error, isLoading } = useSWR<ActivityLog[]>(
    ["logs", limit],
    () => automationApi.getLogs(limit).then((r) => r.data)
  );
  return {
    logs:    data ?? [],
    loading: isLoading,
    error,
    refresh: () => mutate(["logs", limit]),
  };
}
