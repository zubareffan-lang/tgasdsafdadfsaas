// src/types/index.ts

// ── Auth ─────────────────────────────────────────────────────
export interface TokenResponse {
  access_token: string;
  token_type: string;
}

// ── Accounts ─────────────────────────────────────────────────
export type AccountStatus = "active" | "inactive" | "banned" | "flood_wait";

export interface TgAccount {
  id: string;
  phone: string;
  username?: string;
  first_name?: string;
  last_name?: string;
  status: AccountStatus;
  last_seen?: string;
  proxy_id?: string;
}

export interface Proxy {
  id: string;
  label?: string;
  protocol: "socks5" | "http" | "mtproto";
  host: string;
  port: number;
  username?: string;
  is_active: boolean;
  latency_ms?: number;
}

export interface ImportSessionPayload {
  phone: string;
  api_id: number;
  api_hash: string;
  session_string: string;
  proxy_id?: string;
}

export interface ProxyCreatePayload {
  label?: string;
  protocol: string;
  host: string;
  port: number;
  username?: string;
  password?: string;
}

// ── Channels ─────────────────────────────────────────────────
export interface Channel {
  id: string;
  tg_id?: number;
  username?: string;
  title?: string;
  description?: string;
  member_count?: number;
  avg_views?: number;
  avg_reactions?: number;
  post_frequency?: number;
  engagement_rate?: number;
  ai_score?: number;
  category?: string;
  language: string;
  is_monitored: boolean;
  last_analyzed?: string;
}

export interface ChannelSearchResult {
  tg_id: number;
  username: string;
  title: string;
  members: number;
}

// ── Automation ───────────────────────────────────────────────
export type TaskType    = "comment" | "reaction" | "watch" | "schedule_post" | "update_profile";
export type TaskStatus  = "pending" | "running" | "paused" | "completed" | "failed";
export type PersonaType = "expert" | "friendly" | "informative";

export interface TaskConfig {
  auto_comment?: boolean;
  auto_react?: boolean;
  edit_after_seconds?: number;
}

export interface AutomationTask {
  id: string;
  account_id: string;
  channel_id?: string;
  task_type: TaskType;
  persona: PersonaType;
  config: TaskConfig;
  status: TaskStatus;
  next_run?: string;
  last_run?: string;
  run_count: number;
}

export interface TaskCreatePayload {
  account_id: string;
  channel_id: string;
  task_type: TaskType;
  persona: PersonaType;
  config: TaskConfig;
}

// ── Activity Logs ─────────────────────────────────────────────
export type EventType =
  | "comment_sent"
  | "reaction_added"
  | "message_edited"
  | "profile_updated"
  | "error";

export interface ActivityLog {
  id: string;
  account_id?: string;
  task_id?: string;
  channel_id?: string;
  event_type: EventType;
  message_id?: number;
  details?: Record<string, unknown>;
  success: boolean;
  error_msg?: string;
  created_at: string;
}

// ── Scheduled Posts ───────────────────────────────────────────
export type PostStatus = "scheduled" | "posted" | "failed" | "cancelled";

export interface ScheduledPost {
  id: string;
  account_id: string;
  channel_id: string;
  content: string;
  media_urls?: string[];
  scheduled_at: string;
  posted_at?: string;
  tg_message_id?: number;
  status: PostStatus;
  auto_edit_at?: string;
  edit_content?: string;
}

export interface ScheduledPostPayload {
  account_id: string;
  channel_id: string;
  content: string;
  scheduled_at: string;
  auto_edit_at?: string;
  edit_content?: string;
}

// ── UI helpers ───────────────────────────────────────────────
export type BadgeVariant =
  | "active" | "inactive" | "banned" | "flood_wait"
  | "running" | "paused"  | "pending"
  | "error"   | "success";
