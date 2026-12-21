import React, { useEffect, useState } from "react";
import {
  api,
  type AuditEntry,
  type Briefing,
  type CommandResponse,
  type ConnectorStatus,
  type ContentItem,
  type ItachiConfig,
  type MemoryRecord,
  type OpticalMode,
  type TaskRecord,
  type VoiceProvider,
  getSavedToken,
  setSavedToken,
} from "./api";
import { OpticalCore } from "./OpticalCore";
import { playCue } from "./sound";

type ViewMode = "Ambient" | "Mission" | "Control Center";
type ControlTab = "Tasks" | "Memory" | "Content" | "Connectors" | "Audit" | "Settings";

export const App: React.FC = () => {
  const [viewMode, setViewMode] = useState<ViewMode>("Mission");
  const [controlTab, setControlTab] = useState<ControlTab>("Tasks");
  const [opticalMode, setOpticalMode] = useState<OpticalMode>("standard");
  const [advancedActive, setAdvancedActive] = useState(false);

  const [tokenInput, setTokenInput] = useState(getSavedToken());
  const [connected, setConnected] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");
  const [briefing, setBriefing] = useState<Briefing | null>(null);
  const [config, setConfig] = useState<ItachiConfig | null>(null);
  const [tasks, setTasks] = useState<TaskRecord[]>([]);
  const [memories, setMemories] = useState<MemoryRecord[]>([]);
  const [connectors, setConnectors] = useState<ConnectorStatus[]>([]);
  const [voiceProviders, setVoiceProviders] = useState<VoiceProvider[]>([]);
  const [audit, setAudit] = useState<AuditEntry[]>([]);
  const [contentItems, setContentItems] = useState<ContentItem[]>([]);

  const [commandText, setCommandText] = useState("");
  const [lastReply, setLastReply] = useState<CommandResponse | null>(null);
  const [newMemTitle, setNewMemTitle] = useState("");
  const [newMemBody, setNewMemBody] = useState("");

  const muted = Boolean(config?.quiet_mode || config?.recording_mode);
  const volume = config?.sfx_volume ?? 0.5;
  const reducedMotion = Boolean(config?.reduced_motion);

  const loadAll = async () => {
    try {
      const [b, c, t, m, conn, v, a, cnt] = await Promise.all([
        api.briefing(),
        api.config(),
        api.tasks(),
        api.memories(),
        api.connectors(),
        api.voice(),
        api.audit(),
        api.content(),
      ]);
      setBriefing(b);
      setConfig(c);
      setTasks(t);
      setMemories(m);
      setConnectors(conn);
      setVoiceProviders(v);
      setAudit(a);
      setContentItems(cnt);
      setConnected(true);
      setErrorMsg("");
      if (c.optical_theme === "original") setOpticalMode("original");
    } catch (err) {
      setConnected(false);
      setErrorMsg(err instanceof Error ? err.message : "Backend unreachable");
    }
  };

  useEffect(() => {
    void loadAll();
    const timer = setInterval(() => {
      if (connected) void api.briefing().then(setBriefing).catch(() => {});
    }, 10000);
    return () => clearInterval(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [connected]);

  const handleSaveToken = () => {
    setSavedToken(tokenInput);
    void loadAll();
    playCue("startup", volume, muted);
  };

  const handleCommand = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!commandText.trim()) return;
    try {
      const res = await api.command(commandText);
      setLastReply(res);
      setOpticalMode(res.optical_mode);
      setAdvancedActive(res.advanced_active);
      setCommandText("");
      if (res.path === "BLOCKED") playCue("warning", volume, muted);
      else if (res.optical_mode === "advanced") playCue("shift", volume, muted);
      else playCue("success", volume, muted);
      await loadAll();
    } catch (err) {
      playCue("error", volume, muted);
      setErrorMsg(err instanceof Error ? err.message : "Command failed");
    }
  };

  const toggleOptical = () => {
    const next: OpticalMode =
      opticalMode === "standard" ? "advanced" : opticalMode === "advanced" ? "original" : "standard";
    setOpticalMode(next);
    setAdvancedActive(false);
    playCue("shift", volume, muted);
  };

  const handleEmergencyStop = async () => {
    await api.emergencyStop();
    playCue("error", volume, muted);
    await loadAll();
  };

  const handleAddMemory = async () => {
    if (!newMemTitle.trim() || !newMemBody.trim()) return;
    await api.addMemory(newMemTitle, newMemBody);
    setNewMemTitle("");
    setNewMemBody("");
    playCue("success", volume, muted);
    await loadAll();
  };

  const handleToggleConfig = async (patch: Partial<ItachiConfig>) => {
    if (!config) return;
    const updated = await api.updateConfig({ ...config, ...patch });
    setConfig(updated);
    if (patch.optical_theme) setOpticalMode(patch.optical_theme);
  };

  if (viewMode === "Ambient") {
    return (
      <div className="app-shell ambient-only">
        <OpticalCore
          mode={opticalMode}
          size={92}
          reducedMotion={reducedMotion}
          advancedActive={advancedActive}
          onClick={() => {
            setViewMode("Mission");
            playCue("startup", volume, muted);
          }}
        />
        <span className="muted">Click optical core to expand ITACHI</span>
      </div>
    );
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <OpticalCore
            mode={opticalMode}
            size={36}
            reducedMotion={reducedMotion}
            advancedActive={advancedActive}
            onClick={toggleOptical}
          />
          <span className="brand-title">ITACHI</span>
          <span className={`badge ${connected ? "ok" : "err"}`}>
            {connected ? "CORE CONNECTED" : "DISCONNECTED"}
          </span>
          {opticalMode === "advanced" && !advancedActive && (
            <span className="badge warn">MANGEKYO PREVIEW</span>
          )}
          {config?.recording_mode && <span className="badge warn">RECORDING QUIET</span>}
        </div>
        <div className="mode-tabs">
          {(["Ambient", "Mission", "Control Center"] as ViewMode[]).map((m) => (
            <button
              key={m}
              type="button"
              className={`btn ${viewMode === m ? "active" : ""}`}
              onClick={() => setViewMode(m)}
            >
              {m}
            </button>
          ))}
          <button type="button" className="btn danger" onClick={handleEmergencyStop}>
            STOP
          </button>
        </div>
      </header>

      {!connected && (
        <div className="panel">
          <h3>Connect Local Core IPC</h3>
          <p className="muted">
            Paste the session token from <code>.itachi_token</code> (generated when starting <code>core/server.py</code>).
          </p>
          <div style={{ display: "flex", gap: 8 }}>
            <input
              type="password"
              value={tokenInput}
              onChange={(e) => setTokenInput(e.target.value)}
              placeholder="X-ITACHI-Token"
            />
            <button type="button" className="btn active" onClick={handleSaveToken}>
              Connect
            </button>
          </div>
          {errorMsg && <span className="badge err">{errorMsg}</span>}
        </div>
      )}

      <main className="main-area">
        {viewMode === "Mission" && (
          <>
            <section className="mission-hero">
              <OpticalCore
                mode={opticalMode}
                size={112}
                reducedMotion={reducedMotion}
                advancedActive={advancedActive}
                onClick={toggleOptical}
              />
              <div className="mission-meta">
                <h2>{briefing ? briefing.greeting : "Waiting for ITACHI Core"}</h2>
                <p>
                  Window: <strong>{briefing?.window ?? "—"}</strong> · Provider:{" "}
                  <strong>{briefing?.provider_mode ?? "offline"}</strong> · Additional Spend:{" "}
                  <strong>INR {config?.additional_spending_limit_inr ?? 0}</strong>
                </p>
                <p style={{ marginTop: 6 }}>
                  Click the optical core to cycle: Standard (3-tomoe) → Advanced (Itachi Mangekyo) → Original.
                </p>
              </div>
            </section>

            <div className="grid-2">
              <div className="panel">
                <h3>Actual Host Telemetry</h3>
                <div className="stat-row">
                  <span>OS</span>
                  <span>{briefing?.hardware.os_name} {briefing?.hardware.os_release ?? "—"}</span>
                </div>
                <div className="stat-row">
                  <span>CPU Logical Cores</span>
                  <span>{briefing?.hardware.cpu_count_logical ?? "—"}</span>
                </div>
                <div className="stat-row">
                  <span>RAM Free / Total</span>
                  <span>
                    {briefing ? `${briefing.hardware.ram_free_gb} / ${briefing.hardware.ram_total_gb} GB (${briefing.hardware.ram_percent}%)` : "—"}
                  </span>
                </div>
                <div className="stat-row">
                  <span>Disk Free</span>
                  <span>{briefing ? `${briefing.hardware.disk_free_gb} GB` : "—"}</span>
                </div>
              </div>

              <div className="panel">
                <h3>Active Priorities & Connectors</h3>
                <div className="stat-row">
                  <span>Active Tasks</span>
                  <span>{briefing?.active_tasks_count ?? 0}</span>
                </div>
                <div className="stat-row">
                  <span>Recent Confirmed Memories</span>
                  <span>{briefing?.recent_memories_count ?? 0}</span>
                </div>
                <div className="stat-row">
                  <span>Authenticated Connectors</span>
                  <span>
                    {briefing ? `${briefing.connectors_authenticated} / ${briefing.connectors_total}` : "0 / 0"}
                  </span>
                </div>
                <div className="stat-row">
                  <span>Autonomy / Discipline</span>
                  <span>
                    {config ? `${config.autonomy_mode} / ${config.discipline_mode}` : "—"}
                  </span>
                </div>
              </div>
            </div>
          </>
        )}

        {viewMode === "Control Center" && (
          <div className="panel">
            <div className="mode-tabs" style={{ flexWrap: "wrap" }}>
              {(["Tasks", "Memory", "Content", "Connectors", "Audit", "Settings"] as ControlTab[]).map((tab) => (
                <button
                  key={tab}
                  type="button"
                  className={`btn ${controlTab === tab ? "active" : ""}`}
                  onClick={() => setControlTab(tab)}
                >
                  {tab}
                </button>
              ))}
            </div>

            {controlTab === "Tasks" && (
              <div style={{ display: "flex", flexDirection: "column", gap: 6, marginTop: 8 }}>
                {tasks.length === 0 && <p className="muted">No tasks yet. Use the command bar: <code>add task ...</code></p>}
                {tasks.map((t) => (
                  <div key={t.task_id} className="list-item">
                    <div>
                      <strong>{t.objective}</strong>
                      <div className="muted">{t.task_id} · {t.action_type}</div>
                    </div>
                    <div style={{ display: "flex", gap: 6, alignItems: "center" }}>
                      <span className={`badge ${t.state === "SUCCEEDED" ? "ok" : t.state === "WAITING_FOR_APPROVAL" ? "warn" : "info"}`}>
                        {t.state}
                      </span>
                      {t.state !== "CANCELLED" && t.state !== "SUCCEEDED" && (
                        <button
                          type="button"
                          className="btn danger"
                          onClick={() => void api.cancelTask(t.task_id).then(loadAll)}
                        >
                          Cancel
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}

            {controlTab === "Memory" && (
              <div style={{ display: "flex", flexDirection: "column", gap: 8, marginTop: 8 }}>
                <div style={{ display: "flex", gap: 8 }}>
                  <input value={newMemTitle} onChange={(e) => setNewMemTitle(e.target.value)} placeholder="Title" />
                  <input value={newMemBody} onChange={(e) => setNewMemBody(e.target.value)} placeholder="Confirmed fact or decision" />
                  <button type="button" className="btn active" onClick={handleAddMemory}>Save</button>
                </div>
                {memories.length === 0 && <p className="muted">No memories saved yet.</p>}
                {memories.map((m) => (
                  <div key={m.memory_id} className="list-item">
                    <div>
                      <strong>{m.title}</strong>
                      <div className="muted">{m.content}</div>
                    </div>
                    <button
                      type="button"
                      className="btn danger"
                      onClick={() => void api.deleteMemory(m.memory_id).then(loadAll)}
                    >
                      Delete
                    </button>
                  </div>
                ))}
              </div>
            )}

            {controlTab === "Content" && (
              <div style={{ display: "flex", flexDirection: "column", gap: 6, marginTop: 8 }}>
                {contentItems.length === 0 && <p className="muted">Creator pipeline empty.</p>}
                {contentItems.map((c) => (
                  <div key={c.item_id} className="list-item">
                    <div>
                      <strong>{c.title}</strong>
                      <div className="muted">{c.sponsor ? `Sponsor: ${c.sponsor}` : "No sponsor"} · Due: {c.due_date || "TBD"}</div>
                    </div>
                    <span className="badge info">{c.stage}</span>
                  </div>
                ))}
              </div>
            )}

            {controlTab === "Connectors" && (
              <div className="grid-2" style={{ marginTop: 8 }}>
                <div className="panel">
                  <h3>Service Connectors</h3>
                  {connectors.map((c) => (
                    <div key={c.id} className="stat-row">
                      <span>{c.name}</span>
                      <span className="badge warn">{c.status}</span>
                    </div>
                  ))}
                </div>
                <div className="panel">
                  <h3>Voice Providers</h3>
                  {voiceProviders.map((v) => (
                    <div key={v.id} className="stat-row">
                      <span>{v.tier}: {v.name}</span>
                      <span className={`badge ${v.status === "available" ? "ok" : "warn"}`}>{v.status}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {controlTab === "Audit" && (
              <div style={{ display: "flex", flexDirection: "column", gap: 6, marginTop: 8 }}>
                {audit.length === 0 && <p className="muted">No audit entries yet.</p>}
                {audit.map((a) => (
                  <div key={a.audit_id} className="list-item">
                    <div>
                      <strong>{a.operation}</strong>: {a.objective}
                      <div className="muted">{a.created_at} · {a.evidence}</div>
                    </div>
                    <span className={`badge ${a.permission_decision === "deny" ? "err" : a.permission_decision === "require_approval" ? "warn" : "ok"}`}>
                      {a.permission_decision}
                    </span>
                  </div>
                ))}
              </div>
            )}

            {controlTab === "Settings" && config && (
              <div className="grid-2" style={{ marginTop: 8 }}>
                <div className="panel">
                  <h3>Modes & Accessibility</h3>
                  <div className="stat-row">
                    <span>Quiet Mode</span>
                    <button type="button" className={`btn ${config.quiet_mode ? "active" : ""}`} onClick={() => void handleToggleConfig({ quiet_mode: !config.quiet_mode })}>
                      {config.quiet_mode ? "ON" : "OFF"}
                    </button>
                  </div>
                  <div className="stat-row">
                    <span>Recording Protection</span>
                    <button type="button" className={`btn ${config.recording_mode ? "active" : ""}`} onClick={() => void handleToggleConfig({ recording_mode: !config.recording_mode })}>
                      {config.recording_mode ? "ON" : "OFF"}
                    </button>
                  </div>
                  <div className="stat-row">
                    <span>Reduced Motion</span>
                    <button type="button" className={`btn ${config.reduced_motion ? "active" : ""}`} onClick={() => void handleToggleConfig({ reduced_motion: !config.reduced_motion })}>
                      {config.reduced_motion ? "ON" : "OFF"}
                    </button>
                  </div>
                  <div className="stat-row">
                    <span>Optical Theme</span>
                    <button
                      type="button"
                      className="btn"
                      onClick={() => void handleToggleConfig({ optical_theme: config.optical_theme === "standard" ? "original" : "standard" })}
                    >
                      {config.optical_theme}
                    </button>
                  </div>
                </div>
                <div className="panel">
                  <h3>Emergency Controls</h3>
                  <p className="muted">Emergency stop pauses all active and queued tasks immediately.</p>
                  <div style={{ display: "flex", gap: 8 }}>
                    <button type="button" className="btn danger" onClick={handleEmergencyStop}>Emergency Stop</button>
                    <button type="button" className="btn" onClick={() => void api.clearEmergencyStop().then(loadAll)}>Clear Stop</button>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}
      </main>

      {lastReply && (
        <div className="reply-box">
          <strong>[{lastReply.path} · {lastReply.provider_status}]</strong> {lastReply.reply}
        </div>
      )}

      <form className="command-bar" onSubmit={handleCommand}>
        <input
          value={commandText}
          onChange={(e) => setCommandText(e.target.value)}
          placeholder="Try: status · remember <fact> · add task <objective> · mangekyo"
        />
        <button type="submit" className="btn active">Send</button>
      </form>
    </div>
  );
};
