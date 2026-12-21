export const API_BASE =
  typeof window !== "undefined" &&
  window.location.hostname === "127.0.0.1" &&
  window.location.port !== "1420" &&
  window.location.port !== "5173"
    ? window.location.origin
    : "http://127.0.0.1:47821";

export type OpticalMode = "standard" | "advanced" | "original";

export interface HardwareSnapshot {
  os_name: string;
  os_release: string;
  python_version: string;
  cpu_count_logical: number;
  cpu_percent: number;
  ram_total_gb: number;
  ram_used_gb: number;
  ram_free_gb: number;
  ram_percent: number;
  disk_total_gb: number;
  disk_free_gb: number;
  local_time_iso: string;
  timezone: string;
}

export interface TaskRecord {
  task_id: string;
  objective: string;
  priority: string;
  state: string;
  action_type: string;
  approval_required: boolean;
  result_evidence: string;
  error: string;
  updated_at: string;
}

export interface MemoryRecord {
  memory_id: string;
  entity_type: string;
  title: string;
  content: string;
  source: string;
  confidence: number;
  confirmation_status: string;
  tags: string[];
  superseded_by: string | null;
  updated_at: string;
}

export interface Briefing {
  greeting: string;
  window: string;
  allow_interrupt: boolean;
  active_tasks_count: number;
  top_tasks: TaskRecord[];
  recent_memories_count: number;
  connectors_authenticated: number;
  connectors_total: number;
  hardware: HardwareSnapshot;
  provider_mode: string;
}

export interface ConnectorStatus {
  id: string;
  name: string;
  status: string;
  read: boolean;
  write: boolean;
  scope_note: string;
}

export interface VoiceProvider {
  id: string;
  tier: string;
  name: string;
  status: string;
  zero_cost_compatible: boolean;
  languages: string[];
  note: string;
}

export interface AuditEntry {
  audit_id: string;
  correlation_id: string;
  trigger: string;
  objective: string;
  permission_decision: string;
  operation: string;
  target: string;
  result: string;
  evidence: string;
  created_at: string;
}

export interface ContentItem {
  item_id: string;
  title: string;
  stage: string;
  sponsor: string;
  due_date: string;
  notes: string;
  updated_at: string;
}

export interface CommandResponse {
  correlation_id: string;
  path: "FAST_PATH" | "DEEP_PATH" | "BLOCKED";
  optical_mode: OpticalMode;
  advanced_active: boolean;
  reply: string;
  task_id?: string | null;
  provider_status: string;
  permission_decision: string;
  evidence: Record<string, unknown>;
}

export interface ItachiConfig {
  owner_timezone: string;
  work_start: string;
  personal_time: string;
  work_preparation_time: string;
  focus_review_time: string;
  upload_cadence_days: number;
  additional_spending_limit_inr: number;
  autonomy_mode: "Observer" | "Balanced" | "Autonomous";
  discipline_mode: "Disabled" | "Gentle" | "Contextual" | "Authorized Enforcement";
  resource_profile: "Eco" | "Balanced" | "Performance" | "Gaming" | "Recording" | "Heavy AI";
  execution_profile: "Interactive" | "Overnight";
  shutdown_after_overnight: boolean;
  quiet_mode: boolean;
  recording_mode: boolean;
  reduced_motion: boolean;
  optical_theme: "standard" | "original";
  voice_volume: number;
  sfx_volume: number;
}

const TOKEN_STORAGE_KEY = "itachi_ipc_token";

export function getSavedToken(): string {
  const injected =
    typeof window !== "undefined"
      ? (window as unknown as { __ITACHI_TOKEN__?: string }).__ITACHI_TOKEN__
      : undefined;
  if (injected) return injected;
  return localStorage.getItem(TOKEN_STORAGE_KEY) || "";
}

export function setSavedToken(token: string): void {
  localStorage.setItem(TOKEN_STORAGE_KEY, token.trim());
}

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const token = getSavedToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(token ? { "X-ITACHI-Token": token } : {}),
  };
  const res = await fetch(`${API_BASE}${path}`, { ...init, headers });
  if (!res.ok) {
    const detail = await res.text();
    throw new Error(`HTTP ${res.status}: ${detail}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => fetch(`${API_BASE}/api/health`).then((r) => r.json()),
  briefing: () => apiFetch<Briefing>("/api/briefing"),
  config: () => apiFetch<ItachiConfig>("/api/config"),
  updateConfig: (cfg: ItachiConfig) =>
    apiFetch<ItachiConfig>("/api/config", { method: "PUT", body: JSON.stringify(cfg) }),
  command: (text: string, requestAdvanced = false) =>
    apiFetch<CommandResponse>("/api/command", {
      method: "POST",
      body: JSON.stringify({ text, source: "desktop_ui", request_advanced: requestAdvanced }),
    }),
  tasks: () => apiFetch<TaskRecord[]>("/api/tasks"),
  cancelTask: (taskId: string) =>
    apiFetch<TaskRecord>(`/api/tasks/${taskId}/cancel`, { method: "POST" }),
  memories: () => apiFetch<MemoryRecord[]>("/api/memories"),
  addMemory: (title: string, content: string, entity_type = "decision") =>
    apiFetch<MemoryRecord>("/api/memories", {
      method: "POST",
      body: JSON.stringify({ title, content, entity_type, source: "desktop_ui", confirmation_status: "confirmed" }),
    }),
  deleteMemory: (id: string) =>
    apiFetch<{ deleted: boolean }>(`/api/memories/${id}`, { method: "DELETE" }),
  exportMemories: () => apiFetch<MemoryRecord[]>("/api/memories/export"),
  connectors: () => apiFetch<ConnectorStatus[]>("/api/connectors"),
  voice: () => apiFetch<VoiceProvider[]>("/api/voice"),
  audit: () => apiFetch<AuditEntry[]>("/api/audit"),
  content: () => apiFetch<ContentItem[]>("/api/content"),
  addContent: (title: string, stage: string, sponsor: string, due_date: string) =>
    apiFetch<ContentItem>("/api/content", {
      method: "POST",
      body: JSON.stringify({ title, stage, sponsor, due_date, notes: "" }),
    }),
  emergencyStop: () =>
    apiFetch<{ emergency_stopped: boolean; cancelled_tasks: number }>("/api/emergency-stop", { method: "POST" }),
  clearEmergencyStop: () =>
    apiFetch<{ emergency_stopped: boolean }>("/api/emergency-stop/clear", { method: "POST" }),
};
