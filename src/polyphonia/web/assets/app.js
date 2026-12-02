/* Polyphonia 人文控制台前端逻辑 / Polyphonia humanist console client */
(() => {
  "use strict";

  // 双语词典（默认中文优先）/ Bilingual UI dictionary (Chinese-first default)
  const I18N = {
    zh: {
      brandSub: "复调协奏 · 异构 Agent 控制面",
      navDeck: "控制台",
      navLedger: "派单账本",
      navConnect: "MCP 与 A2A",
      btnRefresh: "刷新",
      hostsEyebrow: "节点与算力",
      hostsTitle: "主机与 GPU",
      btnAddHost: "+ 主机",
      voicesEyebrow: "异构声部",
      voicesTitle: "Agent 适配器",
      btnAddAdapter: "+ 自定义",
      voicesNote: "一键启用或停用不同 Coding Agent 工具，主 Agent 通过 MCP 自动感知变更。",
      heroEyebrow: "ZERO-DAEMON MULTI-HOST ORCHESTRATION",
      heroTitle: "跨机异构 Coding Agent 协同台",
      heroDesc: "零远端常驻守护进程，复用标准 SSH 与各工具原生会话存储；以只读护栏与显存门禁保护正在运行的实验与代码库。",
      kpiHosts: "在线节点",
      kpiGpus: "空闲 GPU",
      kpiVoices: "启用声部",
      kpiSessions: "实时会话",
      sessionsEyebrow: "LIVE OBSERVATION",
      sessionsTitle: "实时会话与只读窥探",
      searchSessions: "筛选标题、路径或 ID…",
      peekReadOnly: "只读窥探 · 零锁表",
      btnUseTarget: "填入派单台",
      composerEyebrow: "POLICY-FIRST DISPATCH",
      composerTitle: "护栏协同派单",
      tabStandard: "标准派单",
      tabReview: "跨模型只读复核",
      lblHost: "目标主机",
      lblAdapter: "执行声部",
      lblTargetSession: "目标会话（可选）",
      btnClear: "清除",
      phTargetSession: "留空则启动一次性任务",
      lblCwd: "工作目录 (cwd)",
      lblRepoScope: "仓库范围护栏（可选，逗号分隔）",
      phRepoScope: "默认继承主机 allowed_repos",
      lblSandbox: "执行权限",
      modeReadOnly: "只读 · Read-Only",
      modeWrite: "写入 · Write",
      lblGpuPolicy: "GPU 门禁",
      gpuForbid: "禁止 GPU",
      gpuAllow: "允许",
      gpuRequireFree: "要求空闲卡",
      lblMinGpus: "最少空闲卡",
      lblTimeout: "超时 (s)",
      lblWait: "等待本轮回复",
      lblPrompt: "协同指令",
      phPrompt: "例如：只读检查当前仓库改动与测试缺口，列出问题与修复建议；禁止启动 GPU 任务。",
      reviewLockNote: "跨模型复核由后端强制锁定为 只读模式 + 禁止 GPU，确保审阅声部无法修改代码或抢占实验卡。",
      lblReviewQuestion: "复核焦点（问题或核查清单）",
      phReviewQuestion: "例如：核查并发安全、路径越界与边界回归测试是否完整。",
      lblReviewDiff: "待审 Diff 或代码片段（可选）",
      phReviewDiff: "粘贴 git diff 或关键代码段…",
      btnDispatch: "发送护栏指令",
      btnCrossReview: "发起只读复核",
      ledgerEyebrow: "SQLITE AUDIT TRAIL",
      ledgerTitle: "跨 Agent 派单与护栏拦截账本",
      fltAll: "全部",
      fltCompleted: "已完成",
      fltQueued: "已入队",
      fltRejected: "护栏拦截",
      fltFailed: "失败",
      mcpEyebrow: "PRIMARY AGENT PLUGIN SURFACE",
      mcpTitle: "一键接入主交互 Agent (MCP)",
      btnCopy: "复制配置",
      btnCopyJson: "复制 JSON",
      mcpToolsTitle: "暴露给主 Agent 的 7 个受控 MCP 工具",
      a2aTitle: "/.well-known/agent-card.json",
      rawCardToggle: "查看完整 Agent Card JSON",
      modalHostEyebrow: "ZERO-DAEMON NODE",
      modalHostTitle: "添加主机节点",
      lblNodeName: "节点名称 *",
      lblNodeKind: "连接类型",
      lblNodeLabel: "显示名称",
      lblSshTarget: "SSH Host 别名 *",
      lblProxyUrl: "远端代理（可选）",
      lblPathPrefix: "PATH 前缀（可选）",
      lblAllowedRepos: "允许访问的仓库根目录（逗号分隔）",
      btnCancel: "取消",
      btnSaveHost: "保存节点",
      modalAdapterEyebrow: "DECLARATIVE CLI VOICE",
      modalAdapterTitle: "添加自定义 Coding CLI 适配器",
      lblAdapterId: "适配器标识 *",
      lblAdapterLabel: "显示名称",
      lblBinary: "可执行文件名 *",
      lblPromptMode: "Prompt 输入方式",
      lblRoArgs: "只读参数（空格分隔）",
      lblWrArgs: "写入参数（空格分隔）",
      lblPromptFlag: "Prompt Flag（可选）",
      lblCwdFlag: "CWD Flag（可选）",
      lblDescription: "简短说明",
      btnSaveAdapter: "注册适配器",
      loading: "正在探测本机与远端节点…",
      allHosts: "全部主机",
      allAdapters: "全部声部",
      probe: "探测",
      del: "删除",
      deepDriver: "深度会话",
      cliDriver: "CLI 声部",
      gpuFree: "空闲",
      gpuBusy: "占用",
      noGpuNote: "CPU / 统一内存节点（无独立 CUDA 卡）",
      noSessions: "当前筛选条件下暂无活跃会话。启用 Codex / Antigravity 或添加 SSH 主机后可自动发现。",
      peek: "只读窥探",
      target: "定向派单",
      noTurns: "该会话暂无可显示的事件记录。",
      emptyLedger: "暂无派单记录。在控制台发送一条只读检查或跨模型复核后，审计回执会保存在本地 SQLite 账本中。",
      copied: "已复制到剪贴板",
      snippetHints: {
        antigravity: "将下方 JSON 写入 Antigravity MCP 配置文件，重启或刷新后主 Agent 即可直接调度本机与 SSH 服务器上的异构声部。",
        codex: "将下方 TOML 追加至 ~/.codex/config.toml，Codex 即可通过标准 MCP stdio 调用 Polyphonia 的 7 个工具。",
        claude: "将下方 JSON 合并到 Claude Code 的 MCP 配置中，Claude Code 即可与 Codex、Kimi Code、QCoder、dsh 协同工作。",
      },
    },
    en: {
      brandSub: "Multi-Host Coding Agent Control Plane",
      navDeck: "Control Deck",
      navLedger: "Dispatch Ledger",
      navConnect: "MCP & A2A",
      btnRefresh: "Refresh",
      hostsEyebrow: "NODES & COMPUTE",
      hostsTitle: "Hosts & GPUs",
      btnAddHost: "+ Host",
      voicesEyebrow: "HETEROGENEOUS VOICES",
      voicesTitle: "Agent Adapters",
      btnAddAdapter: "+ Custom",
      voicesNote: "Toggle coding agent voices on or off; connected MCP clients pick up changes automatically.",
      heroEyebrow: "ZERO-DAEMON MULTI-HOST ORCHESTRATION",
      heroTitle: "Multi-Host Heterogeneous Coding Agent Deck",
      heroDesc: "Zero remote daemons over standard SSH and native session stores, with policy-first read-only and GPU occupancy guardrails.",
      kpiHosts: "Reachable Hosts",
      kpiGpus: "Free GPUs",
      kpiVoices: "Active Voices",
      kpiSessions: "Live Sessions",
      sessionsEyebrow: "LIVE OBSERVATION",
      sessionsTitle: "Live Sessions & Read-Only Peek",
      searchSessions: "Filter by title, path, or ID…",
      peekReadOnly: "Read-Only Peek · Zero Locks",
      btnUseTarget: "Target in Composer",
      composerEyebrow: "POLICY-FIRST DISPATCH",
      composerTitle: "Guarded Dispatch Composer",
      tabStandard: "Standard Dispatch",
      tabReview: "Cross-Model Review",
      lblHost: "Target Host",
      lblAdapter: "Agent Voice",
      lblTargetSession: "Live Session ID (optional)",
      btnClear: "Clear",
      phTargetSession: "Leave empty for ephemeral run",
      lblCwd: "Working Directory (cwd)",
      lblRepoScope: "Repo Scope Guardrail (optional, comma-separated)",
      phRepoScope: "Inherits host allowed_repos by default",
      lblSandbox: "Sandbox Mode",
      modeReadOnly: "Read-Only",
      modeWrite: "Workspace Write",
      lblGpuPolicy: "GPU Gate",
      gpuForbid: "Forbid GPU",
      gpuAllow: "Allow",
      gpuRequireFree: "Require Free",
      lblMinGpus: "Min Free GPUs",
      lblTimeout: "Timeout (s)",
      lblWait: "Wait for turn",
      lblPrompt: "Instruction",
      phPrompt: "e.g. Read-only review of recent changes and missing tests; forbid launching GPU jobs.",
      reviewLockNote: "Cross-model review enforces Read-Only + Forbid GPU on the server so reviewers cannot mutate files or claim GPUs.",
      lblReviewQuestion: "Review Focus / Checklist",
      phReviewQuestion: "e.g. Audit concurrency safety, path containment, and edge-case tests.",
      lblReviewDiff: "Diff or Snippet to Review (optional)",
      phReviewDiff: "Paste git diff or code excerpt…",
      btnDispatch: "Send Guarded Task",
      btnCrossReview: "Run Cross-Review",
      ledgerEyebrow: "SQLITE AUDIT TRAIL",
      ledgerTitle: "Cross-Agent Dispatch & Guardrail Ledger",
      fltAll: "All",
      fltCompleted: "Completed",
      fltQueued: "Queued",
      fltRejected: "Blocked",
      fltFailed: "Failed",
      mcpEyebrow: "PRIMARY AGENT PLUGIN SURFACE",
      mcpTitle: "Connect Your Primary Agent (MCP)",
      btnCopy: "Copy Snippet",
      btnCopyJson: "Copy JSON",
      mcpToolsTitle: "7 Policy-Guarded MCP Tools Exposed to Your Primary Agent",
      a2aTitle: "/.well-known/agent-card.json",
      rawCardToggle: "Inspect Full Agent Card JSON",
      modalHostEyebrow: "ZERO-DAEMON NODE",
      modalHostTitle: "Add Host Node",
      lblNodeName: "Host Name *",
      lblNodeKind: "Transport",
      lblNodeLabel: "Display Label",
      lblSshTarget: "SSH Host Alias *",
      lblProxyUrl: "Remote Proxy (optional)",
      lblPathPrefix: "PATH Prefix (optional)",
      lblAllowedRepos: "Allowed Repo Roots (comma-separated)",
      btnCancel: "Cancel",
      btnSaveHost: "Save Host",
      modalAdapterEyebrow: "DECLARATIVE CLI VOICE",
      modalAdapterTitle: "Add Custom Coding CLI Adapter",
      lblAdapterId: "Adapter ID *",
      lblAdapterLabel: "Display Label",
      lblBinary: "CLI Binary *",
      lblPromptMode: "Prompt Delivery",
      lblRoArgs: "Read-Only Args (space-separated)",
      lblWrArgs: "Write Args (space-separated)",
      lblPromptFlag: "Prompt Flag (optional)",
      lblCwdFlag: "CWD Flag (optional)",
      lblDescription: "Short Description",
      btnSaveAdapter: "Register Adapter",
      loading: "Probing local and remote hosts…",
      allHosts: "All Hosts",
      allAdapters: "All Voices",
      probe: "Probe",
      del: "Remove",
      deepDriver: "Deep Live",
      cliDriver: "CLI Voice",
      gpuFree: "Free",
      gpuBusy: "Busy",
      noGpuNote: "CPU / Unified memory node (no CUDA GPUs)",
      noSessions: "No live sessions match this filter. Enable Codex / Antigravity or add an SSH host to discover sessions.",
      peek: "Peek",
      target: "Target",
      noTurns: "No structured turn events recorded in this session yet.",
      emptyLedger: "No dispatches yet. Send a read-only check or cross-review from the Control Deck to populate the SQLite ledger.",
      copied: "Copied to clipboard",
      snippetHints: {
        antigravity: "Add this JSON block to Antigravity's MCP configuration so your primary agent can orchestrate local and SSH coding voices.",
        codex: "Append this TOML section to ~/.codex/config.toml so Codex can call Polyphonia's 7 guarded MCP tools over stdio.",
        claude: "Merge this JSON block into Claude Code's MCP config to collaborate across Codex, Kimi Code, QCoder, and dsh.",
      },
    },
  };

  const state = {
    lang: localStorage.getItem("polyphonia.lang") || "zh",
    theme: localStorage.getItem("polyphonia.theme") || (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"),
    view: "deck",
    overview: { hosts: [], adapters: [], sessions: [], recent_dispatches: [] },
    meta: null,
    card: null,
    probes: {},
    selectedHost: "",
    sessionHostFilter: "",
    sessionAdapterFilter: "",
    sessionSearch: "",
    showAllSessions: false,
    activePeek: null,
    composerMode: "dispatch",
    policyMode: "read_only",
    gpuPolicy: "forbid",
    ledgerStatusFilter: "",
    snippetClient: "antigravity",
    currentSnippet: "",
  };

  const $ = (id) => document.getElementById(id);

  function t(key) {
    return (I18N[state.lang] && I18N[state.lang][key]) || I18N.zh[key] || key;
  }

  function esc(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function showToast(message) {
    const el = $("toast");
    el.textContent = message;
    el.hidden = false;
    clearTimeout(showToast._timer);
    showToast._timer = setTimeout(() => { el.hidden = true; }, 2800);
  }

  async function api(path, options = {}) {
    const init = { method: options.method || "GET", headers: {} };
    if (options.body !== undefined) {
      init.headers["Content-Type"] = "application/json";
      init.body = JSON.stringify(options.body);
    }
    const res = await fetch(path, init);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const detail = (data && data.error && (data.error.detail || data.error.code)) || `HTTP ${res.status}`;
      throw new Error(detail);
    }
    return data;
  }

  function formatRelative(iso) {
    if (!iso) return "—";
    const ts = Date.parse(iso);
    if (Number.isNaN(ts)) return iso;
    const diffSec = Math.max(0, Math.round((Date.now() - ts) / 1000));
    if (diffSec < 60) return state.lang === "zh" ? "刚刚" : "just now";
    const min = Math.round(diffSec / 60);
    if (min < 60) return state.lang === "zh" ? `${min} 分钟前` : `${min}m ago`;
    const hr = Math.round(min / 60);
    if (hr < 24) return state.lang === "zh" ? `${hr} 小时前` : `${hr}h ago`;
    const days = Math.round(hr / 24);
    return state.lang === "zh" ? `${days} 天前` : `${days}d ago`;
  }

  function statusBadge(status) {
    const map = {
      running: { cls: "is-accent", zh: "运行中", en: "running" },
      idle: { cls: "is-sage", zh: "空闲", en: "idle" },
      archived: { cls: "is-muted", zh: "已归档", en: "archived" },
      completed: { cls: "is-sage", zh: "已完成", en: "completed" },
      submitted: { cls: "is-mineral", zh: "已提交", en: "submitted" },
      queued: { cls: "is-ochre", zh: "已入队", en: "queued" },
      rejected: { cls: "is-crimson", zh: "护栏拦截", en: "blocked" },
      failed: { cls: "is-crimson", zh: "失败", en: "failed" },
      aborted: { cls: "is-crimson", zh: "已中止", en: "aborted" },
      pending: { cls: "is-muted", zh: "进行中", en: "pending" },
    };
    const info = map[status] || { cls: "is-muted", zh: status || "—", en: status || "—" };
    return `<span class="badge ${info.cls}">${esc(state.lang === "zh" ? info.zh : info.en)}</span>`;
  }

  // 主题与语言 / Theme & language application
  function setSvgHidden(el, shouldHide) {
    if (shouldHide) {
      el.setAttribute("hidden", "");
    } else {
      el.removeAttribute("hidden");
    }
  }

  function applyTheme() {
    document.documentElement.setAttribute("data-theme", state.theme);
    // 亮色显示月亮提示切换暗色，暗色显示太阳提示切换亮色 / Show moon in light mode and sun in dark mode
    setSvgHidden($("themeIconSun"), state.theme !== "dark");
    setSvgHidden($("themeIconMoon"), state.theme === "dark");
    localStorage.setItem("polyphonia.theme", state.theme);
  }

  function applyI18n() {
    document.documentElement.lang = state.lang === "zh" ? "zh-CN" : "en";
    localStorage.setItem("polyphonia.lang", state.lang);
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      el.textContent = t(el.dataset.i18n);
    });
    document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
      el.placeholder = t(el.dataset.i18nPlaceholder);
    });
    $("dispatchSubmitBtn").textContent = state.composerMode === "cross_review" ? t("btnCrossReview") : t("btnDispatch");
    renderAll();
  }

  function setView(view) {
    state.view = view;
    $("viewDeck").hidden = view !== "deck";
    $("viewLedger").hidden = view !== "ledger";
    $("viewConnect").hidden = view !== "connect";
    document.querySelectorAll(".nav-tab").forEach((btn) => {
      btn.classList.toggle("is-active", btn.dataset.view === view);
    });
    if (view === "connect") {
      loadConnectData();
    }
  }

  // 渲染指标条 / Render KPI strip
  function renderKpis() {
    const hosts = state.overview.hosts || [];
    const reachable = hosts.filter((h) => h.reachable).length;
    const gpus = hosts.flatMap((h) => h.gpus || []);
    const freeGpus = gpus.filter((g) => g.is_free).length;
    const adapters = state.overview.adapters || [];
    const enabledVoices = adapters.filter((a) => a.enabled).length;
    const sessions = state.overview.sessions || [];

    $("kpiHosts").textContent = `${reachable}/${hosts.length}`;
    $("kpiGpus").textContent = gpus.length ? `${freeGpus}/${gpus.length}` : "CPU";
    $("kpiVoices").textContent = `${enabledVoices}/${adapters.length}`;
    $("kpiSessions").textContent = String(sessions.length);
  }

  // 渲染主机与 GPU 显存条 / Render hosts & GPU bars
  function renderHosts() {
    const hosts = state.overview.hosts || [];
    if (!hosts.length) {
      $("hostList").innerHTML = `<div class="empty-hint">${esc(t("loading"))}</div>`;
      return;
    }
    const html = hosts.map((host) => {
      const selected = state.selectedHost === host.name;
      const dotCls = host.reachable ? "is-sage" : "is-crimson";
      const latency = host.reachable && host.latency_ms !== null ? `${host.latency_ms} ms` : (host.detail || "offline");
      const gpus = host.gpus || [];
      let gpuHtml = "";
      if (gpus.length) {
        gpuHtml = `<div class="gpu-stack">${gpus.map((g) => {
          const pct = g.memory_total_mb ? Math.min(100, Math.round((g.memory_used_mb / g.memory_total_mb) * 100)) : 0;
          const fillCls = g.is_free ? "is-free" : (pct >= 80 ? "is-full" : "is-busy");
          const usedG = (g.memory_used_mb / 1024).toFixed(1);
          const totalG = (g.memory_total_mb / 1024).toFixed(1);
          return `
            <div class="gpu-row">
              <div class="gpu-meta">
                <span class="mono">GPU ${esc(g.index)} · ${esc(g.name.replace("NVIDIA GeForce ", ""))}</span>
                <span class="badge ${g.is_free ? "is-sage" : "is-ochre"}">${esc(g.is_free ? t("gpuFree") : t("gpuBusy"))} · ${esc(g.utilization_pct)}%</span>
              </div>
              <div class="gpu-bar"><div class="gpu-fill ${fillCls}" style="width:${pct}%"></div></div>
              <div class="gpu-meta"><span class="mono">${usedG} / ${totalG} GiB</span><span>${pct}% VRAM</span></div>
            </div>`;
        }).join("")}</div>`;
      } else if (host.reachable) {
        gpuHtml = `<div class="gpu-stack"><span class="host-sub">${esc(t("noGpuNote"))}</span></div>`;
      }
      const probeReport = state.probes[host.name];
      let probeHtml = "";
      if (probeReport && probeReport.adapters) {
        probeHtml = `<div class="host-probe-chips">${Object.entries(probeReport.adapters).map(([name, rep]) => {
          const ok = Boolean(rep && rep.available);
          return `<span class="probe-chip ${ok ? "is-ok" : "is-no"}">${esc(name)}</span>`;
        }).join("")}</div>`;
      }
      const deleteBtn = host.kind === "local" ? "" : `<button class="mini-btn is-danger" type="button" data-delete-host="${esc(host.name)}">${esc(t("del"))}</button>`;
      return `
        <div class="host-card ${selected ? "is-selected" : ""}">
          <div class="host-top">
            <div class="host-head-row">
              <button class="host-name-btn" type="button" data-select-host="${esc(host.name)}">
                <span class="host-label" title="${esc(host.label || host.name)}">
                  <span class="dot ${dotCls}"></span>
                  <span>${esc(host.label || host.name)}</span>
                </span>
              </button>
              <div class="host-btns">
                <button class="mini-btn" type="button" data-probe-host="${esc(host.name)}">${esc(t("probe"))}</button>
                ${deleteBtn}
              </div>
            </div>
            <span class="host-sub mono">${esc(host.name)} · ${esc(host.kind === "ssh" ? `ssh:${host.ssh_target}` : "local")} · ${esc(latency)}</span>
          </div>
          ${gpuHtml}
          ${probeHtml}
        </div>`;
    }).join("");
    $("hostList").innerHTML = html;
  }

  // 渲染异构声部开关 / Render heterogeneous agent voice switches
  function renderAdapters() {
    const adapters = state.overview.adapters || [];
    $("adapterList").innerHTML = adapters.map((ad) => {
      const isDeep = ad.driver === "codex" || ad.driver === "antigravity";
      const badgeCls = isDeep ? "is-mineral" : "is-muted";
      const badgeText = isDeep ? t("deepDriver") : t("cliDriver");
      const desc = ad.description || (ad.binary ? `CLI: ${ad.binary}` : ad.driver);
      return `
        <div class="adapter-row">
          <div class="adapter-info">
            <span class="adapter-title">
              <span>${esc(ad.label || ad.name)}</span>
              <span class="badge ${badgeCls}">${esc(badgeText)}</span>
            </span>
            <span class="adapter-desc" title="${esc(desc)}">${esc(desc)}</span>
          </div>
          <button
            class="switch ${ad.enabled ? "is-on" : ""}"
            type="button"
            role="switch"
            aria-checked="${ad.enabled ? "true" : "false"}"
            aria-label="Toggle ${esc(ad.name)}"
            data-toggle-adapter="${esc(ad.name)}"
          ></button>
        </div>`;
    }).join("");
  }

  // 渲染下拉与快捷路径 / Sync host/adapter selectors and cwd quick chips
  function renderSelectors() {
    const hosts = state.overview.hosts || [];
    const adapters = state.overview.adapters || [];
    const enabledAdapters = adapters.filter((a) => a.enabled);

    const prevFilterHost = state.sessionHostFilter;
    $("sessionHostFilter").innerHTML = `<option value="">${esc(t("allHosts"))}</option>` +
      hosts.map((h) => `<option value="${esc(h.name)}">${esc(h.label || h.name)}</option>`).join("");
    $("sessionHostFilter").value = prevFilterHost;

    const prevFilterAd = state.sessionAdapterFilter;
    $("sessionAdapterFilter").innerHTML = `<option value="">${esc(t("allAdapters"))}</option>` +
      adapters.filter((a) => a.supports_sessions).map((a) => `<option value="${esc(a.name)}">${esc(a.label || a.name)}</option>`).join("");
    $("sessionAdapterFilter").value = prevFilterAd;

    const prevDispatchHost = $("dispatchHost").value;
    $("dispatchHost").innerHTML = hosts.filter((h) => h.enabled)
      .map((h) => `<option value="${esc(h.name)}">${esc(h.label || h.name)} (${esc(h.name)})</option>`).join("");
    if (prevDispatchHost && hosts.some((h) => h.name === prevDispatchHost && h.enabled)) {
      $("dispatchHost").value = prevDispatchHost;
    }

    const prevDispatchAd = $("dispatchAdapter").value;
    $("dispatchAdapter").innerHTML = enabledAdapters
      .map((a) => `<option value="${esc(a.name)}">${esc(a.label || a.name)}</option>`).join("");
    if (prevDispatchAd && enabledAdapters.some((a) => a.name === prevDispatchAd)) {
      $("dispatchAdapter").value = prevDispatchAd;
    }

    renderCwdChips();
    renderContractPreview();
  }

  function renderCwdChips() {
    const hostName = $("dispatchHost").value;
    const host = (state.overview.hosts || []).find((h) => h.name === hostName);
    const repos = (host && host.allowed_repos) || [];
    if (repos.length && !$("dispatchCwd").value.trim()) {
      $("dispatchCwd").value = repos[0];
    }
    $("cwdChips").innerHTML = repos.map((repo) =>
      `<button class="quick-chip" type="button" data-fill-cwd="${esc(repo)}">${esc(repo)}</button>`
    ).join("");
  }

  // 渲染实时会话卡片 / Render live sessions
  function renderSessions() {
    const query = state.sessionSearch.trim().toLowerCase();
    const sessions = (state.overview.sessions || []).filter((s) => {
      if (state.sessionHostFilter && s.host !== state.sessionHostFilter) return false;
      if (state.sessionAdapterFilter && s.adapter !== state.sessionAdapterFilter) return false;
      if (query) {
        const hay = `${s.title} ${s.cwd} ${s.session_id} ${s.host} ${s.adapter}`.toLowerCase();
        if (!hay.includes(query)) return false;
      }
      return true;
    });

    if (!sessions.length) {
      $("sessionList").innerHTML = `<div class="empty-hint">${esc(t("noSessions"))}</div>`;
      $("sessionsMore").hidden = true;
      return;
    }

    const limit = state.showAllSessions || query ? sessions.length : 6;
    const visible = sessions.slice(0, limit);
    if (sessions.length > 6 && !query) {
      $("sessionsMore").hidden = false;
      $("toggleAllSessionsBtn").textContent = state.showAllSessions
        ? (state.lang === "zh" ? "收起会话列表" : "Show fewer sessions")
        : (state.lang === "zh" ? `展开全部 ${sessions.length} 个会话` : `Show all ${sessions.length} sessions`);
    } else {
      $("sessionsMore").hidden = true;
    }

    $("sessionList").innerHTML = visible.map((s) => {
      const isActive = state.activePeek && state.activePeek.session_id === s.session_id && state.activePeek.host === s.host;
      const shortId = s.session_id.length > 14 ? `${s.session_id.slice(0, 8)}…${s.session_id.slice(-4)}` : s.session_id;
      return `
        <article class="session-card ${isActive ? "is-active-peek" : ""}">
          <div class="session-top">
            <div class="session-badges">
              <span class="badge is-mineral">${esc(s.adapter)}</span>
              <span class="badge is-muted">${esc(s.host)}</span>
              ${statusBadge(s.status)}
            </div>
            <span class="session-time">${esc(formatRelative(s.updated_at))}</span>
          </div>
          <h3 class="session-title" title="${esc(s.title)}">${esc(s.title || s.session_id)}</h3>
          <div class="session-path mono" title="${esc(s.cwd || "—")}">${esc(s.cwd || "—")}</div>
          <div class="session-foot">
            <span class="mono" style="color:var(--ink-muted)" title="${esc(s.session_id)}">${esc(shortId)}</span>
            <div class="session-actions">
              <button class="subtle-btn" type="button" data-peek-host="${esc(s.host)}" data-peek-adapter="${esc(s.adapter)}" data-peek-id="${esc(s.session_id)}">${esc(t("peek"))}</button>
              <button class="subtle-btn" type="button" data-target-host="${esc(s.host)}" data-target-adapter="${esc(s.adapter)}" data-target-id="${esc(s.session_id)}" data-target-cwd="${esc(s.cwd || "")}">${esc(t("target"))}</button>
            </div>
          </div>
        </article>`;
    }).join("");
  }

  // 渲染策略契约预览条 / Render live guardrail contract summary
  function renderContractPreview() {
    const isReview = state.composerMode === "cross_review";
    const mode = isReview ? "read_only" : state.policyMode;
    const gpu = isReview ? "forbid" : state.gpuPolicy;
    const host = $("dispatchHost").value || "—";
    const adapter = $("dispatchAdapter").value || "—";
    const modeChip = mode === "read_only"
      ? `<span class="badge is-sage">MODE: READ-ONLY</span>`
      : `<span class="badge is-accent">MODE: WORKSPACE WRITE</span>`;
    const gpuChip = gpu === "forbid"
      ? `<span class="badge is-sage">GPU: FORBID</span>`
      : gpu === "require_free"
        ? `<span class="badge is-ochre">GPU: REQUIRE ≥ ${esc($("dispatchMinGpus").value || 1)} FREE</span>`
        : `<span class="badge is-muted">GPU: ALLOW</span>`;
    $("contractPreview").innerHTML = `${modeChip}${gpuChip}<span class="mono">${esc(host)} / ${esc(adapter)}</span>`;
  }

  function syncComposerUi() {
    const isReview = state.composerMode === "cross_review";
    $("standardPromptGroup").hidden = isReview;
    $("reviewPromptGroup").hidden = !isReview;
    $("tabStandard").classList.toggle("is-active", !isReview);
    $("tabReview").classList.toggle("is-active", isReview);
    $("dispatchSubmitBtn").textContent = isReview ? t("btnCrossReview") : t("btnDispatch");

    document.querySelectorAll("[data-policy-mode]").forEach((btn) => {
      const val = btn.dataset.policyMode;
      btn.disabled = isReview;
      btn.classList.toggle("is-active", (isReview ? "read_only" : state.policyMode) === val);
      btn.classList.toggle("is-warn", val === "write");
    });
    document.querySelectorAll("[data-gpu-policy]").forEach((btn) => {
      const val = btn.dataset.gpuPolicy;
      btn.disabled = isReview;
      btn.classList.toggle("is-active", (isReview ? "forbid" : state.gpuPolicy) === val);
    });
    $("minGpusField").hidden = isReview || state.gpuPolicy !== "require_free";
    $("clearTargetSessionBtn").hidden = !$("dispatchTargetSession").value.trim();
    renderContractPreview();
  }

  // 渲染派单回执 / Render dispatch receipt inline
  function renderReceipt(record) {
    const box = $("receiptBox");
    box.hidden = false;
    const errBlock = record.error
      ? `<pre class="receipt-pre mono" style="color:var(--crimson)">${esc(JSON.stringify(record.error, null, 2))}</pre>`
      : "";
    const outBlock = record.output
      ? `<pre class="receipt-pre mono">${esc(record.output)}</pre>`
      : "";
    box.innerHTML = `
      <div class="receipt-head">
        <div class="session-badges">
          ${statusBadge(record.status)}
          <span class="badge is-mineral">${esc(record.adapter)}</span>
          <span class="badge is-muted">${esc(record.host)}</span>
          <span class="mono" style="color:var(--ink-muted)">#${esc((record.dispatch_id || "").slice(0, 10))}</span>
        </div>
        <span class="session-time">${esc(formatRelative(record.updated_at || record.created_at))}</span>
      </div>
      <div class="ledger-meta mono">
        <span>cwd: ${esc(record.cwd)}</span>
        <span>mode: ${esc(record.policy && record.policy.mode)}</span>
        <span>gpu: ${esc(record.policy && record.policy.gpu_policy)}</span>
      </div>
      ${errBlock}
      ${outBlock}
    `;
  }

  // 渲染派单账本 / Render SQLite dispatch audit ledger
  function renderLedger() {
    const items = (state.overview.recent_dispatches || []).filter((item) => {
      if (state.ledgerStatusFilter && item.status !== state.ledgerStatusFilter) return false;
      return true;
    });
    if (!items.length) {
      $("ledgerList").innerHTML = `<div class="empty-hint">${esc(t("emptyLedger"))}</div>`;
      return;
    }
    $("ledgerList").innerHTML = items.map((item) => {
      const policy = item.policy || {};
      const detailContent = item.error
        ? JSON.stringify(item.error, null, 2)
        : (item.output || item.summary || "(no output)");
      return `
        <article class="ledger-item">
          <div class="ledger-top">
            <div class="session-badges">
              ${statusBadge(item.status)}
              <span class="badge is-mineral">${esc(item.adapter)}</span>
              <span class="badge is-muted">${esc(item.host)}</span>
              <span class="badge ${policy.mode === "read_only" ? "is-sage" : "is-accent"}">${esc(policy.mode || "read_only")}</span>
              <span class="badge is-muted">gpu:${esc(policy.gpu_policy || "forbid")}</span>
            </div>
            <span class="session-time">${esc(formatRelative(item.updated_at || item.created_at))}</span>
          </div>
          <p class="ledger-prompt">${esc(item.prompt_preview || "—")}</p>
          <div class="ledger-meta mono">
            <span>id: ${esc((item.dispatch_id || "").slice(0, 12))}</span>
            <span>cwd: ${esc(item.cwd)}</span>
            ${item.target_session ? `<span>session: ${esc(item.target_session)}</span>` : ""}
          </div>
          <details class="ledger-details">
            <summary>${esc(state.lang === "zh" ? "查看输出与策略详情" : "Inspect output & policy")}</summary>
            <pre class="receipt-pre mono">${esc(detailContent)}</pre>
          </details>
        </article>`;
    }).join("");
  }

  // 加载并渲染 MCP / A2A / Meta 视图 / Load connect & discovery data
  async function loadConnectData() {
    try {
      const [snip, card, meta] = await Promise.all([
        api(`/api/snippets?client=${encodeURIComponent(state.snippetClient)}`),
        api("/.well-known/agent-card.json"),
        api("/api/meta"),
      ]);
      state.currentSnippet = snip.snippet || "";
      state.card = card;
      state.meta = meta;
      renderConnect();
    } catch (err) {
      showToast(err.message);
    }
  }

  function renderConnect() {
    $("snippetFormat").textContent = state.snippetClient === "codex" ? "TOML · ~/.codex/config.toml" : "JSON · MCP Config";
    $("snippetHint").textContent = (I18N[state.lang].snippetHints || I18N.zh.snippetHints)[state.snippetClient] || "";
    $("snippetCode").textContent = state.currentSnippet;

    if (state.card) {
      const skills = state.card.skills || [];
      $("a2aSummary").innerHTML = `
        <div class="session-badges">
          <span class="badge is-accent">${esc(state.card.name)} v${esc(state.card.version)}</span>
          <span class="badge is-mineral">A2A ${esc(state.card.protocolVersion)}</span>
          <span class="badge is-sage">${esc(skills.length)} ${esc(state.lang === "zh" ? "个已启用能力" : "active skills")}</span>
        </div>
        <p class="prose-note" style="margin:0">${esc(state.card.description)}</p>
        <div class="skill-list">${skills.map((sk) => `
          <div class="skill-card">
            <div class="skill-name">${esc(sk.name)}</div>
            <div class="skill-desc">${esc(sk.description)}</div>
          </div>`).join("")}
        </div>`;
      $("a2aRaw").textContent = JSON.stringify(state.card, null, 2);
    }

    if (state.meta) {
      const defs = state.meta.defaults || {};
      $("metaStrip").innerHTML = `
        <div class="meta-cell">
          <span class="eyebrow">${esc(state.lang === "zh" ? "配置文件路径" : "CONFIG FILE")}</span>
          <span class="meta-val mono">${esc(state.meta.config_path)}</span>
        </div>
        <div class="meta-cell">
          <span class="eyebrow">${esc(state.lang === "zh" ? "默认安全护栏" : "DEFAULT GUARDRAILS")}</span>
          <span class="meta-val mono">mode=${esc(defs.default_mode)} · gpu=${esc(defs.default_gpu_policy)}</span>
        </div>
        <div class="meta-cell">
          <span class="eyebrow">${esc(state.lang === "zh" ? "网络边界" : "NETWORK BOUNDARY")}</span>
          <span class="meta-val mono">127.0.0.1 loopback · zero credential exposure</span>
        </div>`;
    }
  }

  function renderAll() {
    renderKpis();
    renderHosts();
    renderAdapters();
    renderSelectors();
    renderSessions();
    renderLedger();
    syncComposerUi();
    if (state.view === "connect") renderConnect();
  }

  async function refreshOverview() {
    $("refreshBtn").classList.add("is-spinning");
    try {
      const [health, overview] = await Promise.all([api("/api/health"), api("/api/overview")]);
      $("versionTag").textContent = `v${health.version}`;
      state.overview = overview;
      renderAll();
    } catch (err) {
      showToast(err.message);
    } finally {
      $("refreshBtn").classList.remove("is-spinning");
    }
  }

  // 只读窥探会话 / Read-only session peek
  async function openPeek(host, adapter, sessionId) {
    const drawer = $("peekDrawer");
    drawer.hidden = false;
    $("peekTitle").textContent = state.lang === "zh" ? "正在只读读取会话记录…" : "Reading session turns…";
    $("peekMeta").textContent = `${host} / ${adapter} / ${sessionId}`;
    $("peekTurns").innerHTML = "";
    try {
      const data = await api(`/api/sessions/${encodeURIComponent(host)}/${encodeURIComponent(adapter)}/${encodeURIComponent(sessionId)}/peek?tail=8`);
      const sess = data.session || {};
      state.activePeek = { host, adapter, session_id: sessionId, cwd: sess.cwd || "" };
      $("peekTitle").textContent = sess.title || sessionId;
      $("peekMeta").textContent = `${host} · ${adapter} · ${sess.cwd || "—"} · ${sessionId}`;
      const turns = data.turns || [];
      if (!turns.length) {
        $("peekTurns").innerHTML = `<div class="empty-hint">${esc(t("noTurns"))}</div>`;
      } else {
        $("peekTurns").innerHTML = turns.map((turn) => {
          const kind = turn.type || "message";
          const cls = kind === "user_message" ? "is-mineral"
            : kind === "task_complete" ? "is-sage"
            : kind === "turn_aborted" ? "is-crimson"
            : "is-muted";
          const hasText = typeof turn.message === "string" || typeof turn.text === "string";
          const rawMsg = hasText ? (turn.message || turn.text || "") : JSON.stringify(turn);
          const msg = rawMsg.trim()
            ? rawMsg
            : (kind === "task_started"
              ? (state.lang === "zh" ? `新轮次开始（${turn.turn_id || "—"}）` : `Turn started (${turn.turn_id || "—"})`)
              : (state.lang === "zh" ? "（无文本正文）" : "(no text body)"));
          return `
            <div class="turn-item">
              <div class="turn-head">
                <span class="badge ${cls}">${esc(kind)}</span>
                <span class="session-time">${esc(formatRelative(turn.timestamp))}</span>
              </div>
              <pre class="turn-body">${esc(msg)}</pre>
            </div>`;
        }).join("");
        // 默认滚到底部，直接呈现最新一轮回复 / Scroll to bottom to surface the latest turn immediately
        $("peekTurns").scrollTop = $("peekTurns").scrollHeight;
      }
      renderSessions();
      drawer.scrollIntoView({ behavior: "smooth", block: "nearest" });
    } catch (err) {
      $("peekTitle").textContent = "Peek failed";
      $("peekTurns").innerHTML = `<div class="empty-hint" style="color:var(--crimson)">${esc(err.message)}</div>`;
    }
  }

  function targetSessionInComposer(host, adapter, sessionId, cwd) {
    if (host) $("dispatchHost").value = host;
    if (adapter) $("dispatchAdapter").value = adapter;
    $("dispatchTargetSession").value = sessionId || "";
    if (cwd) $("dispatchCwd").value = cwd;
    renderCwdChips();
    syncComposerUi();
    $("composerCard").scrollIntoView({ behavior: "smooth", block: "start" });
    showToast(state.lang === "zh" ? `已锁定会话 ${sessionId.slice(0, 10)}…` : `Targeted session ${sessionId.slice(0, 10)}…`);
  }

  // 移动端抽屉开关 / Mobile rail drawer
  function toggleMobileRail(open) {
    const rail = $("railPanel");
    const backdrop = $("railBackdrop");
    const next = open !== undefined ? open : !rail.classList.contains("is-open");
    rail.classList.toggle("is-open", next);
    backdrop.hidden = !next;
  }

  // 绑定所有交互事件 / Wire UI event handlers
  function bindEvents() {
    document.querySelectorAll(".nav-tab").forEach((btn) => {
      btn.addEventListener("click", () => setView(btn.dataset.view));
    });

    $("refreshBtn").addEventListener("click", refreshOverview);
    $("langBtn").addEventListener("click", () => {
      state.lang = state.lang === "zh" ? "en" : "zh";
      applyI18n();
      if (state.view === "connect") renderConnect();
    });
    $("themeBtn").addEventListener("click", () => {
      state.theme = state.theme === "dark" ? "light" : "dark";
      applyTheme();
    });

    $("mobileRailBtn").addEventListener("click", () => toggleMobileRail());
    $("railBackdrop").addEventListener("click", () => toggleMobileRail(false));

    // 主机栏事件委托 / Host rail event delegation
    $("hostList").addEventListener("click", async (ev) => {
      const selectBtn = ev.target.closest("[data-select-host]");
      if (selectBtn) {
        const name = selectBtn.dataset.selectHost;
        state.selectedHost = state.selectedHost === name ? "" : name;
        state.sessionHostFilter = state.selectedHost;
        $("sessionHostFilter").value = state.selectedHost;
        if (state.selectedHost) {
          $("dispatchHost").value = state.selectedHost;
          renderCwdChips();
        }
        renderHosts();
        renderSessions();
        renderContractPreview();
        toggleMobileRail(false);
        return;
      }

      const probeBtn = ev.target.closest("[data-probe-host]");
      if (probeBtn) {
        const name = probeBtn.dataset.probeHost;
        probeBtn.disabled = true;
        try {
          const report = await api(`/api/hosts/${encodeURIComponent(name)}/probe`, { method: "POST", body: {} });
          state.probes[name] = report;
          const idx = (state.overview.hosts || []).findIndex((h) => h.name === name);
          if (idx >= 0) state.overview.hosts[idx] = { ...state.overview.hosts[idx], ...report };
          renderKpis();
          renderHosts();
          showToast(state.lang === "zh" ? `节点 ${name} 探测完成` : `Probed host ${name}`);
        } catch (err) {
          showToast(err.message);
        } finally {
          probeBtn.disabled = false;
        }
        return;
      }

      const delBtn = ev.target.closest("[data-delete-host]");
      if (delBtn) {
        const name = delBtn.dataset.deleteHost;
        try {
          await api(`/api/hosts/${encodeURIComponent(name)}`, { method: "DELETE" });
          if (state.selectedHost === name) state.selectedHost = "";
          showToast(state.lang === "zh" ? `已移除节点 ${name}` : `Removed host ${name}`);
          await refreshOverview();
        } catch (err) {
          showToast(err.message);
        }
      }
    });

    // 声部开关事件委托 / Adapter toggle delegation
    $("adapterList").addEventListener("click", async (ev) => {
      const btn = ev.target.closest("[data-toggle-adapter]");
      if (!btn) return;
      const name = btn.dataset.toggleAdapter;
      btn.disabled = true;
      try {
        const updated = await api(`/api/adapters/${encodeURIComponent(name)}/toggle`, { method: "POST", body: {} });
        const idx = (state.overview.adapters || []).findIndex((a) => a.name === name);
        if (idx >= 0) state.overview.adapters[idx] = updated;
        renderKpis();
        renderAdapters();
        renderSelectors();
        showToast(`${updated.label}: ${updated.enabled ? "ON" : "OFF"}`);
      } catch (err) {
        showToast(err.message);
      } finally {
        btn.disabled = false;
      }
    });

    // 会话过滤与卡片动作 / Session filters & actions
    $("sessionHostFilter").addEventListener("change", (ev) => {
      state.sessionHostFilter = ev.target.value;
      state.selectedHost = ev.target.value;
      renderHosts();
      renderSessions();
    });
    $("sessionAdapterFilter").addEventListener("change", (ev) => {
      state.sessionAdapterFilter = ev.target.value;
      renderSessions();
    });
    $("sessionSearchInput").addEventListener("input", (ev) => {
      state.sessionSearch = ev.target.value;
      renderSessions();
    });
    $("toggleAllSessionsBtn").addEventListener("click", () => {
      state.showAllSessions = !state.showAllSessions;
      renderSessions();
    });

    $("sessionList").addEventListener("click", (ev) => {
      const peekBtn = ev.target.closest("[data-peek-id]");
      if (peekBtn) {
        openPeek(peekBtn.dataset.peekHost, peekBtn.dataset.peekAdapter, peekBtn.dataset.peekId);
        return;
      }
      const targetBtn = ev.target.closest("[data-target-id]");
      if (targetBtn) {
        targetSessionInComposer(
          targetBtn.dataset.targetHost,
          targetBtn.dataset.targetAdapter,
          targetBtn.dataset.targetId,
          targetBtn.dataset.targetCwd
        );
      }
    });

    $("peekCloseBtn").addEventListener("click", () => {
      $("peekDrawer").hidden = true;
      state.activePeek = null;
      renderSessions();
    });
    $("peekTargetBtn").addEventListener("click", () => {
      if (state.activePeek) {
        targetSessionInComposer(state.activePeek.host, state.activePeek.adapter, state.activePeek.session_id, state.activePeek.cwd);
      }
    });

    // 派单台控制 / Composer controls
    document.querySelectorAll("[data-composer-mode]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.composerMode = btn.dataset.composerMode;
        syncComposerUi();
      });
    });
    document.querySelectorAll("[data-policy-mode]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.policyMode = btn.dataset.policyMode;
        syncComposerUi();
      });
    });
    document.querySelectorAll("[data-gpu-policy]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.gpuPolicy = btn.dataset.gpuPolicy;
        syncComposerUi();
      });
    });

    $("dispatchHost").addEventListener("change", () => {
      $("dispatchCwd").value = "";
      renderCwdChips();
      renderContractPreview();
    });
    $("dispatchAdapter").addEventListener("change", renderContractPreview);
    $("dispatchMinGpus").addEventListener("input", renderContractPreview);
    $("dispatchTargetSession").addEventListener("input", syncComposerUi);
    $("clearTargetSessionBtn").addEventListener("click", () => {
      $("dispatchTargetSession").value = "";
      syncComposerUi();
    });

    $("cwdChips").addEventListener("click", (ev) => {
      const chip = ev.target.closest("[data-fill-cwd]");
      if (chip) $("dispatchCwd").value = chip.dataset.fillCwd;
    });

    // 提交派单或跨模型复核 / Submit guarded dispatch or cross-review
    $("dispatchForm").addEventListener("submit", async (ev) => {
      ev.preventDefault();
      const submitBtn = $("dispatchSubmitBtn");
      const host = $("dispatchHost").value;
      const adapter = $("dispatchAdapter").value;
      const cwd = $("dispatchCwd").value.trim();
      const targetSession = $("dispatchTargetSession").value.trim();
      const scopeRaw = $("dispatchRepoScope").value.trim();
      const repoScope = scopeRaw ? scopeRaw.split(",").map((s) => s.trim()).filter(Boolean) : null;
      const policy = {
        mode: state.composerMode === "cross_review" ? "read_only" : state.policyMode,
        gpu_policy: state.composerMode === "cross_review" ? "forbid" : state.gpuPolicy,
        min_free_gpus: state.gpuPolicy === "require_free" ? Math.max(1, Number($("dispatchMinGpus").value) || 1) : 0,
        timeout_sec: Math.max(10, Number($("dispatchTimeout").value) || 180),
      };
      if (repoScope) policy.repo_scope = repoScope;

      const payload = { host, adapter, cwd, policy, wait: $("dispatchWait").checked };
      if (targetSession) payload.target_session = targetSession;

      let endpoint = "/api/dispatch";
      if (state.composerMode === "cross_review") {
        endpoint = "/api/cross-review";
        payload.question = $("reviewQuestion").value.trim();
        payload.diff = $("reviewDiff").value;
        if (!payload.question && !payload.diff.trim()) {
          showToast(state.lang === "zh" ? "请填写复核焦点或粘贴待审 Diff" : "Provide a review question or diff");
          return;
        }
      } else {
        payload.prompt = $("dispatchPrompt").value.trim();
        if (!payload.prompt) {
          showToast(state.lang === "zh" ? "请输入协同指令" : "Enter an instruction");
          return;
        }
      }

      submitBtn.disabled = true;
      try {
        const record = await api(endpoint, { method: "POST", body: payload });
        renderReceipt(record);
        state.overview.recent_dispatches = [record, ...(state.overview.recent_dispatches || [])];
        renderLedger();
        showToast(record.status === "rejected"
          ? (state.lang === "zh" ? "已被安全护栏拦截" : "Blocked by guardrail")
          : (state.lang === "zh" ? `派单状态：${record.status}` : `Dispatch ${record.status}`));
      } catch (err) {
        showToast(err.message);
      } finally {
        submitBtn.disabled = false;
      }
    });

    // 账本筛选 / Ledger filter chips
    $("ledgerFilters").addEventListener("click", (ev) => {
      const btn = ev.target.closest("[data-status]");
      if (!btn) return;
      state.ledgerStatusFilter = btn.dataset.status;
      document.querySelectorAll("#ledgerFilters .seg-btn").forEach((b) => {
        b.classList.toggle("is-active", b === btn);
      });
      renderLedger();
    });

    // MCP 客户端切换与复制 / MCP snippet switcher & clipboard
    $("snippetClientTabs").addEventListener("click", async (ev) => {
      const btn = ev.target.closest("[data-client]");
      if (!btn) return;
      state.snippetClient = btn.dataset.client;
      document.querySelectorAll("#snippetClientTabs .seg-btn").forEach((b) => {
        b.classList.toggle("is-active", b === btn);
      });
      await loadConnectData();
    });

    $("copySnippetBtn").addEventListener("click", async () => {
      await navigator.clipboard.writeText(state.currentSnippet);
      showToast(t("copied"));
    });
    $("copyCardBtn").addEventListener("click", async () => {
      await navigator.clipboard.writeText(JSON.stringify(state.card || {}, null, 2));
      showToast(t("copied"));
    });

    // 弹窗开关与提交 / Add Host & Add Adapter modals
    $("openAddHostBtn").addEventListener("click", () => $("addHostModal").showModal());
    $("openAddAdapterBtn").addEventListener("click", () => $("addAdapterModal").showModal());
    document.querySelectorAll("[data-close-modal]").forEach((btn) => {
      btn.addEventListener("click", () => $(btn.dataset.closeModal).close());
    });

    $("newHostKind").addEventListener("change", (ev) => {
      $("newHostSshField").hidden = ev.target.value === "local";
    });

    $("addHostForm").addEventListener("submit", async (ev) => {
      ev.preventDefault();
      const fd = new FormData(ev.target);
      const kind = fd.get("kind");
      const repos = String(fd.get("allowed_repos") || "").split(",").map((s) => s.trim()).filter(Boolean);
      const body = {
        name: String(fd.get("name") || "").trim(),
        kind,
        label: String(fd.get("label") || "").trim(),
        allowed_repos: repos,
      };
      if (kind === "ssh") body.ssh_target = String(fd.get("ssh_target") || "").trim();
      const proxy = String(fd.get("proxy_url") || "").trim();
      const prefix = String(fd.get("path_prefix") || "").trim();
      if (proxy) body.proxy_url = proxy;
      if (prefix) body.path_prefix = prefix;
      try {
        await api("/api/hosts", { method: "POST", body });
        $("addHostModal").close();
        ev.target.reset();
        showToast(state.lang === "zh" ? `已添加节点 ${body.name}` : `Added host ${body.name}`);
        await refreshOverview();
      } catch (err) {
        showToast(err.message);
      }
    });

    $("addAdapterForm").addEventListener("submit", async (ev) => {
      ev.preventDefault();
      const fd = new FormData(ev.target);
      const splitArgs = (val) => String(val || "").trim().split(/\s+/).filter(Boolean);
      const body = {
        name: String(fd.get("name") || "").trim(),
        label: String(fd.get("label") || "").trim(),
        binary: String(fd.get("binary") || "").trim(),
        prompt_mode: String(fd.get("prompt_mode") || "stdin"),
        read_only_args: splitArgs(fd.get("read_only_args")),
        write_args: splitArgs(fd.get("write_args")),
        description: String(fd.get("description") || "").trim(),
      };
      const pf = String(fd.get("prompt_flag") || "").trim();
      const cf = String(fd.get("cwd_flag") || "").trim();
      if (pf) body.prompt_flag = pf;
      if (cf) body.cwd_flag = cf;
      try {
        await api("/api/adapters", { method: "POST", body });
        $("addAdapterModal").close();
        ev.target.reset();
        showToast(state.lang === "zh" ? `已注册声部 ${body.name}` : `Registered adapter ${body.name}`);
        await refreshOverview();
      } catch (err) {
        showToast(err.message);
      }
    });
  }

  // 启动初始化 / Bootstrapping
  applyTheme();
  bindEvents();
  applyI18n();
  refreshOverview();
})();
