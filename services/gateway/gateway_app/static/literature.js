/* DataShine · Literature Atlas
 * 静态文献数据 + 筛选/搜索/已读进度 + 内嵌 PDF 阅读器。
 * 全部论文来自 arXiv 公开预印本，PDF 随平台分发于 /static/papers/。
 */

const PAPERS = [
  {
    no: "01",
    id: "2510.16872",
    theme: "agent",
    date: "2025-10",
    title: "DeepAnalyze: Agentic Large Language Models for Autonomous Data Science",
    titleZh: "DeepAnalyze：面向自主数据科学的智能体大模型",
    authors: "Shaolei Zhang, Ju Fan, Meihao Fan, Guoliang Li, Xiaoyong Du",
    tags: ["Agentic LLM", "课程式训练", "端到端报告", "8B"],
    why: "DataShine 报告流水线的直接思想来源：不做固定工作流，而是让模型自己决定从数据源到报告的每一步。",
    points: [
      "提出 DeepAnalyze-8B，覆盖从原始数据源到分析师级深度研究报告的全链路。",
      "用课程式智能体训练模拟人类数据科学家的成长路径，分阶段习得并整合多种能力。",
      "针对高复杂度任务中的奖励稀疏问题设计训练环境，强调在真实数据环境中学习。",
    ],
    abstract:
      "Autonomous data science, from raw data sources to analyst-grade deep research reports, has been a long-standing challenge, and is now becoming feasible with the emergence of powerful large language models. Recent workflow-based data agents remain fundamentally limited due to their reliance on predefined workflows. We introduce DeepAnalyze-8B, the first agentic LLM designed for autonomous data science.",
    file: "/static/papers/deepanalyze-2510.16872.pdf",
    size: "3.3 MB",
  },
  {
    no: "02",
    id: "2402.18679",
    theme: "agent",
    date: "2024-02",
    title: "Data Interpreter: An LLM Agent For Data Science",
    titleZh: "Data Interpreter：面向数据科学的 LLM 智能体",
    authors: "Sirui Hong, Yizhang Lin, Bang Liu, Bangbang Liu, Binhao Wu, Ceyao Zhang",
    tags: ["分层图建模", "可编程节点", "端到端"],
    why: "智能体式分析的早期范式代表作，正面回应「任务长期相互关联、中间数据实时变化」两个真实痛点。",
    points: [
      "Hierarchical Graph Modeling：把复杂问题拆成可管理的子问题，支持动态节点生成与图优化。",
      "Programmable Node Generation：对每个子问题反复精化与验证，迭代提升代码生成的鲁棒性。",
      "面向端到端数据科学流程，而不是孤立的单点任务，便于评估完整工作流。",
    ],
    abstract:
      "LLM-based agents have shown effectiveness across many applications. However, their use in data science scenarios requiring long-term interconnected tasks, dynamic data adjustments and domain expertise remains challenging. We present Data Interpreter, an LLM-based agent designed to automatically solve various data science problems end-to-end with hierarchical graph modeling and programmable node generation.",
    file: "/static/papers/data-interpreter-2402.18679.pdf",
    size: "4.8 MB",
  },
  {
    no: "03",
    id: "2509.21825",
    theme: "agent",
    date: "2025-09",
    title: "DS-STAR: Data Science Agent for Solving Diverse Tasks across Heterogeneous Formats and Open-Ended Queries",
    titleZh: "DS-STAR：跨异构格式与开放式问题的数据科学智能体",
    authors: "Jaehyun Nam, Jinsung Yoon, Jiefeng Chen, Raj Sinha, Jinwoo Shin, Tomas Pfister",
    tags: ["异构格式", "研究报告", "开放式问题"],
    why: "直接回应「真实数据不止一种格式、真实问题没有标准答案」这两件事，与 DataShine 多源接入 + 报告的目标一致。",
    points: [
      "统一处理并整合多种异构格式的数据，而不是假设输入是一张干净的 CSV。",
      "从简单问答升级为面向开放式查询的完整研究报告生成。",
      "在 DABStep、DABStep-Research、KramaBench、DA-Code 四个基准上取得当时最优表现。",
    ],
    abstract:
      "Existing agents often struggle with the complexity of real-world workflows that require exploring multiple sources and synthesizing open-ended insights. We introduce DS-STAR, a specialized agent designed to seamlessly process and integrate data across diverse heterogeneous formats, and to move beyond simple QA to generate comprehensive research reports for open-ended queries.",
    file: "/static/papers/ds-star-2509.21825.pdf",
    size: "3.4 MB",
  },
  {
    no: "04",
    id: "2412.14222",
    theme: "survey",
    date: "2024-12",
    title: "A Survey on Large Language Model-based Agents for Statistics and Data Science",
    titleZh: "面向统计学与数据科学的 LLM 智能体综述",
    authors: "Maojun Sun, Ruijian Han, Binyan Jiang, Houduo Qi, Defeng Sun, Yancheng Yuan",
    tags: ["综述", "统计视角", "设计要素"],
    why: "从统计学传统出发梳理 data agents，术语与能力边界讲得最清楚，适合先建立整体框架。",
    points: [
      "系统回顾 data agents 的演进、能力与应用，定位其在分析范式中的位置。",
      "拆解 planning、reasoning、reflection、multi-agent、UI、knowledge 等关键设计要素。",
      "强调降低分析门槛的价值：让没有相关专业背景的用户也能完成复杂数据任务。",
    ],
    abstract:
      "Data agents powered by large language models have shown significant potential to transform the traditional data analysis paradigm. This survey provides an overview of the evolution, capabilities, and applications of LLM-based data agents, and details essential features such as planning, reasoning, reflection, multi-agent collaboration, user interface, knowledge integration, and system design.",
    file: "/static/papers/survey-llm-agents-statistics-2412.14222.pdf",
    size: "4.7 MB",
  },
  {
    no: "05",
    id: "2508.02744",
    theme: "survey",
    date: "2025-08",
    title: "Large Language Model-based Data Science Agent: A Survey",
    titleZh: "基于大模型的数据科学智能体综述",
    authors: "Ke Chen, Peiran Wang, Yaoning Yu, Xianyang Zhan, Haohan Wang",
    tags: ["综述", "双视角", "设计原则"],
    why: "同时给出「智能体视角」和「数据科学流程视角」两张地图，可直接对照设计平台模块。",
    points: [
      "智能体视角：围绕角色、执行、知识、反思四类要素总结设计原则。",
      "数据科学视角：覆盖预处理、模型开发、评估、可视化等关键流程环节。",
      "以设计模式为单位组织文献，便于迁移到自己的系统架构。",
    ],
    abstract:
      "This survey presents a comprehensive analysis of LLM-based agents designed for data science tasks. From the agent perspective, we discuss key design principles covering agent roles, execution, knowledge, and reflection methods. From the data science perspective, we identify key processes including data preprocessing, model development, evaluation, and visualization.",
    file: "/static/papers/survey-llm-data-science-agent-2508.02744.pdf",
    size: "6.1 MB",
  },
  {
    no: "06",
    id: "2510.04023",
    theme: "survey",
    date: "2025-10",
    title: "LLM-Based Data Science Agents: A Survey of Capabilities, Challenges, and Future Directions",
    titleZh: "基于大模型的数据科学智能体：能力、挑战与未来方向综述",
    authors: "Mizanur Rahman, Amran Bhuiyan, Mohammed Saidul Islam, Md Tahmid Rahman Laskar, Ridwan Mahbub, Ahmed Masry",
    tags: ["综述", "生命周期", "45 个系统"],
    why: "首个「生命周期对齐」的分类法，把 45 个系统映射到数据科学六阶段，最适合用来查漏补缺。",
    points: [
      "六阶段映射：业务理解与数据获取 → 探索分析与可视化 → 特征工程 → 模型构建与选择 → 解释与说明 → 部署与监控。",
      "五个横切维度：推理与规划风格、模态集成、工具编排深度、学习与对齐等。",
      "明确指出各阶段的能力缺口与未来研究方向。",
    ],
    abstract:
      "This survey presents the first comprehensive, lifecycle-aligned taxonomy of data science agents, systematically mapping forty-five systems onto the six stages of the end-to-end data science process. Each agent is further annotated along five cross-cutting design dimensions, including reasoning and planning style, modality integration, and tool orchestration depth.",
    file: "/static/papers/survey-llm-data-science-agents-2510.04023.pdf",
    size: "0.8 MB",
  },
  {
    no: "07",
    id: "2509.23988",
    theme: "survey",
    date: "2025-09",
    title: "LLM/Agent-as-Data-Analyst: A Survey",
    titleZh: "LLM/Agent 作为数据分析师：综述",
    authors: "Zirui Tang, Weizheng Wang, Zihang Zhou, Yang Jiao, Bangrui Xu, Boyu Niu",
    tags: ["综述", "数据模态", "NL2SQL"],
    why: "按「数据模态」而非按任务组织，覆盖结构化 / 半结构化 / 非结构化，是「多源接入」路线的参考坐标。",
    points: [
      "结构化数据方向：NL2SQL、NL2GQL、ModelQA 等技术的演进与比较。",
      "半结构化数据方向：标记语言理解、半结构化表格问答。",
      "归纳语义感知、模态混合、自主流水线、工具增强等设计目标。",
    ],
    abstract:
      "LLMs and agent techniques have brought a fundamental shift in the functionality and development paradigm of data analysis tasks. From a modality perspective, we review LLM-based techniques for structured data (e.g., NL2SQL, NL2GQL, ModelQA), semi-structured data (e.g., markup language understanding, semi-structured table QA), and beyond.",
    file: "/static/papers/llm-agent-as-data-analyst-2509.23988.pdf",
    size: "6.1 MB",
  },
  {
    no: "08",
    id: "2506.19794",
    theme: "eval",
    date: "2025-06",
    title: "Why Do Open-Source LLMs Struggle with Data Analysis? A Systematic Empirical Study",
    titleZh: "开源大模型为何做不好数据分析？一项系统性实证研究",
    authors: "Yuqi Zhu, Yi Zhong, Jintian Zhang, Ziheng Zhang, Shuofei Qiao, Yujie Luo",
    tags: ["实证研究", "策略规划", "能力边界"],
    why: "用受控实验回答「差在哪」，对选择模型、设计交互与构造训练数据都有直接指导意义。",
    points: [
      "策略规划质量是决定数据分析表现的首要因素，优先级高于单纯的代码能力。",
      "交互设计与任务复杂度显著影响模型的推理表现。",
      "数据质量与训练样本构造同样关键，构成开源模型的主要短板之一。",
    ],
    abstract:
      "LLMs hold promise in automating data analysis tasks, yet open-source models face significant limitations in reasoning-intensive scenarios. We evaluate model behavior across data understanding, code generation, and strategic planning. Results show that strategic planning quality serves as the primary determinant of model performance, and that interaction design and task complexity significantly influence reasoning.",
    file: "/static/papers/open-source-llm-data-analysis-2506.19794.pdf",
    size: "1.1 MB",
  },
  {
    no: "09",
    id: "2411.07763",
    theme: "eval",
    date: "2024-11",
    title: "Spider 2.0: Evaluating Language Models on Real-World Enterprise Text-to-SQL Workflows",
    titleZh: "Spider 2.0：在真实企业级 Text-to-SQL 工作流上评估语言模型",
    authors: "Fangyu Lei, Jixuan Chen, Yuxiao Ye, Ruisheng Cao, Dongchan Shin, Hongjin Su",
    tags: ["Benchmark", "企业级", "Text-to-SQL"],
    why: "把评测从「单条 SQL」推到「跨库、跨方言、多步操作」的真实工作流，直接暴露能力差距。",
    points: [
      "632 个来自企业级数据库用例的真实 Text-to-SQL 工作流问题。",
      "数据库常包含上千列，分布在 BigQuery、Snowflake 等本地或云数据库系统中。",
      "解题往往需要理解并检索上下文、编写多条不同方言的 SQL，并完成从数据变换到分析的多种操作。",
    ],
    abstract:
      "Real-world enterprise text-to-SQL workflows often involve complex cloud or local data across various database systems, multiple SQL queries in various dialects, and diverse operations from data transformation to analytics. We introduce Spider 2.0, an evaluation framework comprising 632 real-world workflow problems derived from enterprise-level database use cases.",
    file: "/static/papers/spider2-2411.07763.pdf",
    size: "4.4 MB",
  },
  {
    no: "10",
    id: "2410.07331",
    theme: "eval",
    date: "2024-10",
    title: "DA-Code: Agent Data Science Code Generation Benchmark for Large Language Models",
    titleZh: "DA-Code：面向大模型智能体数据科学的代码生成基准",
    authors: "Yiming Huang, Jianwen Luo, Yan Yu, Yitong Zhang, Fangyu Lei, Yifan Wei",
    tags: ["Benchmark", "代码生成", "数据清洗"],
    why: "专门评测「智能体式数据科学」的代码生成，任务强调 grounding 与 planning，而非普通函数题。",
    points: [
      "任务本身具有挑战性，要求模型具备 grounding 与 planning 的高级编码能力。",
      "样本全部基于真实且多样的数据，覆盖复杂数据清洗与分析任务。",
      "解题需要组合使用数据科学编程语言，完成多步处理并推导答案。",
    ],
    abstract:
      "We introduce DA-Code, a code generation benchmark specifically designed to assess LLMs on agent-based data science tasks. The tasks are inherently challenging and demand advanced coding skills in grounding and planning; examples are based on real and diverse data, covering a wide range of complex data wrangling and analytics tasks.",
    file: "/static/papers/da-code-2410.07331.pdf",
    size: "2.4 MB",
  },
];

const THEME_LABELS = {
  agent: "自主智能体",
  survey: "综述全景",
  eval: "能力评测",
};

const READ_KEY = "datashine.literature.read.v1";
const TOTAL = PAPERS.length;

const state = {
  theme: "all",
  query: "",
  unreadOnly: false,
  read: new Set(loadRead()),
  activeId: null,
  lastFocus: null,
};

function loadRead() {
  try {
    const raw = JSON.parse(localStorage.getItem(READ_KEY) || "[]");
    return Array.isArray(raw) ? raw.filter((id) => PAPERS.some((p) => p.id === id)) : [];
  } catch {
    return [];
  }
}

function saveRead() {
  try {
    localStorage.setItem(READ_KEY, JSON.stringify([...state.read]));
  } catch {
    /* 隐私模式下忽略写入失败 */
  }
}

function byId(id) {
  return PAPERS.find((paper) => paper.id === id) || null;
}

function matches(paper) {
  if (state.theme !== "all" && paper.theme !== state.theme) return false;
  if (state.unreadOnly && state.read.has(paper.id)) return false;
  const query = state.query.trim().toLowerCase();
  if (!query) return true;
  return [paper.title, paper.titleZh, paper.authors, paper.tags.join(" "), paper.why, paper.id]
    .join(" ")
    .toLowerCase()
    .includes(query);
}

function cardTemplate(paper, index) {
  const isRead = state.read.has(paper.id);
  return `
    <article class="lit-card${isRead ? " is-read" : ""}" data-theme="${paper.theme}" data-id="${paper.id}"
             style="animation-delay:${Math.min(index * 35, 280)}ms">
      <div class="lit-card-top">
        <span class="lit-no">${paper.no}</span>
        <span class="lit-flags">
          ${isRead ? '<span class="lit-read-stamp">READ</span>' : ""}
          <span class="lit-theme">${THEME_LABELS[paper.theme]}</span>
        </span>
      </div>
      <h3>${paper.title}</h3>
      <p class="lit-card-zh">${paper.titleZh}</p>
      <p class="lit-authors">${paper.authors}</p>
      <div class="lit-tags">${paper.tags.map((tag) => `<span class="lit-tag">${tag}</span>`).join("")}</div>
      <p class="lit-why"><b>WHY IT MATTERS</b>${paper.why}</p>
      <ul class="lit-points">${paper.points.map((point) => `<li>${point}</li>`).join("")}</ul>
      <div class="lit-card-foot">
        <span class="lit-date">arXiv ${paper.id} · ${paper.date}</span>
        <div class="lit-acts">
          <button type="button" class="lit-act lit-act-primary" data-open="${paper.id}">阅读 PDF</button>
          <button type="button" class="lit-act" data-mark="${paper.id}">${isRead ? "取消已读" : "标记已读"}</button>
        </div>
      </div>
    </article>
  `;
}

function render() {
  const grid = document.getElementById("litGrid");
  const empty = document.getElementById("litEmpty");
  const visible = PAPERS.filter(matches);

  grid.innerHTML = visible.map(cardTemplate).join("");
  empty.hidden = visible.length > 0;

  const countEl = document.getElementById("litResultCount");
  if (countEl) countEl.textContent = `${visible.length} 篇`;

  updateProgress();
}

function updateProgress() {
  const readCount = state.read.size;
  const pct = Math.round((readCount / TOTAL) * 100);
  const counter = document.getElementById("litCounter");
  const stat = document.getElementById("litStatRead");
  const fill = document.getElementById("litProgressFill");
  if (counter) counter.textContent = `${readCount} / ${TOTAL} 已读`;
  if (stat) stat.textContent = `${pct}%`;
  if (fill) fill.style.width = `${pct}%`;
}

function toggleRead(id) {
  if (state.read.has(id)) state.read.delete(id);
  else state.read.add(id);
  saveRead();
  render();
  if (state.activeId === id) syncReaderMark();
}

function syncReaderMark() {
  const btn = document.getElementById("readerMark");
  if (!btn) return;
  const isRead = state.activeId ? state.read.has(state.activeId) : false;
  btn.textContent = isRead ? "取消已读" : "标记已读";
  btn.classList.toggle("lit-act-primary", !isRead);
}

function readerSideTemplate(paper) {
  return `
    <div class="lit-side-block">
      <h4>WHY IT MATTERS</h4>
      <p>${paper.why}</p>
    </div>
    <div class="lit-side-block">
      <h4>KEY POINTS</h4>
      <ul class="lit-side-list">${paper.points.map((point) => `<li>${point}</li>`).join("")}</ul>
    </div>
    <div class="lit-side-block">
      <h4>ABSTRACT（原文）</h4>
      <p>${paper.abstract}</p>
    </div>
    <div class="lit-side-block">
      <h4>METADATA</h4>
      <div class="lit-side-meta">
        <div><span>arXiv</span><b>${paper.id}</b></div>
        <div><span>DATE</span><b>${paper.date}</b></div>
        <div><span>AUTHORS</span><b>${paper.authors}</b></div>
        <div><span>FILE</span><b>${paper.size} · PDF</b></div>
      </div>
    </div>
  `;
}

function openReader(id) {
  const paper = byId(id);
  if (!paper) return;

  state.activeId = id;
  state.lastFocus = document.activeElement;

  document.getElementById("readerNo").textContent = paper.no;
  document.getElementById("readerTitle").textContent = paper.title;
  document.getElementById("readerMetaLine").textContent = `${paper.titleZh} · ${paper.date}`;
  document.getElementById("readerSide").innerHTML = readerSideTemplate(paper);

  const abs = document.getElementById("readerAbs");
  abs.href = `https://arxiv.org/abs/${paper.id}`;
  const download = document.getElementById("readerDownload");
  download.href = paper.file;

  showReaderLoading(paper);
  const frame = document.getElementById("readerFrame");
  frame.src = `${paper.file}#view=FitH&navpanes=0`;

  syncReaderMark();
  document.getElementById("litReader").hidden = false;
  document.body.style.overflow = "hidden";
  document.getElementById("readerClose").focus();
}

function closeReader() {
  const reader = document.getElementById("litReader");
  if (reader.hidden) return;
  reader.hidden = true;
  hideReaderLoading();
  document.getElementById("readerFrame").src = "about:blank";
  document.body.style.overflow = "";
  state.activeId = null;
  if (state.lastFocus && typeof state.lastFocus.focus === "function") state.lastFocus.focus();
  state.lastFocus = null;
}

/* —— PDF 预取与加载态 —— */

const prefetched = new Set();

function prefetchPaper(id) {
  const paper = byId(id);
  if (!paper || prefetched.has(id)) return;
  prefetched.add(id);
  const link = document.createElement("link");
  link.rel = "prefetch";
  link.href = paper.file;
  document.head.appendChild(link);
}

function showReaderLoading(paper) {
  const hint = document.getElementById("readerLoadingHint");
  hint.textContent = `全文 ${paper.size} · 正在按需加载，首屏出来后即可翻页`;
  document.getElementById("readerLoadingOpen").href = paper.file;
  document.getElementById("readerLoading").hidden = false;
}

function hideReaderLoading() {
  const box = document.getElementById("readerLoading");
  if (box) box.hidden = true;
}

function initThemeFilter() {
  document.getElementById("litSeg").addEventListener("click", (event) => {
    const btn = event.target.closest("[data-theme]");
    if (!btn) return;
    state.theme = btn.dataset.theme;
    document.querySelectorAll(".lit-seg-btn").forEach((node) => {
      const active = node === btn;
      node.classList.toggle("is-active", active);
      node.setAttribute("aria-selected", String(active));
    });
    render();
  });
}

function initSearch() {
  const input = document.getElementById("litSearch");
  let timer = 0;
  input.addEventListener("input", () => {
    window.clearTimeout(timer);
    timer = window.setTimeout(() => {
      state.query = input.value;
      render();
    }, 120);
  });

  document.getElementById("litUnreadOnly").addEventListener("change", (event) => {
    state.unreadOnly = event.target.checked;
    render();
  });
}

function initGrid() {
  const grid = document.getElementById("litGrid");
  grid.addEventListener("click", (event) => {
    const openBtn = event.target.closest("[data-open]");
    if (openBtn) {
      openReader(openBtn.dataset.open);
      return;
    }
    const markBtn = event.target.closest("[data-mark]");
    if (markBtn) toggleRead(markBtn.dataset.mark);
  });

  // 悬停/聚焦「阅读 PDF」时后台预取，点击即可命中缓存
  const maybePrefetch = (event) => {
    const btn = event.target.closest("[data-open]");
    if (btn) prefetchPaper(btn.dataset.open);
  };
  grid.addEventListener("pointerover", maybePrefetch);
  grid.addEventListener("focusin", maybePrefetch);
}

function initReader() {
  document.getElementById("readerClose").addEventListener("click", closeReader);
  document.getElementById("litReader").addEventListener("click", (event) => {
    if (event.target.dataset.close === "1") closeReader();
  });
  document.getElementById("readerFrame").addEventListener("load", () => {
    if (state.activeId) hideReaderLoading();
  });
  document.getElementById("readerMark").addEventListener("click", () => {
    if (state.activeId) toggleRead(state.activeId);
  });
}

function initKeyboard() {
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      closeReader();
      return;
    }
    const tag = (event.target.tagName || "").toLowerCase();
    const typing = tag === "input" || tag === "textarea" || event.target.isContentEditable;
    if (event.key === "/" && !typing) {
      event.preventDefault();
      document.getElementById("litSearch").focus();
    }
  });
}

function initReset() {
  document.getElementById("litReset").addEventListener("click", () => {
    if (!state.read.size) return;
    if (!window.confirm(`确定清空 ${state.read.size} 篇的已读记录？`)) return;
    state.read.clear();
    saveRead();
    render();
  });
}

function boot() {
  initThemeFilter();
  initSearch();
  initGrid();
  initReader();
  initKeyboard();
  initReset();
  render();
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", boot);
} else {
  boot();
}
