/* Polyphonia 人文控制台前端逻辑 / Polyphonia humanist console client */
(() => {
  "use strict";

  // 双语词典（简洁工具化用语，默认中文）/ Bilingual UI dictionary (concise tool copy)
  const I18N = {
    zh: {
      navDeck: "对话", navNodes: "节点", newChat: "新建", advanced: "高级", backSessions: "← 会话", clearTarget: "清除目标", newSession: "新建外部 Agent 会话", welcome: "选择 Agent，开始对话", you: "你",
      navLedger: "记录",
      navConnect: "接入",
      btnRefresh: "刷新",
      btnAuto: "自动",
      offlineMsg: "本地服务未响应，请确认 polyphonia ui 正在运行。",
      btnRetry: "重试连接",
      stRunning: "运行中",
      stIdle: "空闲",
      hostsTitle: "主机",
      btnAddHost: "+ 添加",
      voicesTitle: "适配器",
      btnAddAdapter: "+ 自定义",
      kpiHosts: "在线主机",
      kpiGpus: "空闲 GPU",
      kpiVoices: "已启用适配器",
      kpiSessions: "会话",
      sessionsTitle: "会话", groupAgent: "按 Agent", groupHost: "按主机",
      searchSessions: "搜索标题、目录或主机…",
      peekReadOnly: "只读",
      sendToChat: "发送到主对话", copyLatest: "复制最新回复",
      sessionFilters: "会话筛选", filtersActive: "已启用筛选",
      trackInChat: "新会话跟踪",
      trackingStarted: "已在新对话中开始跟踪",
      btnUseTarget: "发往此会话",
      composerTitle: "派单",
      tabStandard: "任务",
      tabReview: "复核",
      lblHost: "主机",
      lblAdapter: "适配器",
      lblTargetSession: "会话 ID（可选）",
      btnClear: "清除",
      phTargetSession: "留空则新建一次性运行",
      lblCwd: "工作目录",
      lblRepoScope: "目录限制（可选，逗号分隔）",
      phRepoScope: "默认跟随主机白名单",
      lblSandbox: "权限",
      modeReadOnly: "只读",
      modeWrite: "可写",
      lblGpuPolicy: "GPU",
      gpuForbid: "禁用",
      gpuAllow: "允许",
      gpuRequireFree: "需空闲卡",
      lblMinGpus: "最少卡数",
      lblTimeout: "超时 (s)",
      lblWait: "等待回复",
      lblPrompt: "内容",
      phPrompt: "输入要发给目标 Agent 的任务说明…",
      reviewLockNote: "只读复核自动锁定为只读权限并禁用 GPU。",
      lblReviewQuestion: "复核重点",
      phReviewQuestion: "例如：检查并发锁、路径边界与缺失的测试。",
      lblReviewDiff: "Diff 或代码片段（可选）",
      phReviewDiff: "粘贴 git diff 或相关代码…",
      btnDispatch: "发送",
      btnDryRun: "预检",
      btnCrossReview: "发起复核",
      doctorTitle: "环境诊断",
      btnDoctor: "运行检查",
      procMine: "本人",
      ledgerTitle: "派单记录",
      fltAll: "全部",
      fltCompleted: "已完成",
      fltQueued: "已入队",
      fltRejected: "已拦截",
      fltFailed: "失败",
      mcpTitle: "MCP 配置",
      btnCopy: "复制",
      btnCopyJson: "复制 JSON",
      mcpToolsTitle: "提供的 MCP 工具",
      rawCardToggle: "查看原始 JSON",
      modalHostTitle: "添加主机",
      lblNodeName: "名称 *",
      lblNodeKind: "类型",
      lblNodeLabel: "显示名称",
      lblSshTarget: "SSH Host 别名 *",
      lblProxyUrl: "代理地址（可选）",
      lblPathPrefix: "PATH 前缀（可选）",
      lblAllowedRepos: "允许访问的目录（逗号分隔）",
      btnCancel: "取消",
      btnSaveHost: "保存",
      modalAdapterTitle: "添加自定义适配器",
      lblAdapterId: "标识 *",
      lblAdapterLabel: "显示名称",
      lblBinary: "命令名 *",
      lblPromptMode: "Prompt 传递方式",
      lblRoArgs: "只读参数（空格分隔）",
      lblWrArgs: "可写参数（空格分隔）",
      lblPromptFlag: "Prompt Flag（可选）",
      lblCwdFlag: "CWD Flag（可选）",
      lblDescription: "备注",
      btnSaveAdapter: "保存",
      loading: "正在连接主机…",
      allHosts: "全部主机",
      allAdapters: "全部适配器",
      probe: "探测",
      del: "移除",
      deepDriver: "原生",
      cliDriver: "CLI",
      gpuFree: "空闲",
      gpuBusy: "占用",
      noGpuNote: "无独立 GPU",
      noSessions: "暂无匹配的会话。",
      peek: "查看",
      target: "选用",
      noTurns: "暂无记录。",
      emptyLedger: "暂无派单记录。",
      copied: "已复制",
      snippetHints: {
        antigravity: "写入 ~/.gemini/config/mcp_config.json。",
        codex: "追加到 ~/.codex/config.toml。",
        claude: "合并到 Claude Code 的 MCP 配置中。",
      },
    },
    en: {
      navDeck: "Chat", navNodes: "Nodes", newChat: "New", advanced: "Advanced", backSessions: "← Sessions", clearTarget: "Clear target", newSession: "New Agent Session", welcome: "Choose an agent to begin", you: "You",
      navLedger: "History",
      navConnect: "Connect",
      btnRefresh: "Refresh",
      btnAuto: "Auto",
      offlineMsg: "Local server is unreachable. Make sure `polyphonia ui` is running.",
      btnRetry: "Retry",
      stRunning: "Running",
      stIdle: "Idle",
      hostsTitle: "Hosts",
      btnAddHost: "+ Add",
      voicesTitle: "Adapters",
      btnAddAdapter: "+ Custom",
      kpiHosts: "Hosts online",
      kpiGpus: "Free GPUs",
      kpiVoices: "Adapters on",
      kpiSessions: "Sessions",
      sessionsTitle: "Sessions", groupAgent: "Agent", groupHost: "Host",
      searchSessions: "Search title, path, or host…",
      peekReadOnly: "Read-only",
      sendToChat: "Send to main chat", copyLatest: "Copy latest reply",
      sessionFilters: "Session filters", filtersActive: "Filters active",
      trackInChat: "Track in chat",
      trackingStarted: "Tracking started in a new chat",
      btnUseTarget: "Reply here",
      composerTitle: "Dispatch",
      tabStandard: "Task",
      tabReview: "Review",
      lblHost: "Host",
      lblAdapter: "Adapter",
      lblTargetSession: "Session ID (optional)",
      btnClear: "Clear",
      phTargetSession: "Leave blank for a new one-shot run",
      lblCwd: "Working directory",
      lblRepoScope: "Allowed paths (optional, comma-separated)",
      phRepoScope: "Defaults to host allowlist",
      lblSandbox: "Mode",
      modeReadOnly: "Read-only",
      modeWrite: "Write",
      lblGpuPolicy: "GPU",
      gpuForbid: "Disabled",
      gpuAllow: "Allowed",
      gpuRequireFree: "Require free",
      lblMinGpus: "Min GPUs",
      lblTimeout: "Timeout (s)",
      lblWait: "Wait",
      lblPrompt: "Prompt",
      phPrompt: "Write instructions for the target agent…",
      reviewLockNote: "Reviews run in read-only mode with GPU disabled.",
      lblReviewQuestion: "Focus",
      phReviewQuestion: "e.g. Check concurrency locks, path handling, and missing tests.",
      lblReviewDiff: "Diff or snippet (optional)",
      phReviewDiff: "Paste git diff or code…",
      btnDispatch: "Send",
      btnDryRun: "Dry run",
      btnCrossReview: "Run review",
      doctorTitle: "Diagnostics",
      btnDoctor: "Run check",
      procMine: "you",
      ledgerTitle: "Dispatch history",
      fltAll: "All",
      fltCompleted: "Completed",
      fltQueued: "Queued",
      fltRejected: "Blocked",
      fltFailed: "Failed",
      mcpTitle: "MCP config",
      btnCopy: "Copy",
      btnCopyJson: "Copy JSON",
      mcpToolsTitle: "MCP tools",
      rawCardToggle: "Raw JSON",
      modalHostTitle: "Add host",
      lblNodeName: "Name *",
      lblNodeKind: "Type",
      lblNodeLabel: "Label",
      lblSshTarget: "SSH host alias *",
      lblProxyUrl: "Proxy URL (optional)",
      lblPathPrefix: "PATH prefix (optional)",
      lblAllowedRepos: "Allowed directories (comma-separated)",
      btnCancel: "Cancel",
      btnSaveHost: "Save",
      modalAdapterTitle: "Add custom adapter",
      lblAdapterId: "ID *",
      lblAdapterLabel: "Label",
      lblBinary: "Command *",
      lblPromptMode: "Prompt input",
      lblRoArgs: "Read-only args (space-separated)",
      lblWrArgs: "Write args (space-separated)",
      lblPromptFlag: "Prompt flag (optional)",
      lblCwdFlag: "CWD flag (optional)",
      lblDescription: "Notes",
      btnSaveAdapter: "Save",
      loading: "Connecting to hosts…",
      allHosts: "All hosts",
      allAdapters: "All adapters",
      probe: "Probe",
      del: "Remove",
      deepDriver: "Native",
      cliDriver: "CLI",
      gpuFree: "Free",
      gpuBusy: "Busy",
      noGpuNote: "No discrete GPU",
      noSessions: "No matching sessions.",
      peek: "Peek",
      target: "Use",
      noTurns: "No recorded turns yet.",
      emptyLedger: "No dispatches yet.",
      copied: "Copied",
      snippetHints: {
        antigravity: "Save to ~/.gemini/config/mcp_config.json.",
        codex: "Append to ~/.codex/config.toml.",
        claude: "Merge into your Claude Code MCP config.",
      },
    },
  };

  const bridge = window.__POLYPHONIA_BRIDGE__;

  function readPreference(key) {
    try { return localStorage.getItem(key); } catch { return null; }
  }

  function writePreference(key, value) {
    try { localStorage.setItem(key, value); } catch { /* Storage is optional in embedded views. */ }
  }

  const state = {
    lang: readPreference("polyphonia.lang") || "zh",
    theme: readPreference("polyphonia.theme") || (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"),
    view: "deck",
    overview: { hosts: [], adapters: [], sessions: [], recent_dispatches: [] },
    meta: null,
    card: null,
    probes: {},
    selectedHost: "",
    sessionHostFilter: "",
    sessionAdapterFilter: "",
    sessionStatusFilter: "",
    sessionSearch: "",
    groupBy: "agent",
    hostTheme: null,
    autoRefresh: false,
    autoRefreshTimer: null,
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

  // 安全轻量 Markdown 渲染（先全量 HTML 转义防 XSS）/ XSS-safe minimal Markdown formatter
  function formatInlineMd(raw) {
    let s = esc(raw);
    const codes = [];
    s = s.replace(/`([^`\n]+)`/g, (_, code) => {
      const idx = codes.length;
      codes.push(`<code>${code}</code>`);
      return `\u0000CODE${idx}\u0000`;
    });
    s = s.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
    s = s.replace(/\[([^\]]+)\]\(([^)]+)\)/g, (_, label, href) => {
      if (/^https?:\/\//i.test(href)) {
        return `<a class="md-link" href="${href}" target="_blank" rel="noopener noreferrer">${label}</a>`;
      }
      return `<span class="md-link" title="${href}">${label}</span>`;
    });
    s = s.replace(/\u0000CODE(\d+)\u0000/g, (_, idx) => codes[Number(idx)] || "");
    return s;
  }

  function renderSafeMarkdown(text) {
    const src = String(text ?? "").replace(/\r\n/g, "\n");
    const blocks = src.split(/(```[\s\S]*?```)/g);
    const out = [];
    for (const block of blocks) {
      if (block.startsWith("```") && block.endsWith("```") && block.length >= 6) {
        const fenced = block.slice(3, -3);
        const info = /^([\w.+#-]*)[ \t]*\n/.exec(fenced);
        const inner = info ? fenced.slice(info[0].length) : fenced;
        out.push(`<div class="code-block"><div class="code-bar"><span>${esc(info?.[1] || "text")}</span><button type="button" class="subtle-btn" data-copy-code>${esc(t("btnCopy"))}</button></div><pre class="md-code"><code>${esc(inner.trimEnd())}</code></pre></div>`);
        continue;
      }
      const lines = block.split("\n");
      let inList = false;
      let para = [];
      const flushPara = () => {
        if (para.length) {
          out.push(`<p>${para.map(formatInlineMd).join("<br>")}</p>`);
          para = [];
        }
      };
      const closeList = () => {
        if (inList) {
          out.push("</ul>");
          inList = false;
        }
      };
      for (const line of lines) {
        const trimmed = line.trim();
        if (!trimmed) {
          flushPara();
          closeList();
          continue;
        }
        const headMatch = trimmed.match(/^#{1,4}\s+(.+)$/);
        if (headMatch) {
          flushPara();
          closeList();
          out.push(`<h4>${formatInlineMd(headMatch[1])}</h4>`);
          continue;
        }
        const listMatch = trimmed.match(/^[-*]\s+(.+)$/);
        if (listMatch) {
          flushPara();
          if (!inList) {
            out.push("<ul>");
            inList = true;
          }
          out.push(`<li>${formatInlineMd(listMatch[1])}</li>`);
          continue;
        }
        closeList();
        para.push(line);
      }
      flushPara();
      closeList();
    }
    return `<div class="turn-md">${out.join("") || "<p>—</p>"}</div>`;
  }

  async function copyText(text, label) {
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      // Embedded hosts can expose selection copying without the async clipboard API.
      const previous = document.activeElement;
      const field = document.createElement("textarea");
      field.className = "clipboard-field";
      field.value = text;
      field.readOnly = true;
      document.body.append(field);
      try {
        field.select();
        if (!document.execCommand("copy")) throw new Error();
      } catch {
        showToast(state.lang === "zh" ? "复制失败" : "Copy failed");
        return;
      } finally {
        field.remove();
        previous?.focus({preventScroll:true});
      }
    }
    showToast(label || t("copied"));
  }

  function showToast(message) {
    const el = $("toast");
    el.textContent = message;
    el.hidden = false;
    clearTimeout(showToast._timer);
    showToast._timer = setTimeout(() => { el.hidden = true; }, 2800);
  }

  async function api(path, options = {}) {
    if (bridge) return bridge.api(path, options);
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
    document.documentElement.toggleAttribute("data-theme-override", Boolean(state.hostTheme && state.theme !== state.hostTheme));
    // 亮色显示月亮提示切换暗色，暗色显示太阳提示切换亮色 / Show moon in light mode and sun in dark mode
    setSvgHidden($("themeIconSun"), state.theme !== "dark");
    setSvgHidden($("themeIconMoon"), state.theme === "dark");
    if (!bridge) writePreference("polyphonia.theme", state.theme);
  }

  function applyI18n() {
    document.documentElement.lang = state.lang === "zh" ? "zh-CN" : "en";
    writePreference("polyphonia.lang", state.lang);
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      el.textContent = t(el.dataset.i18n);
    });
    document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
      el.placeholder = t(el.dataset.i18nPlaceholder);
    });
    renderAll();
  }

  function setView(view) {
    state.view = view;
    $("viewNodes").hidden = view !== "nodes";
    $("viewDeck").hidden = view !== "deck";
    $("viewLedger").hidden = view !== "ledger";
    $("viewConnect").hidden = view !== "connect";
    document.querySelectorAll(".nav-tab").forEach((btn) => {
      const active = btn.dataset.view === view;
      btn.classList.toggle("is-active", active);
      if (active) btn.setAttribute("aria-current", "page");
      else btn.removeAttribute("aria-current");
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

    $("gpuVialStrip").title = t("navNodes");
    const hostCount = `${reachable}/${hosts.length}`;
    $("nodeSummary").textContent = state.lang === "zh"
      ? `${hostCount} 主机在线` : `${hostCount} hosts online`;
    $("gpuVialStrip").dataset.health = !hosts.length ? "unknown" : reachable === hosts.length ? "online" : "degraded";
    document.querySelector(".vial-bank").innerHTML = hosts.flatMap(host => (host.gpus || []).map(g => {
      const {percent, level, used, total} = gpuMemory(g);
      const owners = [...new Set((g.processes || []).map(p => p.user).filter(Boolean))];
      const title = `${host.name} · GPU ${g.index} (${g.name}) · ${used}/${total} GiB · ${g.utilization_pct}% · ${owners.join(", ") || "—"}`;
      return `<span class="gpu-vial is-${level}" style="--fill:${percent}%" title="${esc(title)}" aria-label="${esc(title)}" role="img"></span>`;
    })).join("");
    $("kpiHosts").textContent = `${reachable}/${hosts.length}`;
    $("kpiGpus").textContent = gpus.length ? `${freeGpus}/${gpus.length}` : "CPU";
    $("kpiVoices").textContent = `${enabledVoices}/${adapters.length}`;
    $("kpiSessions").textContent = String(sessions.length);
  }

  function gpuMemory(g) {
    const percent = g.memory_total_mb > 0
      ? Math.min(100, Math.max(0, g.memory_used_mb / g.memory_total_mb * 100)) : 0;
    const level = g.is_free ? "free" : Math.max(percent, g.utilization_pct) >= 80 ? "full" : "busy";
    return {percent, level, used: (g.memory_used_mb / 1024).toFixed(1), total: (g.memory_total_mb / 1024).toFixed(1)};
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
          const {percent, level, used: usedG, total: totalG} = gpuMemory(g);
          const pct = Math.round(percent);
          const fillCls = `is-${level}`;
          const procs = Array.isArray(g.processes) ? g.processes : [];
          const procHtml = procs.length ? `<div class="gpu-procs">${procs.map((p) => {
            const label = p.mine ? t("procMine") : (p.user || "other").split(".")[0];
            const memG = (p.memory_mb / 1024).toFixed(1);
            return `<span class="proc-tag ${p.mine ? "is-mine" : ""}" title="PID ${esc(p.pid)} · ${esc(p.user)}">${esc(label)} · ${memG}G</span>`;
          }).join("")}</div>` : "";
          return `
            <div class="gpu-row">
              <div class="gpu-meta">
                <span class="mono">GPU ${esc(g.index)} · ${esc(g.name.replace("NVIDIA GeForce ", ""))}</span>
                <span class="badge ${g.is_free ? "is-sage" : "is-ochre"}">${esc(g.is_free ? t("gpuFree") : t("gpuBusy"))} · ${esc(g.utilization_pct)}%</span>
              </div>
              <div class="gpu-bar"><div class="gpu-fill ${fillCls}" style="width:${pct}%"></div></div>
              <div class="gpu-meta"><span class="mono">${usedG} / ${totalG} GiB</span><span>${pct}% VRAM</span></div>
              ${procHtml}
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
      const deleteBtn = host.kind === "local" ? "" : `<button class="mini-btn is-danger" type="button" title="${esc(t("del"))}" data-delete-host="${esc(host.name)}">×</button>`;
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
            </div>
            <div class="host-sub-row">
              <span class="host-sub mono">${esc(host.kind === "ssh" ? `ssh:${host.ssh_target}` : "local")} · ${esc(latency)}</span>
              <div class="host-btns">
                <button class="mini-btn" type="button" data-probe-host="${esc(host.name)}">${esc(t("probe"))}</button>
                ${deleteBtn}
              </div>
            </div>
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
      const customRemove = !ad.builtin ? `<button class="mini-btn is-danger" type="button" title="${esc(t("del"))}" data-delete-adapter="${esc(ad.name)}">×</button>` : "";
      return `
        <div class="adapter-row">
          <div class="adapter-info">
            <span class="adapter-title">
              <span>${esc(ad.label || ad.name)}</span>
              <span class="badge ${badgeCls}">${esc(badgeText)}</span>
            </span>
            <span class="adapter-desc" title="${esc(desc)}">${esc(desc)}</span>
          </div>
          ${customRemove}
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
    state.sessionHostFilter = $("sessionHostFilter").value;

    const prevFilterAd = state.sessionAdapterFilter;
    $("sessionAdapterFilter").innerHTML = `<option value="">${esc(t("allAdapters"))}</option>` +
      adapters.filter(a => a.supports_sessions || hasPet(a))
        .map(a => `<option value="${esc(a.name)}">${esc(a.label || a.name)}</option>`).join("");
    $("sessionAdapterFilter").value = prevFilterAd;
    state.sessionAdapterFilter = $("sessionAdapterFilter").value;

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

    if ((prevDispatchHost && prevDispatchHost !== $("dispatchHost").value) ||
        (prevDispatchAd && prevDispatchAd !== $("dispatchAdapter").value)) {
      if (prevDispatchHost !== $("dispatchHost").value) $("dispatchCwd").value = "";
      closePeek();
    }
    for (const id of ["dispatchHost", "dispatchAdapter", "sessionHostFilter", "sessionAdapterFilter"]) {
      pickerSync.get(id)?.();
    }
    renderCwdChips();
  }

  function renderCwdChips() {
    const hostName = $("dispatchHost").value;
    const host = (state.overview.hosts || []).find((h) => h.name === hostName);
    const repos = (host && host.allowed_repos) || [];
    if (repos.length && !$("dispatchCwd").value.trim()) {
      $("dispatchCwd").value = repos[0];
    }
    $("cwdChips").innerHTML = repos.map(repo => `<option value="${esc(repo)}"></option>`).join("");
  }

  const colors = new Map(Object.entries({
    codex: "#e2e8f0", "claude-code": "#d97757", antigravity: "#a855f7", dsh: "#3b82f6",
    pi: "#8b5cf6", hermes: "#06b6d4", "gemini-cli": "#eab308", "kimi-code": "#eab308",
  }));
  const color = adapter => colors.get(adapter) || "#ef4444";
  const soulHeart = (adapter, running = false) => `<svg class="soul-heart${running ? " running" : ""}" style="--agent:${color(adapter)}" viewBox="0 0 11 10" width="12" height="11" aria-hidden="true" shape-rendering="crispEdges"><path fill="${adapter === "antigravity" ? "url(#soul-rainbow)" : "currentColor"}" d="M2 0h2v1h1v1h1V1h1V0h2v1h1v1h1v3h-1v1H9v1H8v1H7v1H6v1H5V9H4V8H3V7H2V6H1V5H0V2h1V1h1V0z"/></svg>`;
  function hasPet(adapter) {
    return adapter.enabled && $(`pet-${adapter.name}`)?.closest(".pet-sprites");
  }

  function renderPerches(selected) {
    const pets = state.overview.adapters.filter(hasPet);
    const roster = pets.map(a => a.name).join(" ");
    const running = new Set(state.overview.sessions.filter(s => s.status === "running").map(s => s.adapter));
    for (const exchange of chat.exchanges) {
      if (!exchange.record && !exchange.dryRun) running.add(exchange.adapter);
    }
    for (const perch of document.querySelectorAll(".pet-perch")) {
      // Keep buttons mounted across routing changes so focus and springs survive a refresh.
      if (perch.dataset.roster !== roster) {
        perch.innerHTML = pets.map((a, i) => `<button type="button" class="pet" data-pet="${esc(a.name)}"
          style="--pet:${color(a.name)};--period:${2.8 + i * .2}s;--delay:${-.63 * i}s">
          <svg class="pet-body" viewBox="0 0 16 11" width="28" height="20" preserveAspectRatio="xMidYMax meet" shape-rendering="crispEdges" aria-hidden="true"><use href="#pet-${esc(a.name)}"/></svg>
          <svg class="pet-note" viewBox="0 0 7 8" shape-rendering="crispEdges" aria-hidden="true"><path fill="currentColor" d="M3 0h2v1h2v2H5V2H4v4H3v1H1V6H0V5h1V4h2z"/></svg>
        </button>`).join("");
        perch.dataset.roster = roster;
      }
      pets.forEach((a, i) => {
        const button = perch.children[i];
        const live = running.has(a.name);
        button.classList.toggle("lit", live);
        button.setAttribute("aria-pressed", String(selected === a.name));
        button.title = `${a.label || a.name} · ${t(live ? "stRunning" : "stIdle")}`;
        button.setAttribute("aria-label", button.title);
      });
    }
  }
  const pickerSync = new Map();
  let openPicker = null;
  const pickerTitles = {host: "lblHost", adapter: "lblAdapter", mode: "lblSandbox", gpu: "lblGpuPolicy"};
  const pickerSvg = path => `<svg aria-hidden="true" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="${path}"/></svg>`;

  function optionDetails(kind, value) {
    if (kind === "adapter" && value) {
      const adapter = state.overview.adapters.find(a => a.name === value);
      const native = ["codex", "antigravity"].includes(adapter?.driver);
      return {icon: soulHeart(value), badge: native ? (state.lang === "zh" ? "原生" : "Native") : "CLI"};
    }
    if (kind === "host" && value) {
      const host = state.overview.hosts.find(h => h.name === value);
      const gpus = host?.gpus || [];
      const badge = gpus.length ? `${gpus.filter(g => g.is_free).length}/${gpus.length} GPU` : host?.kind;
      return {dot: host?.reachable ? "var(--sage)" : "var(--ochre)", badge: badge === "ssh" ? "SSH" : badge};
    }
    return {dot: value ? "var(--mineral)" : "var(--ink-muted)"};
  }

  const optionIcon = details => details.icon || `<i class="opt-dot" style="--opt-dot:${details.dot}"></i>`;

  function enhanceSelect(selectEl, {kind, upward}) {
    const wrapper = document.createElement("span");
    wrapper.className = "opt-picker";
    const trigger = document.createElement("button");
    trigger.className = "opt-trigger";
    trigger.type = "button";
    trigger.id = selectEl.id + "-trigger";
    trigger.setAttribute("role", "combobox");
    trigger.setAttribute("aria-expanded", "false");

    const label = selectEl.closest("label");
    if (label) label.htmlFor = trigger.id;
    selectEl.before(wrapper);
    wrapper.append(selectEl, trigger);
    selectEl.tabIndex = -1;
    selectEl.setAttribute("aria-hidden", "true");

    // A body-level menu escapes the dock's blur and scrolling containment.
    const menu = document.createElement("div");
    menu.className = "opt-menu";
    menu.id = selectEl.id + "-menu";
    menu.dataset.direction = upward ? "up" : "down";
    menu.setAttribute("role", "listbox");
    menu.hidden = true;
    document.body.append(menu);
    trigger.setAttribute("aria-controls", menu.id);
    let active = -1;

    function position() {
      const rect = trigger.getBoundingClientRect();
      const gap = upward ? 8 : 6;
      const available = upward ? rect.top : innerHeight - rect.bottom;
      menu.style.maxHeight = Math.max(0, Math.min(280, available - gap - 6)) + "px";
      menu.style.left = Math.max(6, Math.min(rect.left, innerWidth - menu.offsetWidth - 6)) + "px";
      if (upward) menu.style.bottom = innerHeight - rect.top + gap + "px";
      else menu.style.top = rect.bottom + gap + "px";
    }

    function highlight(index) {
      const previous = menu.querySelector(".is-active");
      previous?.classList.remove("is-active");
      active = index;
      const row = menu.querySelector(`[data-index="${index}"]`);
      if (row) {
        row.classList.add("is-active");
        trigger.setAttribute("aria-activedescendant", row.id);
        row.scrollIntoView({block: "nearest"});
      } else trigger.removeAttribute("aria-activedescendant");
    }

    function close() {
      menu.hidden = true;
      trigger.setAttribute("aria-expanded", "false");
      trigger.removeAttribute("aria-activedescendant");
      openPicker = null;
    }

    function sync() {
      const title = t(pickerTitles[kind]);
      const selected = selectEl.options[selectEl.selectedIndex];
      const caption = selected?.label || "—";
      trigger.innerHTML = optionIcon(optionDetails(kind, selectEl.value)) +
        `<span class="opt-label">${esc(caption)}</span>${pickerSvg("m4 6 4 4 4-4")}`;
      trigger.setAttribute("aria-label", `${title} · ${caption}`);
      trigger.disabled = selectEl.disabled || !selectEl.options.length;
      if (menu.hidden) return;
      if (trigger.disabled) return close();
      menu.setAttribute("aria-label", title);
      menu.innerHTML = `<div class="opt-heading" aria-hidden="true">${esc(title)}</div>` +
        Array.from(selectEl.options, (option, index) => {
          const details = optionDetails(kind, option.value);
          return `<div role="option" class="opt-item" id="${menu.id}-${index}" data-index="${index}" aria-selected="${option.selected}" aria-disabled="${option.disabled}">
            ${optionIcon(details)}<span class="opt-label">${esc(option.label)}</span>
            ${details.badge ? `<small>${esc(details.badge)}</small>` : ""}${option.selected ? pickerSvg("m3 8 3 3 7-7") : ""}
          </div>`;
        }).join("");
      position();
      highlight(selectEl.selectedIndex);
    }

    function open() {
      openPicker?.close();
      trigger.focus({preventScroll: true});
      menu.hidden = false;
      openPicker = {close, position, trigger, menu};
      trigger.setAttribute("aria-expanded", "true");
      sync();
    }

    function choose(index) {
      const option = selectEl.options[index];
      if (!option || option.disabled) return;
      selectEl.selectedIndex = index;
      close();
      trigger.focus({preventScroll: true});
      selectEl.dispatchEvent(new Event("change", {bubbles: true}));
    }

    trigger.addEventListener("click", () => menu.hidden ? open() : close());
    trigger.addEventListener("blur", () => { if (!menu.hidden) close(); });
    menu.addEventListener("mousedown", ev => ev.preventDefault());
    menu.addEventListener("click", ev => {
      const row = ev.target.closest(".opt-item");
      if (row) choose(Number(row.dataset.index));
    });
    trigger.addEventListener("keydown", ev => {
      if (ev.key === "ArrowDown" || ev.key === "ArrowUp") {
        ev.preventDefault();
        if (menu.hidden) return open();
        const step = ev.key === "ArrowDown" ? 1 : -1;
        let next = active < 0 && step < 0 ? selectEl.options.length : active;
        do { next += step; } while (selectEl.options[next]?.disabled);
        if (selectEl.options[next]) highlight(next);
      } else if (!menu.hidden && ["Enter", " ", "Escape"].includes(ev.key)) {
        ev.preventDefault();
        ev.stopPropagation();
        if (ev.key === "Escape") close();
        else choose(active);
      }
    });
    selectEl.addEventListener("change", sync);
    selectEl.addEventListener("focus", () => trigger.focus());
    pickerSync.set(selectEl.id, sync);
    sync();
  }

  function setPickerValue(id, value) {
    $(id).value = value;
    pickerSync.get(id)?.();
  }

  function initPickers() {
    document.querySelectorAll("select[data-opt-picker]").forEach(select => {
      enhanceSelect(select, {kind: select.dataset.optPicker, upward: !!select.closest(".composer-dock")});
    });
    document.addEventListener("pointerdown", ev => {
      if (openPicker && !openPicker.menu.contains(ev.target) && !openPicker.trigger.contains(ev.target)) openPicker.close();
    });
    document.addEventListener("scroll", () => openPicker?.position(), true);
    window.addEventListener("resize", () => openPicker?.position());
  }

  const sessionKey = s => JSON.stringify([s.host, s.adapter, s.session_id]);
  const repoLabel = cwd => (cwd || "").split("/").filter(Boolean).pop() || cwd || "—";
  const collapsed = new Set();
  const expandedSubagents = new Set();

  const expandedHistory = new Set();
  function primaryCandidate(s, primaryCount) {
    if (s.adapter === "codex") return s.status === "running" || s.metadata?.in_codex_app === true;
    if (primaryCount >= 6) return false;
    const title = (s.title || "").trim();
    return s.status === "running" || (title && !title.startsWith("[POLYPHONIA GUARDRAILS]") && [...title].length <= 72);
  }

  function renderSessions() {
    const filtered = Boolean(state.sessionHostFilter || state.sessionAdapterFilter || state.sessionStatusFilter);
    $("toggleFiltersBtn").classList.toggle("has-filters", filtered);
    $("toggleFiltersBtn").querySelector(".filter-active-label").hidden = !filtered;
    const agents = new Map();
    const hosts = new Map();
    const hostLabels = new Map(state.overview.hosts.map(h => [h.name, h.label || h.name]));
    const query = state.sessionSearch.trim().toLowerCase();
    const visible = new Map();
    for (const s of state.overview.sessions) {
      const hostLabel = hostLabels.get(s.host);
      if ((state.sessionHostFilter && state.sessionHostFilter !== s.host) ||
          (state.sessionAdapterFilter && state.sessionAdapterFilter !== s.adapter) ||
          (state.sessionStatusFilter && state.sessionStatusFilter !== s.status) ||
          ![s.title, s.metadata?.agent_nickname, s.cwd, s.host, hostLabel, s.adapter, s.session_id].join(" ").toLowerCase().includes(query)) continue;
      visible.set(sessionKey(s), s);
    }
    const children = new Map();
    const timestamp = s => Date.parse(s.updated_at) || 0;
    const recent = Array.from(visible.values()).sort((a, b) => timestamp(b) - timestamp(a));
    const primaryKeys = new Set();
    if (state.groupBy === "agent") {
      for (const s of recent) {
        if (!agents.has(s.adapter)) agents.set(s.adapter, {roots: [], orphans: [], primary: [], primaryCount: 0, count: 0});
        const section = agents.get(s.adapter);
        section.count++;
        if (query || primaryCandidate(s, section.primaryCount)) {
          primaryKeys.add(sessionKey(s));
          section.primaryCount++;
        }
      }
    }
    for (const s of recent) {
      const primary = primaryKeys.has(sessionKey(s));
      let section = agents.get(s.adapter);
      const parentId = s.metadata?.parent_session_id;
      const parentKey = sessionKey({...s, session_id: parentId});
      if (parentId && visible.has(parentKey) && primaryKeys.has(parentKey) === primary && !query) {
        if (!children.has(parentKey)) children.set(parentKey, []);
        children.get(parentKey).push(s);
        continue;
      }
      if (primary) {
        section.primary.push(s);
        continue;
      }
      if (state.groupBy === "host") {
        if (!hosts.has(s.host)) hosts.set(s.host, new Map());
        const dirs = hosts.get(s.host);
        if (!dirs.has(s.cwd)) dirs.set(s.cwd, {roots: [], orphans: []});
        section = dirs.get(s.cwd);
      }
      (parentId || s.metadata?.is_subagent ? section.orphans : section.roots).push(s);
    }
    function group(key, label, body, count, icon = "") {
      return `<details data-group="${esc(key)}" ${query || !collapsed.has(key) ? "open" : ""}><summary title="${esc(label)}">${icon}<span>${esc(label)}</span><small>${count}</small></summary>${body}</details>`;
    }
    function disclosure(key, sessions, orphan = false) {
      if (!sessions?.length) return "";
      const count = sessions.length;
      const label = orphan ? (state.lang === "zh" ? "其他子 Agent" : "Other subagents") :
        (state.lang === "zh" ? `${count} 个子 Agent` : `${count} subagent${count === 1 ? "" : "s"}`);
      const prominent = primaryKeys.has(key);
      const open = query || (prominent ? !collapsed.has(key) : expandedSubagents.has(key));
      return `<details class="subagents" ${prominent ? "data-group" : "data-subagents"}="${esc(key)}" ${open ? "open" : ""}>
        <summary><span>${esc(label)}</span>${orphan ? `<small>${count}</small>` : ""}</summary>
        ${sessions.map(s => row(s, true)).join("")}</details>`;
    }
    function sourceBadge(s) {
      if (s.adapter !== "codex") return "";
      if (s.metadata?.in_codex_app === true) {
        return '<span class="source-pill is-app" title="在 Codex 桌面端可见 / Visible in Codex App">App</span>';
      }
      if (s.metadata?.codex_source === "cli") {
        return '<span class="source-pill" title="仅后台 CLI，Codex 桌面端不显示 / CLI-only, hidden in Codex App">CLI</span>';
      }
      return "";
    }
    function row(s, child = false) {
      const selected = state.activePeek && sessionKey(state.activePeek) === sessionKey(s);
      return `<button class="session-row${primaryKeys.has(sessionKey(s)) ? " is-primary" : ""}${s.status === "running" ? " is-running" : ""}" aria-pressed="${!!selected}" data-session="${esc(sessionKey(s))}" style="--agent:${color(s.adapter)}">
        ${soulHeart(s.adapter, s.status === "running")}<strong>${child ? "↳ " : ""}${esc((child && s.metadata?.agent_nickname) || s.title || s.session_id)}</strong>
        <span class="row-meta">${sourceBadge(s)}<span>${esc(hostLabels.get(s.host) || s.host)} · ${esc(repoLabel(s.cwd))}</span> · <time>${esc(formatRelative(s.updated_at))}</time></span></button>` + disclosure(sessionKey(s), children.get(sessionKey(s)));
    }
    const sectionBody = (section, key) => section.roots.map(s => row(s)).join("") + disclosure(key, section.orphans, true);
    const sections = state.groupBy === "agent" ? Array.from(agents, ([adapter, section]) => {
      const key = JSON.stringify(["agent", adapter]);
      const label = state.overview.adapters.find(a => a.name === adapter)?.label || adapter;
      const primary = section.primary.map(s => row(s, !!s.metadata?.is_subagent)).join("");
      const count = section.count - section.primaryCount;
      const caption = adapter === "codex"
        ? (state.lang === "zh" ? "仅后台 / 一次性派单" : "CLI &amp; hidden in App")
        : (state.lang === "zh" ? "一次性派单与更早会话" : "One-shot &amp; older");
      const history = count ? `<details class="session-history" data-history="${esc(key)}" ${expandedHistory.has(key) ? "open" : ""}>
        <summary>${caption} (${count})</summary>${sectionBody(section, key)}</details>` : "";
      return group(key, label, primary + history, section.count, soulHeart(adapter));
    }) : Array.from(hosts, ([host, dirs]) => {
      const projects = Array.from(dirs, ([cwd, section]) => {
        const key = JSON.stringify(["folder", host, cwd]);
        return group(key, repoLabel(cwd), sectionBody(section, key), section.roots.length + section.orphans.length);
      });
      return group(JSON.stringify(["host", host]), hostLabels.get(host) || host, projects.join(""), dirs.size);
    });
    $("sessionList").innerHTML = sections.join("") || `<div class="empty-hint">${esc(t("noSessions"))}</div>`;
  }

  // Keep in-flight exchanges attached to their originating conversation during navigation.
  const sessionChats = new Map();
  function conversation() { return { turns: [], exchanges: [], error: "", loading: false }; }
  let chat = conversation();
  let peekRequest = 0;

  function message(role, body, label, timestamp) {
    const date = new Date(timestamp ?? NaN);
    const time = Number.isFinite(date.getTime()) ? `<time datetime="${date.toISOString()}">${esc(date.toLocaleTimeString(state.lang, {hour: "2-digit", minute: "2-digit"}))}</time>` : "";
    const agent = role === "agent";
    return `<article class="bubble ${role}"${agent ? ` style="--agent:${color(label)}"` : ""}><header>${agent ? soulHeart(label) : ""}${esc(label)}${time}</header>${renderSafeMarkdown(body)}</article>`;
  }

  function turnText(turn) {
    const body = turn.message || turn.text || turn.content;
    if (typeof body === "string") return body;
    if (Array.isArray(body)) return body.map(part => typeof part === "string" ? part : part?.text || "").join("\n");
    return typeof body?.text === "string" ? body.text : "";
  }

  function latestReply() {
    const exchange = chat.exchanges.findLast(x => !x.dryRun && x.record?.status === "completed" && x.record.output?.trim());
    if (exchange) return exchange.record.output;
    const turn = chat.turns.findLast(item =>
      ["agent_message", "assistant_message", "agent_summary", "assistant", "model"].includes(item.type) ||
      ["assistant", "agent", "model"].includes(item.role));
    return turn ? turnText(turn) : "";
  }

  function renderChat() {
    const session = state.activePeek;
    const host = $("dispatchHost").value;
    const adapter = $("dispatchAdapter").value;
    const cwd = $("dispatchCwd").value;
    renderPerches(adapter);
    $("dispatchForm").classList.toggle("is-waiting", chat.exchanges.some(x => !x.record));
    const title = session?.title || session?.session_id || t("newSession");
    $("peekTitle").textContent = title;
    document.querySelector(".cockpit-chat").style.setProperty("--agent", color(adapter));
    $("peekMeta").innerHTML = [`<span>${adapter ? soulHeart(adapter) : ""} ${esc(adapter || "—")}</span>`,
      `<span>${esc(host || "—")}</span>`, `<code title="${esc(cwd)}">${esc(cwd || "—")}</code>`,
      statusBadge(session?.status || "idle")].join("");
    $("copyLatestBtn").disabled = !latestReply();
    $("peekRefreshBtn").hidden = !session;
    $("clearTargetSessionBtn").hidden = !$("dispatchTargetSession").value;
    if (!session) {
      const latest = chat.exchanges.at(-1)?.record;
      setChatSummary("peekChatBtn", latest ? [host, adapter, latest.status || (latest.allowed ? "Dry run passed" : "Dry run blocked"), latest.dispatch_id].filter(Boolean).join(" · ") : "");
    }
    const empty = !session && !chat.exchanges.length;
    $("welcome").hidden = !empty;
    if (empty) {
      const h = state.overview.hosts.find(item => item.name === host);
      const picks = (key, label, options, current) => `<div class="pick-group"><h3>${esc(label)}</h3><div>${options.map(([value, name]) =>
        `<button type="button" data-pick="${key}" data-value="${esc(value)}" aria-pressed="${value === current}" title="${esc(value)}">${key === "dispatchAdapter" ? soulHeart(value) : ""}${esc(name)}</button>`).join("") || "—"}</div></div>`;
      $("welcome").innerHTML = `<div class="signal" aria-hidden="true">${[14,28,42,22,34,16].map(n => `<i style="height:${n}px"></i>`).join("")}</div>
        <h2>${esc(t("welcome"))}</h2>` +
        picks("dispatchAdapter", t("lblAdapter"), state.overview.adapters.filter(a => a.enabled).map(a => [a.name,a.label || a.name]),adapter) +
        picks("dispatchHost", t("lblHost"), state.overview.hosts.filter(h => h.enabled).map(h => [h.name,h.label || h.name]),host) +
        picks("dispatchCwd", t("lblCwd"), (h?.allowed_repos || []).map(r => [r,repoLabel(r)]),cwd);
    }
    $("peekTurns").innerHTML = chat.turns.map(turn => {
      const user = turn.type === "user_message" || turn.role === "user";
      return message(user ? "user" : "agent", turnText(turn), user ? t("you") : adapter, turn.timestamp);
    }).join("") + (chat.error || chat.loading || (session && !chat.turns.length) ?
      `<p class="chat-note">${esc(chat.error || (chat.loading ? "…" : t("noTurns")))}</p>` : "");
    $("liveTurns").innerHTML = chat.exchanges.map(x => {
      const waiting = state.lang === "zh" ? `正在等待 ${x.adapter} 回复…` : `Waiting for ${x.adapter}…`;
      return (x.dryRun ? "" : message("user", x.prompt, t("you"), x.started)) +
        (!x.record ? `<div class="pending">${esc(waiting)}</div>` :
          x.record.status === "completed" && x.record.output ? message("agent", x.record.output, x.adapter, x.record.updated_at || x.record.created_at) : `<article class="receipt-box">${receiptHtml(x.record)}</article>`);
    }).join("");
  }
  function bottom() { $("chatStream").scrollTop = $("chatStream").scrollHeight; }

  function syncComposerUi() {
    const isReview = state.composerMode === "cross_review";
    $("standardPromptGroup").hidden = isReview;
    $("reviewPromptGroup").hidden = !isReview;
    $("tabStandard").classList.toggle("is-active", !isReview);
    $("tabReview").classList.toggle("is-active", isReview);
    $("dispatchLabel").textContent = isReview ? t("btnCrossReview") : t("btnDispatch");

    $("policyMode").disabled = $("gpuPolicy").disabled = isReview;
    setPickerValue("policyMode", isReview ? "read_only" : state.policyMode);
    setPickerValue("gpuPolicy", isReview ? "forbid" : state.gpuPolicy);
    $("minGpusField").hidden = isReview || state.gpuPolicy !== "require_free";
    $("clearTargetSessionBtn").hidden = !$("dispatchTargetSession").value.trim();
    renderChat();
  }

  // 渲染派单或预检回执 / Render dispatch or dry-run receipt inline
  function receiptHtml(record) {
    if (record.dry_run) {
      const ok = Boolean(record.allowed);
      const badge = ok
        ? `<span class="badge is-sage">${esc(state.lang === "zh" ? "预检通过" : "Dry run passed")}</span>`
        : `<span class="badge is-crimson">${esc(state.lang === "zh" ? "预检拦截" : "Dry run blocked")}</span>`;
      const errBlock = record.error
        ? `<pre class="receipt-pre mono" style="color:var(--crimson)">${esc(JSON.stringify(record.error, null, 2))}</pre>`
        : "";
      const previewBlock = record.guarded_prompt_preview
        ? `<details class="ledger-details"><summary>${esc(state.lang === "zh" ? "查看将发送的护栏提示" : "Inspect guarded prompt")}</summary><pre class="receipt-pre mono">${esc(record.guarded_prompt_preview)}</pre></details>`
        : "";
      const freeInfo = record.free_gpus !== null && record.free_gpus !== undefined ? `<span>free_gpus: ${esc(record.free_gpus)}</span>` : "";
      return `
        <div class="receipt-head">
          <div class="session-badges">
            ${badge}
            <span class="badge is-mineral">${esc(record.adapter)}</span>
            <span class="badge is-muted">${esc(record.host)}</span>
          </div>
          <span class="session-time">${esc(state.lang === "zh" ? "未执行 · 不写账本" : "Not executed")}</span>
        </div>
        <div class="ledger-meta mono">
          <span>cwd: ${esc(record.cwd)}</span>
          <span>mode: ${esc(record.policy && record.policy.mode)}</span>
          <span>gpu: ${esc(record.policy && record.policy.gpu_policy)}</span>
          ${freeInfo}
        </div>
        ${errBlock}
        ${previewBlock}
      `;
    }
    const errBlock = record.error
      ? `<pre class="receipt-pre mono" style="color:var(--crimson)">${esc(JSON.stringify(record.error, null, 2))}</pre>`
      : "";
    const outBlock = record.output
      ? `<pre class="receipt-pre mono">${esc(record.output)}</pre>`
      : "";
    return `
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
          <span class="field-label">${esc(state.lang === "zh" ? "配置文件" : "Config")}</span>
          <span class="meta-val mono">${esc(state.meta.config_path)}</span>
        </div>
        <div class="meta-cell">
          <span class="field-label">${esc(state.lang === "zh" ? "默认策略" : "Defaults")}</span>
          <span class="meta-val mono">${esc(defs.default_mode)} · gpu:${esc(defs.default_gpu_policy)}</span>
        </div>
        <div class="meta-cell">
          <span class="field-label">${esc(state.lang === "zh" ? "监听地址" : "Bind")}</span>
          <span class="meta-val mono">127.0.0.1</span>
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

  function setConnectionStatus(online) {
    $("offlineBanner").hidden = online;
    const dot = $("healthDot");
    dot.classList.toggle("is-sage", online);
    dot.classList.toggle("is-crimson", !online);
  }

  async function refreshOverview(silent = false, initial = false) {
    if (!silent) $("refreshBtn").classList.add("is-spinning");
    try {
      const launch = initial && bridge ? await bridge.initialState() : null;
      const [health, overview, meta] = launch ? [launch.health, launch.overview, launch.meta] : await Promise.all([
        api("/api/health"),
        api("/api/overview"),
        api("/api/meta").catch(() => null),
      ]);
      setConnectionStatus(true);
      state.meta = meta || state.meta;
      const isDemo = Boolean(meta && meta.demo);
      $("versionTag").textContent = isDemo ? `v${health.version} · Demo` : `v${health.version}`;
      state.overview = overview;
      if (launch?.host && overview.hosts.some(h => h.name === launch.host)) {
        state.selectedHost = state.sessionHostFilter = launch.host;
      }
      if (launch?.adapter && overview.adapters.some(a => a.name === launch.adapter && a.supports_sessions)) {
        state.sessionAdapterFilter = launch.adapter;
      }
      renderAll();
      if (launch) {
        if (overview.hosts.some(h => h.enabled && h.name === launch.host)) { setPickerValue("dispatchHost", launch.host); $("dispatchCwd").value = ""; }
        if (overview.adapters.some(a => a.enabled && a.name === launch.adapter)) setPickerValue("dispatchAdapter", launch.adapter);
        renderCwdChips();
        renderChat();
        setView(launch.view || "deck");
      }
    } catch (err) {
      setConnectionStatus(false);
      if (!silent) showToast(err.message);
    } finally {
      if (!silent) $("refreshBtn").classList.remove("is-spinning");
    }
  }

  async function openPeek(host, adapter, sessionId, background = false) {
    const stream = $("chatStream");
    const follow = !background || stream.scrollHeight - stream.scrollTop - stream.clientHeight < 24;
    const request = ++peekRequest;
    const key = sessionKey({host, adapter, session_id: sessionId});
    const session = state.overview.sessions.find(s => sessionKey(s) === key) || {host, adapter, session_id: sessionId, cwd: $("dispatchCwd").value};
    if (!background && (!state.activePeek || sessionKey(state.activePeek) !== key)) {
      stream.classList.remove("is-entering");
      void stream.offsetWidth;
      stream.classList.add("is-entering");
    }
    state.activePeek = session;
    if (!sessionChats.has(key)) sessionChats.set(key, conversation());
    chat = sessionChats.get(key);
    setPickerValue("dispatchHost", host);
    setPickerValue("dispatchAdapter", adapter);
    $("dispatchCwd").value = session.cwd || "";
    $("dispatchTargetSession").value = sessionId;
    chat.loading = !background;
    chat.error = "";
    setChatSummary("peekChatBtn", "");
    setChatSummary("peekTrackBtn", "");
    renderSessions();
    renderChat();
    try {
      const data = await api(`/api/sessions/${encodeURIComponent(host)}/${encodeURIComponent(adapter)}/${encodeURIComponent(sessionId)}/peek?tail=20`);
      if (request !== peekRequest) return;
      if (data.found === false) throw new Error(state.lang === "zh" ? "会话不存在" : "Session not found");
      Object.assign(session, data.session);
      if (session.cwd) $("dispatchCwd").value = session.cwd;
      chat.turns = (data.turns || []).filter(turn => turn && turn.kind !== "status" &&
        !["task_started", "turn_aborted", "interrupted", "task_complete"].includes(turn.type) &&
        turnText(turn).trim());
      // Drop local echoes only once the upstream log contains the completed exchange.
      chat.exchanges = chat.exchanges.filter(x => !x.record?.output || !chat.turns.some(turn =>
        turn.timestamp && Date.parse(turn.timestamp) >= x.started &&
        turnText(turn).trim() === x.record.output.trim()));
      const summary = [host, adapter, session.title || sessionId, turnText(chat.turns.at(-1) || {}).slice(0,200)].filter(Boolean).join(" · ");
      setChatSummary("peekChatBtn", summary);
      setChatSummary("peekTrackBtn", "Use Polyphonia to track this external session and continue it when asked.\n" +
        JSON.stringify({host, adapter, session_id: sessionId, cwd: session.cwd, latest_turns: chat.turns.slice(-4).map(turn => turnText(turn).slice(0,400))}));
    } catch (err) {
      if (request === peekRequest) chat.error = err.message;
    } finally {
      if (request === peekRequest) {
        chat.loading = false;
        renderChat();
        if (follow) bottom();
      }
    }
  }

  function closePeek() {
    ++peekRequest;
    state.activePeek = null;
    chat = conversation();
    $("dispatchTargetSession").value = "";
    setChatSummary("peekChatBtn", "");
    setChatSummary("peekTrackBtn", "");
    renderSessions();
    renderChat();
  }

  function showSessionList() {
    $("viewDeck").classList.remove("is-narrow-chat");
    const selected = $("sessionList").querySelector('[aria-pressed="true"]');
    (selected || $("newChatBtn")).focus();
  }

  // 绑定所有交互事件 / Wire UI event handlers
  function bindEvents() {
    document.addEventListener("pointermove", (ev) => {
      if (ev.pointerType === "touch") return;
      const surface = ev.target.closest?.(".session-row, #dispatchForm, .card, .opt-menu, .new-chat, .node-summary");
      if (!surface) return;
      const { left, top } = surface.getBoundingClientRect();
      surface.style.setProperty("--mx", `${ev.clientX - left}px`);
      surface.style.setProperty("--my", `${ev.clientY - top}px`);
    }, { passive: true });

    document.querySelectorAll(".nav-tab").forEach((btn) => {
      btn.addEventListener("click", () => setView(btn.dataset.view));
    });

    async function refreshConsole(silent) {
      const current = state.activePeek;
      await refreshOverview(silent);
      if (current && state.activePeek === current && state.view === "deck") {
        await openPeek(current.host, current.adapter, current.session_id, true);
      }
    }
    $("refreshBtn").addEventListener("click", () => refreshConsole(false));
    $("retryConnectBtn").addEventListener("click", () => refreshOverview(false));
    $("autoRefreshBtn").addEventListener("click", () => {
      state.autoRefresh = !state.autoRefresh;
      const btn = $("autoRefreshBtn");
      btn.classList.toggle("is-active", state.autoRefresh);
      btn.setAttribute("aria-pressed", String(state.autoRefresh));
      $("autoRefreshDot").classList.toggle("is-sage", state.autoRefresh);
      $("autoRefreshDot").classList.toggle("is-muted", !state.autoRefresh);
      clearInterval(state.autoRefreshTimer);
      if (state.autoRefresh) {
        state.autoRefreshTimer = setInterval(() => {
          if (!document.hidden) refreshConsole(true);
        }, 15000);
        showToast(state.lang === "zh" ? "已开启 15 秒自动刷新" : "Auto-refresh every 15s");
      } else {
        showToast(state.lang === "zh" ? "已关闭自动刷新" : "Auto-refresh off");
      }
    });
    $("langBtn").addEventListener("click", () => {
      state.lang = state.lang === "zh" ? "en" : "zh";
      applyI18n();
      if (state.view === "connect") renderConnect();
    });
    $("themeBtn").addEventListener("click", () => {
      state.theme = state.theme === "dark" ? "light" : "dark";
      applyTheme();
    });

    $("chatBackBtn").addEventListener("click", showSessionList);

    // 主机栏事件委托 / Host rail event delegation
    $("hostList").addEventListener("click", async (ev) => {
      const selectBtn = ev.target.closest("[data-select-host]");
      if (selectBtn) {
        const name = selectBtn.dataset.selectHost;
        state.selectedHost = state.selectedHost === name ? "" : name;
        state.sessionHostFilter = state.selectedHost;
        setPickerValue("sessionHostFilter", state.selectedHost);
        if (state.selectedHost) {
          setPickerValue("dispatchHost", state.selectedHost);
          $("dispatchCwd").value = "";
          closePeek();
          renderCwdChips();
        }
        renderHosts();
        renderSessions();
        renderChat();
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
      const delBtn = ev.target.closest("[data-delete-adapter]");
      if (delBtn) {
        try {
          await api(`/api/adapters/${encodeURIComponent(delBtn.dataset.deleteAdapter)}`, { method: "DELETE" });
          await refreshOverview();
        } catch (err) {
          showToast(err.message);
        }
        return;
      }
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
        renderChat();
        showToast(`${updated.label}: ${updated.enabled ? "ON" : "OFF"}`);
      } catch (err) {
        showToast(err.message);
      } finally {
        btn.disabled = false;
      }
    });

    // 会话过滤与卡片动作 / Session filters & actions
    $("toggleFiltersBtn").addEventListener("click", () => {
      const tray = $("sessionFilterTray");
      tray.inert = !tray.inert;
      $("toggleFiltersBtn").setAttribute("aria-expanded", String(!tray.inert));
    });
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
    $("sessionGrouping").addEventListener("click", ev => {
      const selected = ev.target.closest("[data-group-by]");
      if (!selected) return;
      state.groupBy = selected.dataset.groupBy;
      for (const button of $("sessionGrouping").querySelectorAll("button")) {
        button.classList.toggle("is-active", button === selected);
        button.setAttribute("aria-pressed", String(button === selected));
      }
      renderSessions();
    });
    $("sessionStatusFilter").addEventListener("click", (ev) => {
      const btn = ev.target.closest("[data-sess-status]");
      if (!btn) return;
      state.sessionStatusFilter = btn.dataset.sessStatus;
      document.querySelectorAll("#sessionStatusFilter .seg-btn").forEach((b) => {
        b.classList.toggle("is-active", b === btn);
        b.setAttribute("aria-pressed", String(b === btn));
      });
      renderSessions();
    });

    $("sessionList").addEventListener("click", (ev) => {
      const row = ev.target.closest("[data-session]");
      if (!row) return;
      $("viewDeck").classList.add("is-narrow-chat");
      openPeek(...JSON.parse(row.dataset.session));
      if (matchMedia("(width < 760px)").matches) $("chatBackBtn").focus();
    });
    $("sessionList").addEventListener("toggle", ev => {
      const group = ev.target;
      if (!group.isConnected) return;
      if (group.dataset.history) {
        if (group.open) expandedHistory.add(group.dataset.history);
        else expandedHistory.delete(group.dataset.history);
        return;
      }
      if (group.dataset.subagents) {
        if (!state.sessionSearch.trim()) {
          if (group.open) expandedSubagents.add(group.dataset.subagents);
          else expandedSubagents.delete(group.dataset.subagents);
        }
        return;
      }
      if (!group.dataset.group || state.sessionSearch.trim()) return;
      if (group.open) collapsed.delete(group.dataset.group);
      else collapsed.add(group.dataset.group);
    }, true);
    $("newChatBtn").addEventListener("click", () => {
      $("viewDeck").classList.add("is-narrow-chat");
      closePeek();
      for (const id of ["dispatchPrompt","reviewQuestion","reviewDiff"]) $(id).value = "";
      $(state.composerMode === "dispatch" ? "dispatchPrompt" : "reviewQuestion").focus();
    });
    const hopTimers = new WeakMap();
    for (const perch of document.querySelectorAll(".pet-perch")) {
      perch.addEventListener("click", ev => {
        const pet = ev.target.closest("[data-pet]");
        if (!pet) return;
        const agent = pet.dataset.pet;
        const select = $("dispatchAdapter");
        if (select.value !== agent) {
          select.value = agent;
          select.dispatchEvent(new Event("change"));
        }
        pet.classList.remove("is-hopping");
        void pet.offsetWidth;
        pet.classList.add("is-hopping");
        clearTimeout(hopTimers.get(pet));
        hopTimers.set(pet, setTimeout(() => pet.classList.remove("is-hopping"), 420));
        if (matchMedia("(width < 760px)").matches) {
          setPickerValue("sessionAdapterFilter", agent);
          state.sessionAdapterFilter = agent;
          renderSessions();
          const label = select.selectedOptions[0].textContent;
          showToast(state.lang === "zh" ? `已选择 ${label}` : `Selected ${label}`);
        }
      });
    }
    $("gpuVialStrip").addEventListener("click", () => setView("nodes"));
    $("copyLatestBtn").addEventListener("click", () => {
      const reply = latestReply();
      if (reply) copyText(reply);
    });
    $("peekRefreshBtn").addEventListener("click", () => {
      const s = state.activePeek;
      if (s) openPeek(s.host, s.adapter, s.session_id);
    });
    $("chatStream").addEventListener("click", ev => {
      const code = ev.target.closest("[data-copy-code]");
      if (code) copyText(code.closest(".code-block").querySelector("code").textContent);
      const pick = ev.target.closest("[data-pick]");
      if (!pick) return;
      $(pick.dataset.pick).value = pick.dataset.value;
      $(pick.dataset.pick).dispatchEvent(new Event("change"));
      $(state.composerMode === "dispatch" ? "dispatchPrompt" : "reviewQuestion").focus();
    });

    // 派单台控制 / Composer controls
    document.querySelectorAll("[data-composer-mode]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.composerMode = btn.dataset.composerMode;
        syncComposerUi();
      });
    });
    for (const id of ["policyMode", "gpuPolicy"]) {
      $(id).addEventListener("change", () => {
        state[id] = $(id).value;
        syncComposerUi();
      });
    }

    for (const id of ["dispatchHost", "dispatchAdapter", "dispatchCwd"]) {
      $(id).addEventListener("change", () => {
        if (id === "dispatchHost") $("dispatchCwd").value = "";
        closePeek();
        renderCwdChips();
        renderChat();
      });
    }
    $("dispatchTargetSession").addEventListener("change", () => {
      const target = $("dispatchTargetSession").value.trim();
      if (target) openPeek($("dispatchHost").value, $("dispatchAdapter").value, target);
      else closePeek();
    });
    $("clearTargetSessionBtn").addEventListener("click", closePeek);
    for (const id of ["dispatchPrompt", "reviewQuestion", "reviewDiff"]) {
      $(id).addEventListener("input", () => {
        $(id).style.height = "auto";
        $(id).style.height = Math.min($(id).scrollHeight + 2, 140) + "px";
      });
    }

    // 提交派单、复核或预检 / Submit dispatch, cross-review, or dry-run
    async function submitDispatch(dryRun) {
      const submitBtn = $("dispatchSubmitBtn");
      const dryBtn = $("dispatchDryRunBtn");
      if (submitBtn.disabled || !$("dispatchForm").reportValidity()) return;
      const host = $("dispatchHost").value;
      const adapter = $("dispatchAdapter").value;
      const cwd = $("dispatchCwd").value.trim();
      const targetSession = $("dispatchTargetSession").value.trim();
      const scopeRaw = $("dispatchRepoScope").value.trim();
      const repoScope = scopeRaw ? scopeRaw.split(",").map((s) => s.trim()).filter(Boolean) : null;
      const policy = {
        mode: state.composerMode === "cross_review" ? "read_only" : state.policyMode,
        gpu_policy: state.composerMode === "cross_review" ? "forbid" : state.gpuPolicy,
        min_free_gpus: state.composerMode !== "cross_review" && state.gpuPolicy === "require_free" ? Math.max(1, Number($("dispatchMinGpus").value) || 1) : 0,
        timeout_sec: Math.max(10, Number($("dispatchTimeout").value) || 180),
      };
      if (repoScope) policy.repo_scope = repoScope;

      const payload = { host, adapter, cwd, policy, wait: dryRun ? false : $("dispatchWait").checked, dry_run: Boolean(dryRun) };
      if (targetSession) payload.target_session = targetSession;

      let endpoint = "/api/dispatch";
      if (state.composerMode === "cross_review") {
        endpoint = "/api/cross-review";
        payload.question = $("reviewQuestion").value.trim();
        payload.diff = $("reviewDiff").value;
        if (!payload.question && !payload.diff.trim()) {
          showToast(state.lang === "zh" ? "请填写复核焦点或粘贴代码片段" : "Provide a focus or diff");
          return;
        }
      } else {
        payload.prompt = $("dispatchPrompt").value.trim();
        if (!payload.prompt) {
          showToast(state.lang === "zh" ? "请输入任务内容" : "Enter a prompt");
          return;
        }
      }

      const origin = chat;
      const prompt = payload.prompt || [payload.question, payload.diff].filter(Boolean).join("\n");
      if (!targetSession && !dryRun) {
        const history = origin.exchanges.filter(x => x.record?.status === "completed" && !x.dryRun)
          .map(x => ({user: x.prompt, assistant: x.record.output}));
        if (history.length) {
          const field = payload.prompt ? "prompt" : "question";
          payload[field] = `Previous conversation:\n${JSON.stringify(history)}\n\n${payload[field] || ""}`;
        }
      }
      const exchange = { prompt, adapter, dryRun, started: Date.now() };
      origin.exchanges.push(exchange);
      const input = payload.prompt ? $("dispatchPrompt") : $("reviewQuestion");
      if (!dryRun) {
        input.value = "";
        input.style.height = "";
        if (payload.diff !== undefined) $("reviewDiff").value = "";
      }
      renderChat();
      bottom();
      submitBtn.disabled = true;
      dryBtn.disabled = true;
      try {
        exchange.record = await api(endpoint, { method: "POST", body: payload });
        if (chat === origin) { renderChat(); bottom(); }
        if (!dryRun) {
          await refreshOverview(true);
          const id = targetSession || exchange.record.metadata?.thread_id;
          if (id && chat === origin) {
            sessionChats.set(sessionKey({host, adapter, session_id:id}), origin);
            await openPeek(host, adapter, id);
          }
        }
      } catch (err) {
        exchange.record = {host, adapter, cwd, policy, status: "failed", error: {detail:err.message}};
        if (chat === origin) { renderChat(); bottom(); }
      } finally {
        submitBtn.disabled = false;
        dryBtn.disabled = false;
      }
    }

    $("dispatchForm").addEventListener("submit", (ev) => {
      ev.preventDefault();
      submitDispatch(false);
    });
    $("dispatchDryRunBtn").addEventListener("click", () => submitDispatch(true));

    // 运行环境诊断 / Run diagnostics
    $("runDoctorBtn").addEventListener("click", async () => {
      const btn = $("runDoctorBtn");
      const box = $("doctorResult");
      btn.disabled = true;
      try {
        const report = await api("/api/doctor");
        box.hidden = false;
        const hostsHtml = (report.hosts || []).map((h) => {
          const avail = Object.entries(h.adapters || {}).filter(([, v]) => v && v.available).map(([k]) => k).join(", ") || "—";
          return `
            <div class="doctor-row">
              <div class="session-badges">
                <span class="dot ${h.reachable ? "is-sage" : "is-crimson"}"></span>
                <strong>${esc(h.name)}</strong>
                <span class="mono" style="color:var(--ink-muted)">Python ${esc(h.python_version || "?")} · ${esc(h.free_gpu_count)}/${esc(h.gpu_count)} GPU</span>
              </div>
              <span class="mono" style="color:var(--ink-secondary)">${esc(avail)}</span>
            </div>`;
        }).join("");
        const mcpHtml = Object.entries(report.mcp_clients || {}).map(([name, info]) =>
          `<span class="badge ${info && info.registered ? "is-sage" : "is-muted"}">MCP ${esc(name)}: ${info && info.registered ? "ok" : "—"}</span>`
        ).join("");
        box.innerHTML = `
          <div class="session-badges">
            <span class="badge ${report.ok ? "is-sage" : "is-crimson"}">${report.ok ? "OK" : "CHECK"}</span>
            <span class="badge is-muted">Python ${esc(report.python && report.python.version)}</span>
            <span class="badge ${report.ledger && report.ledger.writable ? "is-sage" : "is-crimson"}">Ledger</span>
            ${mcpHtml}
          </div>
          ${hostsHtml}`;
      } catch (err) {
        showToast(err.message);
      } finally {
        btn.disabled = false;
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

    $("copySnippetBtn").addEventListener("click", () => copyText(state.currentSnippet));
    $("copyCardBtn").addEventListener("click", () => copyText(JSON.stringify(state.card || {}, null, 2)));

    // 键盘快捷键与弹窗遮罩关闭 / Keyboard shortcuts & modal backdrop dismissal
    document.addEventListener("keydown", (ev) => {
      const tag = (ev.target && ev.target.tagName) || "";
      const editing = tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT";
      if (ev.key === "/" && !editing && state.view === "deck") {
        ev.preventDefault();
        if (matchMedia("(width < 760px)").matches) $("viewDeck").classList.remove("is-narrow-chat");
        $("sessionSearchInput").focus();
      } else if (ev.key === "Escape" && document.querySelector(".action-menu[open],.advanced[open]")) {
        document.querySelectorAll(".action-menu[open],.advanced[open]").forEach(el => el.open = false);
      } else if (ev.key === "Escape" && state.view === "deck" && matchMedia("(width < 760px)").matches && $("viewDeck").classList.contains("is-narrow-chat")) {
        showSessionList();
      } else if (ev.key === "Escape" && state.view === "deck" && state.activePeek) {
        closePeek();
      }
    });

    ["dispatchPrompt", "reviewQuestion", "reviewDiff"].forEach((id) => {
      $(id).addEventListener("keydown", (ev) => {
        if ((ev.metaKey || ev.ctrlKey) && ev.key === "Enter") {
          ev.preventDefault();
          submitDispatch(ev.shiftKey);
        }
      });
    });

    ["addHostModal", "addAdapterModal"].forEach((id) => {
      $(id).addEventListener("click", (ev) => {
        if (ev.target === ev.currentTarget) ev.currentTarget.close();
      });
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

  function setChatSummary(id, summary) {
    if (!bridge) return;
    const button = $(id);
    button.dataset.summary = summary;
    button.hidden = !summary || !bridge.getCapabilities().message;
  }

  if (bridge) {
    document.documentElement.classList.add("is-mcp-app");
    const trackButton = $("peekTrackBtn");
    trackButton.addEventListener("click", async () => {
      trackButton.disabled = true;
      try {
        await bridge.trackInNewConversation(trackButton.dataset.summary);
        showToast(t("trackingStarted"));
      } catch (err) {
        showToast(err.message);
      } finally {
        trackButton.disabled = false;
      }
    });
    $("peekChatBtn").addEventListener("click", async () => {
      try { await bridge.sendMessage($("peekChatBtn").dataset.summary); }
      catch (err) { showToast(err.message); }
    });
    window.addEventListener("polyphonia:host-context", ({ detail }) => {
      if (detail.theme) {
        state.theme = detail.theme;
        state.hostTheme = detail.theme;
        applyTheme();
      }
      for (const id of ["peekChatBtn", "peekTrackBtn"]) setChatSummary(id, $(id).dataset.summary || "");
    });
  }

  // 启动初始化 / Bootstrapping
  applyTheme();
  initPickers();
  bindEvents();
  applyI18n();
  refreshOverview(false, true);
})();
