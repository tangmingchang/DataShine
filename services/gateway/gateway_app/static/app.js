const CASE_CSV_URL = "/static/samples/weibo_nongfu_fukushima.csv";
const CASE_NAME = "社媒样本数据集";

const CHART_MUTED = "#8B8E91";
const CHART_AXIS = "#E2E4E5";
const CHART_INK = "#3D3539";
const PALETTE = {
  ink: "#3D3539",
  accent: "#0F9EA8",
  teal: "#008B82",
  blue: "#45728F",
  mint: "#8CD1B2",
  purple: "#8B84A3",
  coral: "#D67967",
};

const PRESET_SWATCHES = [
  PALETTE.teal,
  PALETTE.accent,
  PALETTE.blue,
  PALETTE.mint,
  PALETTE.purple,
  PALETTE.coral,
];

const PREVIEW_COLUMNS = [
  "create_time",
  "author_name",
  "content",
  "liked_count",
  "comment_count",
  "share_count",
  "ip_location",
  "comment_nickname",
  "comment_content",
  "comment_like_count",
  "comment_ip_location",
  "keyword",
];

/** 评论明细预览：优先展示评论侧字段，原帖字段折叠为短摘要 */
const COMMENT_PREVIEW_SPEC = [
  { key: "comment_create_time", fallbacks: ["create_time_comment", "create_time"], label: "评论时间" },
  { key: "comment_nickname", fallbacks: [], label: "评论用户" },
  { key: "comment_content", fallbacks: [], label: "评论内容" },
  { key: "comment_like_count", fallbacks: [], label: "评论点赞" },
  { key: "comment_ip_location", fallbacks: [], label: "评论属地" },
  { key: "author_name", fallbacks: [], label: "原帖作者" },
  { key: "post_snippet", fallbacks: [], label: "原帖摘要" },
  { key: "liked_count", fallbacks: [], label: "原帖点赞" },
];

let currentProfile = null;
let highlightedIndex = null;
let toastTimer = null;
let selectedChartId = "custom";
let selectedElementId = null;
let selectedElementLabel = "";
let lastCrawlBundle = null;
let customPlotSpec = null;
const elementColors = {};

const DEFAULT_CHART_CATALOG = [
  { id: "grouped_bar", chart: "分组柱状图", family: "类别比较", chapter: "第4章", best_for: "比较不同地区下男女评论量。" },
  { id: "rank_bar", chart: "条形排行图", family: "类别比较", chapter: "第4章", best_for: "展示属地声量 TOP N。" },
  { id: "lollipop", chart: "棒棒糖图", family: "类别比较", chapter: "第4章", best_for: "用点线强调类别排序。" },
  { id: "scatter", chart: "散点图", family: "数据关系", chapter: "第5章", best_for: "观察点赞与评论关系。" },
  { id: "bubble", chart: "气泡图", family: "数据关系", chapter: "第5章", best_for: "点赞、评论、转发三维关系。" },
  { id: "histogram", chart: "直方图", family: "数据分布", chapter: "第6章", best_for: "评论点赞分布形态。" },
  { id: "boxplot", chart: "箱线图", family: "数据分布", chapter: "第6章", best_for: "分属地评论点赞分布。" },
  { id: "line", chart: "折线图", family: "时间序列", chapter: "第7章", best_for: "评论热度随时间变化。" },
  { id: "area", chart: "面积图", family: "时间序列", chapter: "第7章", best_for: "评论量趋势面积表达。" },
  { id: "donut", chart: "环图", family: "局部整体", chapter: "第8章", best_for: "评论性别结构占比。" },
  { id: "pie", chart: "饼图", family: "局部整体", chapter: "第8章", best_for: "局部占整体的比例结构。" },
  { id: "radar", chart: "雷达图", family: "高维数据", chapter: "第9章", best_for: "多指标均值轮廓对比。" },
  { id: "heatmap", chart: "相关性热力图", family: "高维数据", chapter: "第9章", best_for: "互动指标相关矩阵。" },
  { id: "geo_rank", chart: "地域分布图", family: "地理空间", chapter: "第10章", best_for: "IP 属地空间声量。" },
  { id: "word_rank", chart: "词频排行图", family: "文本分析", chapter: "文本分析", best_for: "全量文本高频词。" },
  { id: "word_cloud", chart: "词云图", family: "文本分析", chapter: "文本分析", best_for: "词云呈现文本焦点。" },
];

const CHART_THUMBS = {
  custom: `<svg viewBox="0 0 64 36"><rect x="8" y="20" width="8" height="10" fill="${PALETTE.teal}"/><rect x="20" y="12" width="8" height="18" fill="${PALETTE.accent}"/><rect x="32" y="8" width="8" height="22" fill="${PALETTE.blue}"/><circle cx="50" cy="14" r="5" fill="${PALETTE.mint}"/></svg>`,
  grouped_bar: `<svg viewBox="0 0 64 36"><rect x="8" y="14" width="6" height="16" fill="${PALETTE.teal}"/><rect x="15" y="18" width="6" height="12" fill="${PALETTE.accent}"/><rect x="28" y="10" width="6" height="20" fill="${PALETTE.teal}"/><rect x="35" y="16" width="6" height="14" fill="${PALETTE.accent}"/><rect x="48" y="8" width="6" height="22" fill="${PALETTE.teal}"/><rect x="55" y="14" width="6" height="16" fill="${PALETTE.accent}"/></svg>`,
  rank_bar: `<svg viewBox="0 0 64 36"><rect x="10" y="6" width="40" height="5" rx="2" fill="${PALETTE.teal}"/><rect x="10" y="15" width="28" height="5" rx="2" fill="${PALETTE.accent}"/><rect x="10" y="24" width="18" height="5" rx="2" fill="${PALETTE.mint}"/></svg>`,
  lollipop: `<svg viewBox="0 0 64 36"><line x1="8" y1="28" x2="18" y2="12" stroke="${PALETTE.blue}"/><circle cx="18" cy="12" r="3" fill="${PALETTE.teal}"/><line x1="24" y1="28" x2="34" y2="16" stroke="${PALETTE.blue}"/><circle cx="34" cy="16" r="3" fill="${PALETTE.accent}"/><line x1="40" y1="28" x2="52" y2="8" stroke="${PALETTE.blue}"/><circle cx="52" cy="8" r="3" fill="${PALETTE.purple}"/></svg>`,
  scatter: `<svg viewBox="0 0 64 36"><circle cx="14" cy="22" r="2.5" fill="${PALETTE.accent}"/><circle cx="24" cy="14" r="2.5" fill="${PALETTE.accent}"/><circle cx="34" cy="18" r="2.5" fill="${PALETTE.blue}"/><circle cx="44" cy="10" r="2.5" fill="${PALETTE.teal}"/><circle cx="52" cy="20" r="2.5" fill="${PALETTE.accent}"/></svg>`,
  bubble: `<svg viewBox="0 0 64 36"><circle cx="16" cy="20" r="4" fill="${PALETTE.teal}" opacity=".8"/><circle cx="30" cy="12" r="7" fill="${PALETTE.accent}" opacity=".75"/><circle cx="48" cy="18" r="5" fill="${PALETTE.purple}" opacity=".8"/></svg>`,
  histogram: `<svg viewBox="0 0 64 36"><rect x="8" y="20" width="7" height="10" fill="${PALETTE.teal}"/><rect x="18" y="12" width="7" height="18" fill="${PALETTE.teal}"/><rect x="28" y="8" width="7" height="22" fill="${PALETTE.teal}"/><rect x="38" y="14" width="7" height="16" fill="${PALETTE.accent}"/><rect x="48" y="18" width="7" height="12" fill="${PALETTE.mint}"/></svg>`,
  boxplot: `<svg viewBox="0 0 64 36"><line x1="16" y1="8" x2="16" y2="28" stroke="${PALETTE.blue}"/><rect x="11" y="12" width="10" height="12" fill="${PALETTE.teal}" opacity=".35" stroke="${PALETTE.teal}"/><line x1="32" y1="6" x2="32" y2="30" stroke="${PALETTE.blue}"/><rect x="27" y="10" width="10" height="14" fill="${PALETTE.accent}" opacity=".35" stroke="${PALETTE.accent}"/><line x1="48" y1="10" x2="48" y2="26" stroke="${PALETTE.blue}"/><rect x="43" y="14" width="10" height="8" fill="${PALETTE.purple}" opacity=".35" stroke="${PALETTE.purple}"/></svg>`,
  line: `<svg viewBox="0 0 64 36"><polyline points="8,26 20,18 32,22 44,10 56,14" fill="none" stroke="${PALETTE.accent}" stroke-width="2"/><circle cx="20" cy="18" r="2" fill="${PALETTE.accent}"/><circle cx="44" cy="10" r="2" fill="${PALETTE.accent}"/></svg>`,
  area: `<svg viewBox="0 0 64 36"><path d="M8,28 L20,16 L32,20 L44,10 L56,14 L56,28 Z" fill="${PALETTE.mint}" opacity=".55"/><polyline points="8,28 20,16 32,20 44,10 56,14" fill="none" stroke="${PALETTE.teal}" stroke-width="2"/></svg>`,
  donut: `<svg viewBox="0 0 64 36"><circle cx="32" cy="18" r="12" fill="${PALETTE.teal}"/><path d="M32,6 A12,12 0 0,1 44,18 L32,18 Z" fill="${PALETTE.accent}"/><circle cx="32" cy="18" r="6" fill="#fff"/></svg>`,
  pie: `<svg viewBox="0 0 64 36"><circle cx="32" cy="18" r="12" fill="${PALETTE.teal}"/><path d="M32,18 L32,6 A12,12 0 0,1 42.4,26.4 Z" fill="${PALETTE.accent}"/><path d="M32,18 L42.4,26.4 A12,12 0 0,1 22,27.5 Z" fill="${PALETTE.purple}"/></svg>`,
  radar: `<svg viewBox="0 0 64 36"><polygon points="32,6 48,16 42,30 22,30 16,16" fill="none" stroke="${PALETTE.blue}"/><polygon points="32,12 42,18 38,26 26,26 22,18" fill="${PALETTE.mint}" opacity=".55" stroke="${PALETTE.teal}"/></svg>`,
  heatmap: `<svg viewBox="0 0 64 36"><rect x="12" y="6" width="10" height="10" fill="${PALETTE.teal}"/><rect x="24" y="6" width="10" height="10" fill="${PALETTE.mint}"/><rect x="36" y="6" width="10" height="10" fill="${PALETTE.blue}"/><rect x="12" y="18" width="10" height="10" fill="${PALETTE.mint}"/><rect x="24" y="18" width="10" height="10" fill="${PALETTE.accent}"/><rect x="36" y="18" width="10" height="10" fill="${PALETTE.purple}"/></svg>`,
  geo_rank: `<svg viewBox="0 0 64 36"><rect x="10" y="8" width="8" height="20" fill="${PALETTE.teal}"/><rect x="22" y="12" width="8" height="16" fill="${PALETTE.accent}"/><rect x="34" y="6" width="8" height="22" fill="${PALETTE.blue}"/><rect x="46" y="14" width="8" height="14" fill="${PALETTE.mint}"/></svg>`,
  word_rank: `<svg viewBox="0 0 64 36"><rect x="8" y="8" width="36" height="4" rx="2" fill="${PALETTE.teal}"/><rect x="8" y="16" width="28" height="4" rx="2" fill="${PALETTE.accent}"/><rect x="8" y="24" width="20" height="4" rx="2" fill="${PALETTE.mint}"/></svg>`,
  word_cloud: `<svg viewBox="0 0 64 36"><text x="8" y="14" font-size="8" fill="${PALETTE.teal}" font-weight="700">主题</text><text x="28" y="12" font-size="11" fill="${PALETTE.accent}" font-weight="700">词云</text><text x="14" y="26" font-size="7" fill="${PALETTE.purple}">焦点</text><text x="40" y="28" font-size="9" fill="${PALETTE.blue}">趋势</text></svg>`,
};

function elColor(id, fallback) {
  return elementColors[id] || fallback;
}

function selectChartElement(id, label, currentColor) {
  selectedElementId = id;
  selectedElementLabel = label || id;
  highlightedIndex = Number.isFinite(Number(String(id).split("-").pop())) ? Number(String(id).split("-").pop()) : highlightedIndex;
  if ($("selectedElLabel")) $("selectedElLabel").value = selectedElementLabel;
  if ($("selectedElBadge")) $("selectedElBadge").textContent = `已选：${selectedElementLabel}`;
  if ($("elementColor")) $("elementColor").value = currentColor || elColor(id, $("barColor").value);
  document.querySelectorAll("#mainChart .chart-hit").forEach((node) => {
    node.classList.toggle("is-selected", node.dataset.elId === id);
  });
}

function bindChartInteractions() {
  const svg = $("mainChart");
  if (!svg) return;
  svg.querySelectorAll(".chart-hit").forEach((node) => {
    node.addEventListener("click", (event) => {
      event.stopPropagation();
      const id = node.dataset.elId;
      const label = node.dataset.elLabel || id;
      const fill = node.getAttribute("fill") || $("barColor").value;
      selectChartElement(id, label, fill);
    });
  });
}

const $ = (id) => document.getElementById(id);

function text(value) {
  return value === null || value === undefined ? "" : String(value);
}

function parseCsv(textValue, limit = 30) {
  const rows = [];
  let row = [];
  let cell = "";
  let inQuotes = false;
  const maxRows = !limit || limit === Infinity ? Number.MAX_SAFE_INTEGER : limit;
  const input = String(textValue || "").replace(/^\uFEFF/, "");
  for (let i = 0; i < input.length; i += 1) {
    const ch = input[i];
    const next = input[i + 1];
    if (inQuotes) {
      if (ch === '"' && next === '"') {
        cell += '"';
        i += 1;
      } else if (ch === '"') {
        inQuotes = false;
      } else {
        cell += ch;
      }
      continue;
    }
    if (ch === '"') {
      inQuotes = true;
    } else if (ch === ",") {
      row.push(cell);
      cell = "";
    } else if (ch === "\n" || (ch === "\r" && next === "\n")) {
      row.push(cell);
      cell = "";
      if (row.some((value) => String(value).trim() !== "")) rows.push(row);
      row = [];
      if (ch === "\r") i += 1;
      if (rows.length > maxRows) break;
    } else if (ch !== "\r") {
      cell += ch;
    }
  }
  if (cell || row.length) {
    row.push(cell);
    if (row.some((value) => String(value).trim() !== "")) rows.push(row);
  }
  if (rows.length < 2) return [];
  const headers = rows[0].map((header) => header.trim());
  const body = maxRows === Number.MAX_SAFE_INTEGER ? rows.slice(1) : rows.slice(1, maxRows + 1);
  return body.map((values) => {
    const record = {};
    headers.forEach((header, index) => {
      record[header] = values[index] ?? "";
    });
    return record;
  });
}

function loadFullRows() {
  const csv = ($("csvInput") && $("csvInput").value.trim()) || "";
  if (!csv) return [];
  return parseCsv(csv, Infinity);
}

function toNumber(value) {
  if (value === null || value === undefined || value === "") return null;
  const cleaned = String(value).replace(/,/g, "").trim();
  const num = Number(cleaned);
  return Number.isFinite(num) ? num : null;
}

function aggregateByColumn(rows, xCol, yCol, agg = "mean", topN = 12) {
  const buckets = new Map();
  rows.forEach((row) => {
    const raw = row[xCol];
    if (raw === null || raw === undefined || String(raw).trim() === "") return;
    const key = String(raw).trim().slice(0, 40);
    if (!buckets.has(key)) buckets.set(key, []);
    buckets.get(key).push(toNumber(yCol ? row[yCol] : null));
  });
  const items = [];
  buckets.forEach((values, label) => {
    const nums = values.filter((item) => item !== null);
    let value = 0;
    if (agg === "count" || !yCol) {
      value = values.length;
    } else if (!nums.length) {
      value = 0;
    } else if (agg === "sum") {
      value = nums.reduce((a, b) => a + b, 0);
    } else if (agg === "max") {
      value = Math.max(...nums);
    } else if (agg === "min") {
      value = Math.min(...nums);
    } else {
      value = nums.reduce((a, b) => a + b, 0) / nums.length;
    }
    items.push({ label, value: Math.round(value * 1000) / 1000 });
  });
  items.sort((a, b) => b.value - a.value);
  return items.slice(0, Math.max(3, Math.min(50, topN || 12)));
}

function buildScatterPoints(rows, xCol, yCol, limit = 300) {
  const points = [];
  for (const row of rows) {
    const x = toNumber(row[xCol]);
    const y = toNumber(row[yCol]);
    if (x === null || y === null) continue;
    points.push({
      liked: x,
      comments: y,
      shares: 1,
      title: String(row[xCol]).slice(0, 24),
    });
    if (points.length >= limit) break;
  }
  return points;
}

function buildHistogramBins(rows, yCol, bins = 10) {
  const values = rows.map((row) => toNumber(row[yCol])).filter((item) => item !== null);
  if (values.length < 2) return [];
  const min = Math.min(...values);
  const max = Math.max(...values);
  if (min === max) return [{ label: String(min), value: values.length, mid: min }];
  const width = (max - min) / bins;
  const counts = Array.from({ length: bins }, () => 0);
  values.forEach((value) => {
    let index = Math.floor((value - min) / width);
    if (index >= bins) index = bins - 1;
    counts[index] += 1;
  });
  return counts.map((value, index) => {
    const start = min + index * width;
    const end = start + width;
    return {
      label: `${Math.round(start)}-${Math.round(end)}`,
      value,
      mid: (start + end) / 2,
    };
  });
}

function populateVizColumnSelectors(profile) {
  const columns = (profile && profile.columns) || [];
  const types = (profile && profile.column_types) || {};
  const roles = (profile && profile.column_roles) || {};
  const xSelect = $("vizXColumn");
  const ySelect = $("vizYColumn");
  if (!xSelect || !ySelect) return;

  const options = columns
    .map((column) => {
      const kind = types[column] || "";
      return `<option value="${column}">${column}${kind ? ` · ${kind}` : ""}</option>`;
    })
    .join("");
  xSelect.innerHTML = options || `<option value="">暂无列</option>`;
  ySelect.innerHTML = `<option value="">（不选则按计数）</option>${options}`;

  const preferX =
    (roles.location && roles.location[0]) ||
    (roles.category && roles.category[0]) ||
    (roles.time && roles.time[0]) ||
    columns.find((column) => /author|source_type|ip_location|name|title/i.test(column)) ||
    columns[0] ||
    "";
  const preferY =
    (roles.metric && roles.metric[0]) ||
    columns.find((column) => /liked|comment|repost|attitude|count|char_count/i.test(column)) ||
    "";
  if (preferX) xSelect.value = preferX;
  if (preferY) ySelect.value = preferY;

  const kind = $("vizCustomKind");
  if (kind && !customPlotSpec) {
    if (roles.time && roles.time.length && preferY) kind.value = "line";
    else if (preferY) kind.value = "bar";
    else kind.value = "bar";
  }
}

function updateVizMappingLabels(spec) {
  if ($("vizMapX")) $("vizMapX").textContent = `横轴 X · ${spec.xCol || "—"}`;
  if ($("vizMapY")) $("vizMapY").textContent = `纵轴 Y · ${spec.yCol || "计数"}`;
  if ($("vizMapAgg")) $("vizMapAgg").textContent = `聚合 · ${spec.kind === "scatter" || spec.kind === "histogram" ? "原始值" : spec.agg}`;
}

function drawFromCustomSpec(spec) {
  if (!spec) return emptyChart("请先选择列并点击「绘制图表」");
  const rows = loadFullRows();
  if (!rows.length) return emptyChart("当前没有可绘制的全表数据，请先采集或导入 CSV");

  const topN = Number(spec.topN) || 12;
  const xLabel = spec.xCol || "X";
  const yLabel = spec.yCol ? `${spec.yCol}（${spec.agg}）` : `计数（${spec.agg || "count"}）`;
  const titleBase = `${xLabel} × ${yLabel}`;
  updateVizMappingLabels(spec);
  const axis = { xLabel, yLabel };

  if (spec.kind === "scatter") {
    if (!spec.yCol) return emptyChart("散点图需要同时选择 X、Y 两个数值列");
    const points = buildScatterPoints(rows, spec.xCol, spec.yCol);
    setChartMeta(
      { chart: "自选散点图", chapter: "自选列", family: "自定义", best_for: titleBase },
      `全表 ${rows.length} 行 · ${titleBase}`
    );
    return drawScatterOrBubble(points, false, titleBase, { xLabel: spec.xCol, yLabel: spec.yCol });
  }

  if (spec.kind === "histogram") {
    const field = spec.yCol || spec.xCol;
    const bins = buildHistogramBins(rows, field);
    setChartMeta(
      { chart: "自选直方图", chapter: "自选列", family: "自定义", best_for: field },
      `全表 ${rows.length} 行 · ${field}`
    );
    return drawVerticalBars(bins, `${field} 分布`, { xLabel: field, yLabel: "频数" });
  }

  const items = aggregateByColumn(rows, spec.xCol, spec.yCol, spec.agg, topN);
  if (!items.length) return emptyChart("按所选列聚合后没有可用结果，请换一列再试");

  const meta = {
    chart: `自选${({ bar: "柱状图", hbar: "条形图", lollipop: "棒棒糖图", line: "折线图", area: "面积图", pie: "饼图", donut: "环图" })[spec.kind] || "图"}`,
    chapter: "自选列",
    family: "自定义",
    best_for: `${titleBase} · ${spec.agg}`,
  };
  setChartMeta(meta, `全表 ${rows.length} 行 · TOP ${items.length}`);

  if (spec.kind === "hbar") {
    return drawHorizontalBars(items, titleBase, { xLabel: yLabel, yLabel: xLabel });
  }
  if (spec.kind === "lollipop") {
    return drawLollipop(items, titleBase, { xLabel: yLabel, yLabel: xLabel });
  }
  if (spec.kind === "line" || spec.kind === "area") {
    const timeline = items
      .slice()
      .reverse()
      .map((item) => ({ date: item.label, value: item.value }));
    return drawTimeline(timeline, spec.kind === "area", { ...axis, title: titleBase });
  }
  if (spec.kind === "pie") return drawDonut(items.slice(0, 8), true);
  if (spec.kind === "donut") return drawDonut(items.slice(0, 8), false);
  return drawVerticalBars(items, titleBase, axis);
}

function runCustomPlot() {
  if (!currentProfile) {
    showToast("请先载入数据并完成分析", true);
    return;
  }
  const xCol = $("vizXColumn") && $("vizXColumn").value;
  if (!xCol) {
    showToast("请选择 X / 类别列", true);
    return;
  }
  customPlotSpec = {
    xCol,
    yCol: ($("vizYColumn") && $("vizYColumn").value) || "",
    agg: ($("vizAgg") && $("vizAgg").value) || "mean",
    topN: Number($("vizTopN") && $("vizTopN").value) || 12,
    kind: ($("vizCustomKind") && $("vizCustomKind").value) || "bar",
  };
  selectedChartId = "custom";
  selectedElementId = null;
  if ($("chartTypeSelect")) $("chartTypeSelect").value = "custom";
  drawSelectedChart();
  showToast("已按所选列绘制全表图表");
}

function downloadMainChart(format = "png") {
  const svg = $("mainChart");
  if (!svg) {
    showToast("没有可下载的图表", true);
    return;
  }
  const stamp = new Date().toISOString().slice(0, 19).replace(/[:T]/g, "-");
  const filename = `datashine-chart-${stamp}.${format === "svg" ? "svg" : "png"}`;
  let source = new XMLSerializer().serializeToString(svg);
  if (!source.includes("xmlns=")) {
    source = source.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"');
  }
  // Ensure white background for downloads
  if (!/rect[^>]*fill=["']#fff/.test(source)) {
    source = source.replace(
      /<svg([^>]*)>/,
      '<svg$1><rect width="100%" height="100%" fill="#ffffff"/>'
    );
  }

  if (format === "svg") {
    const blob = new Blob([source], { type: "image/svg+xml;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = filename;
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    URL.revokeObjectURL(url);
    showToast("SVG 已开始下载");
    return;
  }

  const blob = new Blob([source], { type: "image/svg+xml;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const image = new Image();
  image.onload = () => {
    const canvas = document.createElement("canvas");
    canvas.width = 1720;
    canvas.height = 1120;
    const ctx = canvas.getContext("2d");
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.drawImage(image, 0, 0, canvas.width, canvas.height);
    canvas.toBlob((pngBlob) => {
      if (!pngBlob) {
        showToast("PNG 导出失败，请改下 SVG", true);
        URL.revokeObjectURL(url);
        return;
      }
      const pngUrl = URL.createObjectURL(pngBlob);
      const anchor = document.createElement("a");
      anchor.href = pngUrl;
      anchor.download = filename;
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      URL.revokeObjectURL(pngUrl);
      URL.revokeObjectURL(url);
      showToast("PNG 已开始下载");
    }, "image/png");
  };
  image.onerror = () => {
    URL.revokeObjectURL(url);
    showToast("图表导出失败，请重试", true);
  };
  image.src = url;
}

function pickField(row, key, fallbacks = []) {
  if (row[key] !== undefined && row[key] !== null && String(row[key]).trim() !== "") {
    return row[key];
  }
  for (const name of fallbacks) {
    if (row[name] !== undefined && row[name] !== null && String(row[name]).trim() !== "") {
      return row[name];
    }
  }
  return "";
}

function buildIngestDisplayRows(records) {
  const sample = records[0] || {};
  const isCommentSheet = Boolean(sample.comment_content || sample.comment_id);

  if (isCommentSheet) {
    return {
      mode: "comment",
      columns: COMMENT_PREVIEW_SPEC.map((item) => item.label),
      rows: records.map((row) => {
        const fullPost = text(row.content);
        const values = COMMENT_PREVIEW_SPEC.map((item) => {
          if (item.key === "post_snippet") {
            return fullPost ? `${fullPost.slice(0, 18)}${fullPost.length > 18 ? "…" : ""}` : text(row.platform_post_id);
          }
          return text(pickField(row, item.key, item.fallbacks));
        });
        const titles = COMMENT_PREVIEW_SPEC.map((item) => {
          if (item.key === "post_snippet") return fullPost || text(row.platform_post_id);
          return text(pickField(row, item.key, item.fallbacks));
        });
        return { values, titles };
      }),
    };
  }

  const allColumns = Object.keys(sample);
  const shown = PREVIEW_COLUMNS.filter((col) => allColumns.includes(col));
  const columns = shown.length ? shown : allColumns.slice(0, 8);
  return {
    mode: "general",
    columns,
    rows: records.map((row) => ({
      values: columns.map((column) => text(row[column])),
      titles: columns.map((column) => text(row[column])),
    })),
  };
}

function renderIngestTable(csvText) {
  const box = $("ingestTable");
  const meta = $("ingestMeta");
  if (!csvText || !String(csvText).trim() || String(csvText).includes("正在载入")) {
    box.innerHTML = "<p class='empty'>暂无表格数据，请载入样例或导入 CSV。</p>";
    meta.textContent = "等待载入";
    return;
  }
  const records = parseCsv(csvText, 40);
  if (!records.length) {
    box.innerHTML = "<p class='empty'>CSV 解析失败，请检查文件格式。</p>";
    meta.textContent = "解析失败";
    return;
  }
  const display = buildIngestDisplayRows(records);
  const totalGuess = Math.max(0, String(csvText).split(/\r?\n/).filter((line) => line.trim()).length - 1);
  meta.textContent =
    display.mode === "comment"
      ? `预览 ${display.rows.length}/${totalGuess} 条评论`
      : `预览 ${display.rows.length}/${totalGuess} 行 · ${display.columns.length} 列`;
  meta.title =
    display.mode === "comment"
      ? `每行 1 条评论 · 预览 ${display.rows.length} 行（全表约 ${totalGuess} 条，原帖字段重复属正常）`
      : `预览 ${display.rows.length} 行 · ${display.columns.length} 列（全表约 ${totalGuess} 行）`;

  const head = display.columns.map((column) => `<th>${column}</th>`).join("");
  const body = display.rows
    .map(
      (row) =>
        `<tr>${row.values
          .map((value, index) => `<td title="${row.titles[index]}">${value}</td>`)
          .join("")}</tr>`
    )
    .join("");
  box.innerHTML = `<table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>`;
}

function setCsvText(csvText, refreshTable = true) {
  $("csvInput").value = csvText;
  if (refreshTable) renderIngestTable(csvText);
  const zone = $("dropZone");
  if (zone) zone.classList.toggle("is-empty", !String(csvText || "").trim());
}

function csvEscape(value) {
  const text = String(value ?? "");
  if (/[",\n\r]/.test(text)) return `"${text.replace(/"/g, '""')}"`;
  return text;
}

function rowsToCsv(headers, rows) {
  return [headers, ...rows].map((row) => row.map(csvEscape).join(",")).join("\n");
}

function publicFetchToCsv(result) {
  const url = result.url || "";
  const title = result.title || "网页采集";
  const now = new Date().toISOString();
  const headers = ["row_id", "source_url", "page_title", "content", "char_count", "source_type", "crawled_at"];
  const rows = [];
  const push = (content, sourceType) => {
    const text = String(content || "").trim();
    if (!text) return;
    rows.push([rows.length + 1, url, title, text, text.length, sourceType, now]);
  };
  if (result.description) push(result.description, "description");
  String(result.text || "")
    .split(/\n+/)
    .forEach((part) => {
      if (part.trim().length >= 4) push(part.trim(), "paragraph");
    });
  (result.links || []).slice(0, 60).forEach((link) => {
    push([link.text, link.url].filter(Boolean).join(" · "), "link");
  });
  if (!rows.length) push(title || url || "empty_page", "page");
  return rowsToCsv(headers, rows);
}

function weiboPostsToCsv(posts, targetUrl = "") {
  const headers = [
    "id",
    "author_name",
    "created_at",
    "content",
    "text",
    "reposts_count",
    "comments_count",
    "liked_count",
    "attitudes_count",
    "source_url",
  ];
  const rows = (posts || []).map((post, index) => [
    post.id || index + 1,
    post.author || "",
    post.created_at || "",
    post.text || "",
    post.text || "",
    post.reposts_count ?? 0,
    post.comments_count ?? 0,
    post.attitudes_count ?? 0,
    post.attitudes_count ?? 0,
    targetUrl,
  ]);
  return rowsToCsv(headers, rows);
}

async function ingestAndAnalyze(csvText, datasetName, message) {
  if (!csvText || !String(csvText).trim()) {
    throw new Error("没有可接入的表格数据");
  }
  $("datasetName").value = datasetName || "采集数据集";
  setCsvText(csvText);
  await runAnalysis();
  updateWorkflowProgress(3);
  showToast(message || "采集数据已接入并完成分析");
  const overview = document.getElementById("overview");
  if (overview) overview.scrollIntoView({ behavior: "smooth", block: "start" });
}

function setCrawlLog(text) {
  const el = $("crawlLog");
  if (!el) return;
  el.textContent = text;
  el.scrollTop = el.scrollHeight;
}

function appendCrawlLog(line) {
  const el = $("crawlLog");
  if (!el) return;
  const current = el.textContent.trim();
  el.textContent = current ? `${current}\n${line}` : line;
  el.scrollTop = el.scrollHeight;
}

function downloadTextFile(filename, text) {
  const blob = new Blob(["\ufeff" + text], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}

function rememberCrawlBundle(bundle, autoDownload = false) {
  lastCrawlBundle = bundle;
  const ready = Boolean(bundle && bundle.csv);
  if ($("downloadCrawlCsv")) $("downloadCrawlCsv").disabled = !ready;
  if ($("useCrawlResult")) $("useCrawlResult").disabled = !ready;
  if (autoDownload && ready) {
    const stamp = new Date().toISOString().slice(0, 19).replace(/[:T]/g, "-");
    const prefix = bundle.type === "weibo" ? "weibo" : "web";
    const filename = `${prefix}-crawl-${stamp}.csv`;
    downloadTextFile(filename, bundle.csv);
    appendCrawlLog(`已自动下载表格：${filename}`);
  }
}

function startCrawlProgress(lines) {
  const ticks = Array.isArray(lines) ? lines.slice() : [];
  let index = 0;
  setCrawlLog(ticks[0] || "采集进行中…");
  const timer = setInterval(() => {
    index += 1;
    if (index >= ticks.length) {
      appendCrawlLog("仍在处理，请稍候…");
      return;
    }
    appendCrawlLog(ticks[index]);
  }, 2800);
  return () => clearInterval(timer);
}

function showToast(message, isError = false) {
  // ATLAS v2：Toast 堆叠队列（签名不变，100+ 调用处零改动）
  const stack = $("toastStack");
  if (!stack) return;
  const item = document.createElement("div");
  item.className = `toast-item${isError ? " error" : ""}`;
  const dot = document.createElement("i");
  const text = document.createElement("span");
  text.textContent = String(message);
  item.append(dot, text);
  stack.appendChild(item);
  while (stack.children.length > 4) stack.firstElementChild.remove();
  setTimeout(() => {
    item.classList.add("leaving");
    setTimeout(() => item.remove(), 220);
  }, 3600);
}

async function getJson(url, options = {}) {
  const { timeoutMs, ...fetchOptions } = options;
  const controller = typeof timeoutMs === "number" ? new AbortController() : null;
  const timer = controller ? setTimeout(() => controller.abort(), timeoutMs) : null;
  try {
    const response = await fetch(url, {
      headers: { "Content-Type": "application/json" },
      ...(controller ? { signal: controller.signal } : {}),
      ...fetchOptions,
    });
    if (!response.ok) {
      const body = await response.text();
      let message = body || `请求失败 (${response.status})`;
      try {
        const parsed = JSON.parse(body);
        if (parsed && parsed.detail) {
          message = typeof parsed.detail === "string" ? parsed.detail : JSON.stringify(parsed.detail);
        }
      } catch (_error) {
        // keep raw body
      }
      throw new Error(message);
    }
    return response.json();
  } catch (error) {
    if (error && error.name === "AbortError") {
      throw new Error("请求超时，请稍后重试或缩小采集条数");
    }
    throw error;
  } finally {
    if (timer) clearTimeout(timer);
  }
}

function numericColumns(profile) {
  return Object.entries(profile.column_types)
    .filter(([, type]) => type === "numeric")
    .map(([name]) => name);
}

function renderQuality(profile) {
  const items = [
    `缺失单元格：${profile.quality.missing_cells}`,
    `重复行：${profile.quality.duplicate_rows}`,
    ...profile.quality.recommendations,
  ];
  $("qualityList").innerHTML = items.map((item) => `<li>${item}</li>`).join("");
}

function renderRoles(profile) {
  const labels = {
    time: "时间字段",
    metric: "数值指标",
    category: "类别字段",
    text: "文本字段",
    location: "地域字段",
    gender: "性别字段",
  };
  $("roleGrid").innerHTML = Object.entries(labels)
    .map(([key, label]) => {
      const values = profile.column_roles[key] || [];
      return `<div><strong>${label}</strong><small>${values.length ? values.slice(0, 5).join(" / ") : "未检测到"}</small></div>`;
    })
    .join("");
}

const METHOD_LIBRARY_FALLBACK = [
  { name: "描述性统计", source: "datashine + pandas.describe", use_case: "快速理解中心趋势、离散程度、缺失、重复、异常和字段分布。" },
  { name: "相关性分析", source: "pandas.DataFrame.corr", use_case: "判断两个或多个数值指标之间是否同步变化。" },
  { name: "假设检验", source: "datashine + SciPy stats", use_case: "把业务问题写成原假设/备择假设，检验差异是否显著。" },
  { name: "方差分析", source: "datashine + SciPy stats", use_case: "比较多个地区、渠道、性别或用户组之间的均值差异。" },
  { name: "回归分析", source: "datashine + scikit-learn", use_case: "解释点赞、评论、转发、收入等连续指标受哪些因素影响。" },
  { name: "分类建模", source: "scikit-learn supervised learning", use_case: "预测高互动、正负面、是否转化、是否异常等离散标签。" },
  { name: "聚类分析", source: "datashine + scikit-learn clustering", use_case: "将用户、帖子、城市或商品按相似模式自动分群。" },
  { name: "主成分分析", source: "datashine + scikit-learn PCA", use_case: "多指标降维，构建综合热度、风险或价值评分。" },
  { name: "文本特征分析", source: "scikit-learn TF-IDF", use_case: "从评论、标题、摘要等文本中抽取关键词、主题和文本向量。" },
  { name: "时间序列分析", source: "pandas time series", use_case: "观察热度、访问量、转化等指标随时间变化。" },
  { name: "异常检测", source: "scikit-learn outlier detection", use_case: "发现异常峰值、刷量嫌疑、极端互动帖子或异常用户行为。" },
  { name: "非参数统计", source: "datashine + SciPy stats", use_case: "样本较小、分布偏态或不满足正态假设时做稳健推断。" },
  { name: "卡方检验", source: "datashine + SciPy chi2", use_case: "检验分类变量关联，如属地与情感标签、渠道与转化是否独立。" },
  { name: "置信区间估计", source: "datashine + SciPy stats", use_case: "为均值、比例等指标给出区间估计，量化抽样不确定性。" },
  { name: "A/B 检验", source: "datashine experiment design", use_case: "比较两组内容、文案或投放策略的互动与转化差异是否显著。" },
  { name: "情感分析", source: "规则词典 + 文本打分", use_case: "对评论、帖子做正负向与中性倾向判定，追踪舆情走势。" },
  { name: "主题模型", source: "LDA / NMF", use_case: "从海量评论中自动发现议题簇，支撑议题拆解与内容运营。" },
  { name: "关联规则挖掘", source: "Apriori / FP-Growth", use_case: "发现共现模式，如高频词组合、属性组合与高互动标签。" },
  { name: "特征工程", source: "pandas + scikit-learn", use_case: "构造互动比、时段、文本长度等衍生变量，提升后续建模效果。" },
  { name: "生存分析", source: "lifelines / Kaplan-Meier", use_case: "分析话题热度衰减、用户留存或内容生命周期曲线。" },
  { name: "因果推断", source: "匹配 / 双重差分", use_case: "在观测数据中估计干预对互动或口碑的因果效应。" },
  { name: "面板数据分析", source: "statsmodels panel", use_case: "同时利用截面与时间维度，解释多主体随时间变化的指标。" },
  { name: "贝叶斯推断", source: "PyMC / conjugate priors", use_case: "小样本或先验信息可用时，更新转化率、好评率等后验分布。" },
  { name: "网络分析", source: "NetworkX graph metrics", use_case: "分析转发链、用户提及关系与关键意见领袖节点。" },
];

function mergeMethodLibrary(methods) {
  const byName = new Map();
  [...(methods || []), ...METHOD_LIBRARY_FALLBACK].forEach((item) => {
    if (item && item.name && !byName.has(item.name)) byName.set(item.name, item);
  });
  return Array.from(byName.values());
}

function renderMethodLibrary(methods) {
  const countEl = $("methodCount");
  const list = mergeMethodLibrary(methods);
  if (!list.length) {
    if (countEl) countEl.textContent = "暂无方法";
    $("methodGrid").innerHTML = "<article class='method-card'><strong>暂无方法</strong><small>运行分析后加载方法库</small></article>";
    return;
  }
  if (countEl) countEl.textContent = `共 ${list.length} 种方法`;
  $("methodGrid").innerHTML = list
    .map((item, index) => {
      const no = String(index + 1).padStart(2, "0");
      return `<article class="method-card">
        <span class="method-card-no">${no}</span>
        <strong>${item.name}</strong>
        <em>${item.source}</em>
        <small>${item.use_case}</small>
      </article>`;
    })
    .join("");
}

function renderSmartMethods(profile) {
  const methods = profile.smart_recommendations || [];
  if ($("recommendConfidence")) {
    $("recommendConfidence").textContent = methods.length
      ? `置信度 ${methods[0].priority === "A" ? "高" : methods[0].priority === "B" ? "中" : "探索"}`
      : "置信度 —";
  }
  if (!methods.length) {
    $("smartMethods").innerHTML = "";
    $("methodDetail").className = "method-detail empty-state";
    $("methodDetail").textContent = "当前数据尚未匹配到推荐方法，可调整字段后重试。";
    return;
  }
  $("smartMethods").innerHTML = methods
    .map((item, index) => {
      const grade = String(item.priority || "C").toUpperCase();
      return `<button type="button" class="method-tab ${index === 0 ? "active" : ""}" data-method-index="${index}">
        <span class="method-grade grade-${grade}">${grade}</span>
        <span class="method-tab-name">${item.method}</span>
      </button>`;
    })
    .join("");
  $("smartMethods").querySelectorAll("button").forEach((button) => {
    button.addEventListener("click", () => {
      $("smartMethods").querySelectorAll("button").forEach((node) => node.classList.remove("active"));
      button.classList.add("active");
      renderMethodDetail(methods[Number(button.dataset.methodIndex)]);
    });
  });
  renderMethodDetail(methods[0]);
}

function renderMethodDetail(item) {
  const box = $("methodDetail");
  if (!item) {
    box.className = "method-detail empty-state";
    box.textContent = "运行分析后，这里会给出推荐方法与步骤。";
    return;
  }
  const grade = String(item.priority || "C").toUpperCase();
  const stepRows = item.steps
    .map(
      (step, index) => `
      <tr>
        <td class="step-no"><span>${index + 1}</span></td>
        <td class="step-text">${step}</td>
      </tr>`
    )
    .join("");
  box.className = "method-detail";
  box.innerHTML = `
    <div class="method-hero">
      <div class="method-hero-copy">
        <span class="method-grade grade-${grade} large">优先级 ${grade}</span>
        <h3>${item.method}</h3>
        <p>基于当前数据集字段结构生成的分析路径</p>
      </div>
      <button type="button" class="primary apply-btn" id="applyMethod">应用该方法</button>
    </div>
    <div class="method-grid-info">
      <article class="method-info-card question">
        <small>分析目标</small>
        <strong>${item.question}</strong>
      </article>
      <article class="method-info-card evidence">
        <small>推荐依据</small>
        <strong>${item.evidence}</strong>
      </article>
    </div>
    <div class="method-steps-wrap">
      <div class="method-steps-head">
        <h4>执行步骤</h4>
        <span>共 ${item.steps.length} 步</span>
      </div>
      <div class="table-wrap method-steps-table">
        <table>
          <thead>
            <tr><th style="width:72px">步骤</th><th>操作说明</th></tr>
          </thead>
          <tbody>${stepRows}</tbody>
        </table>
      </div>
    </div>
  `;
  $("applyMethod").addEventListener("click", () => {
    const prefer = {
      "舆情文本分析": "word_rank",
      "时序传播趋势分析": "area",
      "互动影响因素分析": "scatter",
      "地域分布分析": "geo_rank",
      "群体差异检验": "grouped_bar",
      "列联与结构分析": "donut",
      "PCA 综合评分": "heatmap",
      "文本聚类": "word_rank",
    };
    if (prefer[item.method]) selectedChartId = prefer[item.method];
    document.getElementById("visuals").scrollIntoView({ behavior: "smooth", block: "start" });
    drawSelectedChart();
    showToast(`已切换可视化：${item.method}`);
  });
}

function chartIdFromName(chartName) {
  const map = {
    折线图: "line",
    面积图: "area",
    分组柱状图: "grouped_bar",
    条形排行图: "rank_bar",
    棒棒糖图: "lollipop",
    散点图: "scatter",
    气泡图: "bubble",
    直方图: "histogram",
    箱线图: "boxplot",
    相关性热力图: "heatmap",
    词频排行图: "word_rank",
    词云图: "word_cloud",
    地域分布图: "geo_rank",
    环图: "donut",
    饼图: "pie",
    雷达图: "radar",
  };
  return map[chartName] || null;
}

function renderRecommendations(recommendations) {
  if (!recommendations || !recommendations.length) {
    $("chartRecommendations").innerHTML =
      "<div><strong>暂无图表推荐</strong><small>需要更多数值或类别字段</small></div>";
    return;
  }
  $("chartRecommendations").innerHTML = recommendations
    .slice(0, 6)
    .map((item) => {
      const chartId = chartIdFromName(item.chart);
      return `<button type="button" class="recommend-card" data-chart-id="${chartId || ""}">
        <strong>${item.chart} · ${item.priority}</strong>
        <small>${item.fields}<br>${item.reason}</small>
      </button>`;
    })
    .join("");
  $("chartRecommendations").querySelectorAll("button[data-chart-id]").forEach((button) => {
    button.addEventListener("click", () => {
      if (!button.dataset.chartId) return;
      selectedChartId = button.dataset.chartId;
      drawSelectedChart();
      document.getElementById("visuals").scrollIntoView({ behavior: "smooth", block: "start" });
      showToast(`已切换到：${button.querySelector("strong").textContent}`);
    });
  });
}

function renderCaseSpotlight(profile) {
  const series = profile.chart_series || {};
  const datasetName = ($("datasetName") && $("datasetName").value.trim()) || CASE_NAME;
  const posts = series.unique_posts || profile.shape.rows;
  const topTerm = (series.top_terms && series.top_terms[0] && series.top_terms[0].term) || "—";
  const topLoc = (series.locations && series.locations[0] && series.locations[0].label) || "—";
  const rows = profile.shape.rows || 0;
  const cols = profile.shape.columns || 0;
  const missing = profile.quality.missing_cells || 0;
  const cells = Math.max(rows * cols, 1);
  const missingPct = Math.round((missing / cells) * 1000) / 10;
  const health = Math.max(0, Math.min(100, Math.round(100 - missingPct * 1.2)));
  const completeness = Math.max(0, Math.min(100, Math.round(100 - missingPct)));
  const termBoost = series.top_terms && series.top_terms.length ? 18 : 0;
  const locBoost = series.locations && series.locations.length ? 16 : 0;
  const postRatio = Math.min(Number(posts) / Math.max(rows, 1), 1);
  const richness = Math.max(
    0,
    Math.min(100, Math.round(postRatio * 36 + Math.min(cols / 32, 1) * 30 + termBoost + locBoost))
  );

  $("caseTitle").textContent = datasetName;
  $("caseSummary").textContent =
    `共 ${rows} 行、${cols} 列。高频词「${topTerm}」，主要属地「${topLoc}」，去重实体约 ${posts} 条。`;
  $("caseMeta").innerHTML = [
    `字段 ${cols} 列`,
    `实体约 ${posts} 条`,
    domainLabel(profile.dataset_domain),
    `缺失 ${missing}`,
  ]
    .map((item) => `<span>${item}</span>`)
    .join("");

  if ($("navDatasetName")) $("navDatasetName").textContent = datasetName;
  if ($("megaRowCount")) ui2_animateNumber($("megaRowCount"), rows, formatNumber);
  if ($("missingRate")) $("missingRate").textContent = `${missingPct}%`;
  setScoreRing("healthRing", "healthScore", health);
  setScoreRing("completeRing", "completeScore", completeness);
  setScoreRing("richRing", "richScore", richness);
  if ($("dataUpdatedAt")) {
    $("dataUpdatedAt").textContent = `更新于 ${new Date().toLocaleString("zh-CN", { hour12: false })}`;
  }
  updatePipeline(["import", "quality", "method"]);
  updateWorkflowProgress(3);
}

function formatNumber(value) {
  return Number(value || 0).toLocaleString("zh-CN");
}

function setScoreRing(ringId, labelId, score) {
  const value = Math.max(0, Math.min(100, Number(score) || 0));
  if ($(labelId)) $(labelId).textContent = `${value}%`;
  if ($(ringId)) {
    const circ = 2 * Math.PI * 40;
    $(ringId).style.strokeDasharray = String(circ);
    $(ringId).style.strokeDashoffset = String(circ * (1 - value / 100));
  }
}

function updatePipeline(activeKeys) {
  const strip = $("pipelineStrip");
  if (!strip) return;
  const keys = activeKeys || [];
  const last = keys[keys.length - 1];
  strip.querySelectorAll(".pipe-step").forEach((node) => {
    const key = node.dataset.pipe;
    const idx = keys.indexOf(key);
    node.classList.toggle("done", idx >= 0 && key !== last);
    node.classList.toggle("active", key === last);
  });
}

function updateWorkflowProgress(step) {
  const total = 7;
  const current = Math.max(0, Math.min(total, step));
  const pct = Math.round((current / total) * 100);
  if ($("workflowProgressBar")) $("workflowProgressBar").style.width = `${Math.max(8, pct)}%`;
  if ($("workflowProgressText")) $("workflowProgressText").textContent = `进度 ${current} / ${total}`;
  const stages = [
    "等待数据采集",
    "数据采集中",
    "总览已刷新",
    "接入与画像完成",
    "推荐与报告",
    "可视化探索",
    "方法沉淀",
    "全流程就绪",
  ];
  if ($("workflowStage")) $("workflowStage").textContent = stages[current] || stages[0];
  document.querySelectorAll("#sideNav a").forEach((link) => {
    const s = Number(link.dataset.step || 0);
    link.classList.toggle("done", s > 0 && s < current);
  });
}

function renderInsights(profile) {
  const series = profile.chart_series || {};
  const terms = series.top_terms || profile.top_terms || [];
  const locations = series.locations || [];
  const means = series.metric_means || {};

  $("termChips").innerHTML = terms.length
    ? terms
        .slice(0, 8)
        .map((item, index) => `<span class="chip${index < 2 ? " rank" : ""}">${item.term} · ${item.count}</span>`)
        .join("")
    : '<span class="chip">暂无关键词</span>';

  $("locationChips").innerHTML = locations.length
    ? locations
        .slice(0, 6)
        .map((item, index) => {
          const max = locations[0].value || 1;
          const pct = Math.max(8, Math.round((item.value / max) * 100));
          return `<span class="chip loc-bar" style="background:linear-gradient(90deg,rgba(0,139,130,0.16) ${pct}%,transparent ${pct}%)">${index + 1}. ${item.label}<em>${item.value}</em></span>`;
        })
        .join("")
    : '<span class="empty-hint">运行分析后显示属地分布</span>';

  const preferred = ["liked_count", "comment_count", "share_count", "comment_like_count"];
  const entries = preferred
    .filter((key) => means[key] !== undefined)
    .concat(Object.keys(means).filter((key) => !preferred.includes(key)))
    .slice(0, 3)
    .map((key) => [key, means[key]]);

  $("metricMeans").innerHTML = entries.length
    ? entries
        .map(([key, value]) => {
          const label = key.replace(/_count$/i, "").replace(/_/g, " ");
          return `<div><span>${label}</span><strong>${Number(value).toLocaleString("zh-CN")}</strong></div>`;
        })
        .join("")
    : "<div><span>暂无</span><strong>—</strong></div>";
}

function updatePointSelector(profile) {
  const selector = $("pointSelector");
  if (!selector) return;
  const series = (profile && profile.chart_series) || {};
  const options = [];
  (series.locations || []).slice(0, 12).forEach((item, index) => {
    options.push({
      value: String(index),
      label: `属地 · ${text(item.label)} (${item.value})`,
      elId: `bar-${index}`,
      elLabel: text(item.label),
    });
  });
  (series.top_terms || []).slice(0, 10).forEach((item, index) => {
    options.push({
      value: String(1000 + index),
      label: `词频 · ${text(item.term || item.label)} (${item.count || item.value || 0})`,
      elId: `hbar-${index}`,
      elLabel: text(item.term || item.label),
    });
  });
  (series.time_series || []).slice(0, 10).forEach((item, index) => {
    options.push({
      value: String(2000 + index),
      label: `日期 · ${text(item.date)} (${item.value})`,
      elId: `day-${index}`,
      elLabel: text(item.date),
    });
  });
  (series.gender_share || []).forEach((item, index) => {
    options.push({
      value: String(3000 + index),
      label: `结构 · ${text(item.label)} (${item.value})`,
      elId: `slice-${index}`,
      elLabel: text(item.label),
    });
  });
  if (!options.length) {
    selector.innerHTML = "<option value=''>暂无全量聚合类别</option>";
    selector.dataset.mode = "empty";
    return;
  }
  selector.dataset.mode = "aggregate";
  selector.innerHTML = options
    .map(
      (item) =>
        `<option value="${item.value}" data-el-id="${item.elId}" data-el-label="${item.elLabel}">${item.label}</option>`
    )
    .join("");
}

function getChartCatalog(profile) {
  const fromApi = profile && profile.chart_series && profile.chart_series.chart_catalog;
  return fromApi && fromApi.length ? fromApi : DEFAULT_CHART_CATALOG;
}

function findChartMeta(chartId, profile) {
  return getChartCatalog(profile).find((item) => item.id === chartId) || DEFAULT_CHART_CATALOG.find((item) => item.id === chartId);
}

function updateVizScope(profile) {
  const series = profile.chart_series || {};
  const rows = series.source_rows || profile.shape.rows;
  const posts = series.unique_posts || "—";
  if ($("vizScopePill")) {
    $("vizScopePill").textContent = `全量 ${rows} 行`;
    $("vizScopePill").title = `全表 ${rows} 行 · ${posts} 原帖线索 · 可自选任意列作图`;
  }
  if ($("vizScopeNote")) {
    $("vizScopeNote").textContent =
      `自选任意列基于全表 ${rows} 行作图，并支持下载 PNG / SVG`;
  }
}

function populateChartTypeSelect(profile) {
  const select = $("chartTypeSelect");
  if (!select) return;
  const catalog = [
    { id: "custom", chart: "自选列图表", family: "自定义", chapter: "自选列", best_for: "按你选择的 X/Y 列与聚合方式绘制。" },
    ...getChartCatalog(profile),
  ];
  const groups = {};
  catalog.forEach((item) => {
    const key = `${item.chapter || ""} · ${item.family || "其他"}`;
    if (!groups[key]) groups[key] = [];
    groups[key].push(item);
  });
  select.innerHTML = Object.entries(groups)
    .map(
      ([group, items]) =>
        `<optgroup label="${group}">${items
          .map((item) => `<option value="${item.id}" ${item.id === selectedChartId ? "selected" : ""}>${item.chart}</option>`)
          .join("")}</optgroup>`
    )
    .join("");

  $("chartQuickList").innerHTML = catalog
    .map((item) => {
      const thumb = CHART_THUMBS[item.id] || CHART_THUMBS.rank_bar;
      return `<button type="button" class="chart-thumb ${item.id === selectedChartId ? "active" : ""}" data-chart-id="${item.id}" title="${item.best_for || item.chart}">
        ${thumb}
        <span>${item.chart}</span>
      </button>`;
    })
    .join("");
  $("chartQuickList").querySelectorAll("button").forEach((button) => {
    button.addEventListener("click", () => {
      selectedChartId = button.dataset.chartId;
      select.value = selectedChartId;
      selectedElementId = null;
      if (selectedChartId === "custom") runCustomPlot();
      else drawSelectedChart();
    });
  });
}

function setChartMeta(meta, caption) {
  if (!meta) return;
  $("chartTypeName").textContent = meta.chart;
  $("chartTypeChapter").textContent = `${meta.chapter || ""} · ${meta.family || ""}`;
  $("chartTypeDesc").textContent = meta.best_for || "";
  $("mainChartTitle").textContent = meta.chart;
  $("mainChartCaption").textContent = `${caption || meta.best_for || ""} · 点击点/块可选中改色`;
  $("chartQuickList").querySelectorAll("button").forEach((button) => {
    button.classList.toggle("active", button.dataset.chartId === selectedChartId);
  });
}

function emptyChart(message) {
  $("mainChart").innerHTML = `<text x="36" y="48" fill="${CHART_MUTED}" font-size="18">${message}</text>
    <text x="36" y="82" fill="${CHART_MUTED}" font-size="15">可切换到「词频 / 时序 / 直方图 / 散点」等当前数据支持的图表</text>`;
}

function chartHasData(chartId, series, profile) {
  const available = (series && series.available_charts) || [];
  if (available.length) return available.includes(chartId);
  switch (chartId) {
    case "rank_bar":
    case "geo_rank":
    case "lollipop":
    case "pie":
      return (series.locations || []).length > 0;
    case "donut":
      return (series.gender_share || []).length > 0 || (series.locations || []).length > 0;
    case "grouped_bar":
      return (series.grouped_bars || []).length > 0;
    case "word_rank":
    case "word_cloud":
      return (series.top_terms || []).length > 0;
    case "line":
    case "area":
      return (series.time_series || []).length >= 2;
    case "scatter":
    case "bubble":
      return (series.engagement_posts || []).length >= 2;
    case "histogram":
      return Boolean(series.histogram && series.histogram.bins && series.histogram.bins.length);
    case "boxplot":
      return (series.boxplot_groups || []).length > 0;
    case "radar":
      return Object.keys(series.metric_means || {}).length >= 3;
    case "heatmap":
      return Object.keys(profile.correlation || {}).length >= 2;
    default:
      return false;
  }
}

function pickBestChartId(profile) {
  const series = (profile && profile.chart_series) || {};
  const preferred = series.available_charts || [
    "rank_bar",
    "word_rank",
    "line",
    "histogram",
    "scatter",
    "heatmap",
    "radar",
    "donut",
  ];
  for (const id of preferred) {
    if (chartHasData(id, series, profile)) return id;
  }
  const catalog = getChartCatalog(profile);
  for (const item of catalog) {
    if (chartHasData(item.id, series, profile)) return item.id;
  }
  return selectedChartId;
}

function niceTicks(maxValue, count = 5) {
  const max = Math.max(Number(maxValue) || 0, 0);
  if (max === 0) return [0];
  const raw = max / Math.max(count, 1);
  const power = Math.pow(10, Math.floor(Math.log10(raw)));
  const norm = raw / power;
  let step = power;
  if (norm >= 7) step = 10 * power;
  else if (norm >= 3) step = 5 * power;
  else if (norm >= 1.5) step = 2 * power;
  const ticks = [];
  for (let value = 0; value <= max + step * 0.001; value += step) {
    ticks.push(Math.round(value * 1000) / 1000);
  }
  if (ticks[ticks.length - 1] < max) ticks.push(Math.round(max * 1000) / 1000);
  return ticks;
}

function formatTick(value) {
  const num = Number(value);
  if (!Number.isFinite(num)) return "";
  if (Math.abs(num) >= 1000) return `${Math.round(num)}`;
  if (Number.isInteger(num)) return String(num);
  return String(Math.round(num * 100) / 100);
}

/** Draw X/Y axis lines, value ticks and axis titles inside the SVG chart. */
function axisOverlay({
  orientation = "vertical", // vertical: value on Y; horizontal: value on X
  maxValue = 1,
  xLabel = "X",
  yLabel = "Y",
  x0 = 90,
  y0 = 470,
  x1 = 820,
  y1 = 80,
} = {}) {
  const ticks = niceTicks(maxValue, 5);
  const span = orientation === "vertical" ? y0 - y1 : x1 - x0;
  const tickMarks = ticks
    .map((tick) => {
      const ratio = maxValue ? tick / maxValue : 0;
      if (orientation === "vertical") {
        const y = y0 - ratio * span;
        return `
          <line x1="${x0 - 6}" y1="${y}" x2="${x0}" y2="${y}" stroke="${CHART_AXIS}" stroke-width="2"/>
          <line x1="${x0}" y1="${y}" x2="${x1}" y2="${y}" stroke="${CHART_AXIS}" stroke-width="1" opacity="0.35"/>
          <text x="${x0 - 10}" y="${y + 5}" text-anchor="end" font-size="14" fill="${CHART_MUTED}">${formatTick(tick)}</text>
        `;
      }
      const x = x0 + ratio * span;
      return `
        <line x1="${x}" y1="${y0}" x2="${x}" y2="${y0 + 6}" stroke="${CHART_AXIS}" stroke-width="2"/>
        <line x1="${x}" y1="${y1}" x2="${x}" y2="${y0}" stroke="${CHART_AXIS}" stroke-width="1" opacity="0.35"/>
        <text x="${x}" y="${y0 + 22}" text-anchor="middle" font-size="14" fill="${CHART_MUTED}">${formatTick(tick)}</text>
      `;
    })
    .join("");

  const xTitle = text(xLabel).slice(0, 28) || "X";
  const yTitle = text(yLabel).slice(0, 28) || "Y";
  return `
    <line x1="${x0}" y1="${y0}" x2="${x1}" y2="${y0}" stroke="${CHART_INK}" stroke-width="2.2"/>
    <line x1="${x0}" y1="${y1}" x2="${x0}" y2="${y0}" stroke="${CHART_INK}" stroke-width="2.2"/>
    ${tickMarks}
    <text x="${(x0 + x1) / 2}" y="548" text-anchor="middle" font-size="16" font-weight="700" fill="${CHART_INK}">${xTitle}</text>
    <text x="22" y="${(y0 + y1) / 2}" text-anchor="middle" font-size="16" font-weight="700" fill="${CHART_INK}" transform="rotate(-90 22 ${(y0 + y1) / 2})">${yTitle}</text>
  `;
}

function drawVerticalBars(items, title, axis = {}) {
  if (!items.length) {
    return emptyChart(`「${title}」缺少聚合类别数据（爬取结果通常无属地，已尽量改用作者/来源类型）`);
  }
  const max = Math.max(...items.map((item) => item.value), 1);
  const color = $("barColor").value;
  const x0 = 96;
  const y0 = 460;
  const plotW = 700;
  const plotH = 360;
  const slot = plotW / items.length;
  const width = Math.max(18, Math.min(48, slot * 0.62));
  const bars = items
    .map((item, index) => {
      const h = (item.value / max) * plotH;
      const x = x0 + index * slot + (slot - width) / 2;
      const y = y0 - h;
      const id = `bar-${index}`;
      const fill = elColor(id, selectedElementId === id || index === highlightedIndex ? $("highlightColor").value : color);
      return `
        <rect class="chart-hit ${selectedElementId === id ? "is-selected" : ""}" data-el-id="${id}" data-el-label="${text(item.label)}" x="${x}" y="${y}" width="${width}" height="${h}" rx="8" fill="${fill}"></rect>
        <text x="${x + width / 2}" y="492" text-anchor="middle" font-size="15" fill="${CHART_MUTED}">${text(item.label).slice(0, 6)}</text>
        <text x="${x + width / 2}" y="${y - 8}" text-anchor="middle" font-size="15" font-weight="700" fill="${CHART_INK}">${formatTick(item.value)}</text>
      `;
    })
    .join("");
  const xLabel = axis.xLabel || "类别";
  const yLabel = axis.yLabel || "数值";
  $("mainChart").innerHTML = `
    <text x="96" y="36" fill="${CHART_MUTED}" font-size="18" font-weight="700">${title}</text>
    ${axisOverlay({ orientation: "vertical", maxValue: max, xLabel, yLabel, x0, y0, x1: x0 + plotW, y1: y0 - plotH })}
    ${bars}
  `;
  bindChartInteractions();
}

function drawHorizontalBars(items, title, axis = {}) {
  if (!items.length) return emptyChart(`「${title}」暂无可用数据`);
  const max = Math.max(...items.map((item) => item.value), 1);
  const color = $("barColor").value;
  const x0 = 150;
  const y0 = 470;
  const plotW = 620;
  const rows = items
    .map((item, index) => {
      const y = 78 + index * 36;
      const width = (item.value / max) * plotW;
      const id = `hbar-${index}`;
      const fill = elColor(id, selectedElementId === id || index === highlightedIndex ? $("highlightColor").value : color);
      return `
        <text x="140" y="${y + 14}" text-anchor="end" font-size="15" fill="${CHART_MUTED}">${text(item.label).slice(0, 10)}</text>
        <rect class="chart-hit ${selectedElementId === id ? "is-selected" : ""}" data-el-id="${id}" data-el-label="${text(item.label)}" x="${x0}" y="${y}" width="${width}" height="22" rx="6" fill="${fill}"></rect>
        <text x="${x0 + width + 8}" y="${y + 16}" font-size="15" font-weight="700" fill="${CHART_INK}">${formatTick(item.value)}</text>
      `;
    })
    .join("");
  const xLabel = axis.xLabel || "数值";
  const yLabel = axis.yLabel || "类别";
  $("mainChart").innerHTML = `
    <text x="24" y="36" fill="${CHART_MUTED}" font-size="18" font-weight="700">${title}</text>
    ${axisOverlay({
      orientation: "horizontal",
      maxValue: max,
      xLabel,
      yLabel,
      x0,
      y0,
      x1: x0 + plotW,
      y1: 70,
    })}
    ${rows}
  `;
  bindChartInteractions();
}

function drawLollipop(items, title, axis = {}) {
  if (!items.length) return emptyChart(`「${title}」暂无可用排行数据`);
  const max = Math.max(...items.map((item) => item.value), 1);
  const color = $("pointColor").value;
  const x0 = 150;
  const plotW = 620;
  const marks = items
    .map((item, index) => {
      const y = 78 + index * 36;
      const x = x0 + (item.value / max) * plotW;
      const id = `lolli-${index}`;
      const fill = elColor(id, selectedElementId === id || index === highlightedIndex ? $("highlightColor").value : color);
      return `
        <text x="140" y="${y + 14}" text-anchor="end" font-size="15" fill="${CHART_MUTED}">${text(item.label).slice(0, 10)}</text>
        <line x1="${x0}" y1="${y + 11}" x2="${x}" y2="${y + 11}" stroke="${CHART_AXIS}" stroke-width="3"></line>
        <circle class="chart-hit ${selectedElementId === id ? "is-selected" : ""}" data-el-id="${id}" data-el-label="${text(item.label)}" cx="${x}" cy="${y + 11}" r="8" fill="${fill}"></circle>
        <text x="${x + 14}" y="${y + 16}" font-size="15" font-weight="700" fill="${CHART_INK}">${formatTick(item.value)}</text>
      `;
    })
    .join("");
  $("mainChart").innerHTML = `
    <text x="24" y="36" fill="${CHART_MUTED}" font-size="18" font-weight="700">${title}</text>
    ${axisOverlay({
      orientation: "horizontal",
      maxValue: max,
      xLabel: axis.xLabel || "数值",
      yLabel: axis.yLabel || "类别",
      x0,
      y0: 470,
      x1: x0 + plotW,
      y1: 70,
    })}
    ${marks}
  `;
  bindChartInteractions();
}

function drawGroupedBars(groups) {
  if (!groups.length) return emptyChart("缺少分组柱状数据（需属地+性别字段）");
  const colorA = $("barColor").value;
  const colorB = $("pointColor").value;
  const max = Math.max(...groups.flatMap((item) => [item["男"] || 0, item["女"] || 0]), 1);
  const bars = groups
    .map((item, index) => {
      const baseX = 100 + index * 130;
      const h1 = ((item["男"] || 0) / max) * 360;
      const h2 = ((item["女"] || 0) / max) * 360;
      const idM = `gbar-m-${index}`;
      const idF = `gbar-f-${index}`;
      const fillM = elColor(idM, selectedElementId === idM ? $("highlightColor").value : colorA);
      const fillF = elColor(idF, selectedElementId === idF ? $("highlightColor").value : colorB);
      return `
        <rect class="chart-hit ${selectedElementId === idM ? "is-selected" : ""}" data-el-id="${idM}" data-el-label="${text(item.label)}-男" x="${baseX}" y="${460 - h1}" width="34" height="${h1}" rx="6" fill="${fillM}"></rect>
        <rect class="chart-hit ${selectedElementId === idF ? "is-selected" : ""}" data-el-id="${idF}" data-el-label="${text(item.label)}-女" x="${baseX + 40}" y="${460 - h2}" width="34" height="${h2}" rx="6" fill="${fillF}"></rect>
        <text x="${baseX + 30}" y="492" text-anchor="middle" font-size="17" fill="${CHART_MUTED}">${text(item.label).slice(0, 4)}</text>
      `;
    })
    .join("");
  $("mainChart").innerHTML = `
    <line x1="70" y1="460" x2="820" y2="460" stroke="${CHART_AXIS}"/>
    <text x="70" y="40" fill="${CHART_MUTED}" font-size="20" font-weight="700">属地 × 性别 评论量</text>
    <rect x="660" y="28" width="14" height="14" rx="3" fill="${colorA}"></rect><text x="680" y="40" font-size="17" fill="${CHART_MUTED}">男</text>
    <rect x="720" y="28" width="14" height="14" rx="3" fill="${colorB}"></rect><text x="740" y="40" font-size="17" fill="${CHART_MUTED}">女</text>
    ${bars}
  `;
  bindChartInteractions();
}

function drawScatterOrBubble(posts, bubble, axisLabel = "", axis = {}) {
  const points = posts
    .map((post, index) => ({
      x: Number(post.liked),
      y: Number(post.comments),
      z: Number(post.shares),
      index,
      title: post.title,
    }))
    .filter((point) => Number.isFinite(point.x) && Number.isFinite(point.y));
  if (points.length < 2) return emptyChart("散点数据不足（至少需要 2 个有效数值点）");
  const xMax = Math.max(...points.map((point) => point.x), 1);
  const yMax = Math.max(...points.map((point) => point.y), 1);
  const zMax = Math.max(...points.map((point) => point.z || 0), 1);
  const color = $("pointColor").value;
  const x0 = 96;
  const y0 = 460;
  const plotW = 700;
  const plotH = 360;
  const dots = points
    .map((point) => {
      const x = x0 + (point.x / xMax) * plotW;
      const y = y0 - (point.y / yMax) * plotH;
      const id = `pt-${point.index}`;
      const r = bubble ? 8 + ((point.z || 0) / zMax) * 22 : selectedElementId === id || point.index === highlightedIndex ? 11 : 8;
      const fill = elColor(id, selectedElementId === id || point.index === highlightedIndex ? $("highlightColor").value : color);
      return `<circle class="chart-hit ${selectedElementId === id ? "is-selected" : ""}" data-el-id="${id}" data-el-label="${text(point.title).slice(0, 18)}" cx="${x}" cy="${y}" r="${r}" fill="${fill}" opacity="0.86"><title>${text(point.title).slice(0, 40)} | X=${point.x} Y=${point.y}</title></circle>`;
    })
    .join("");
  const xLabel = axis.xLabel || (axisLabel.includes("×") ? axisLabel.split("×")[0].trim() : "X");
  const yLabel = axis.yLabel || (axisLabel.includes("×") ? axisLabel.split("×")[1].trim() : "Y");
  // Separate X/Y tick overlays for scatter (different max on each axis)
  const xTicks = niceTicks(xMax, 4)
    .map((tick) => {
      const x = x0 + (tick / xMax) * plotW;
      return `
        <line x1="${x}" y1="${y0}" x2="${x}" y2="${y0 + 6}" stroke="${CHART_AXIS}" stroke-width="2"/>
        <text x="${x}" y="${y0 + 22}" text-anchor="middle" font-size="14" fill="${CHART_MUTED}">${formatTick(tick)}</text>
      `;
    })
    .join("");
  const yTicks = niceTicks(yMax, 5)
    .map((tick) => {
      const y = y0 - (tick / yMax) * plotH;
      return `
        <line x1="${x0 - 6}" y1="${y}" x2="${x0}" y2="${y}" stroke="${CHART_AXIS}" stroke-width="2"/>
        <line x1="${x0}" y1="${y}" x2="${x0 + plotW}" y2="${y}" stroke="${CHART_AXIS}" stroke-width="1" opacity="0.3"/>
        <text x="${x0 - 10}" y="${y + 5}" text-anchor="end" font-size="14" fill="${CHART_MUTED}">${formatTick(tick)}</text>
      `;
    })
    .join("");
  $("mainChart").innerHTML = `
    <text x="96" y="36" fill="${CHART_MUTED}" font-size="18" font-weight="700">${axisLabel || `${xLabel} × ${yLabel}`}${bubble ? "（气泡）" : ""}</text>
    <line x1="${x0}" y1="${y0}" x2="${x0 + plotW}" y2="${y0}" stroke="${CHART_INK}" stroke-width="2.2"/>
    <line x1="${x0}" y1="${y0 - plotH}" x2="${x0}" y2="${y0}" stroke="${CHART_INK}" stroke-width="2.2"/>
    ${xTicks}${yTicks}
    <text x="${x0 + plotW / 2}" y="548" text-anchor="middle" font-size="16" font-weight="700" fill="${CHART_INK}">${text(xLabel).slice(0, 28)}</text>
    <text x="22" y="${y0 - plotH / 2}" text-anchor="middle" font-size="16" font-weight="700" fill="${CHART_INK}" transform="rotate(-90 22 ${y0 - plotH / 2})">${text(yLabel).slice(0, 28)}</text>
    ${dots}
  `;
  bindChartInteractions();
}

function drawTimeline(timeline, filled, axis = {}) {
  if (timeline.length < 2) return emptyChart("全量时序数据不足");
  const max = Math.max(...timeline.map((item) => item.value), 1);
  const color = $("pointColor").value;
  const x0 = 96;
  const y0 = 460;
  const plotW = 700;
  const plotH = 360;
  const points = timeline.map((item, index) => {
    const x = x0 + (index / Math.max(timeline.length - 1, 1)) * plotW;
    const y = y0 - (item.value / max) * plotH;
    return { x, y, ...item, index };
  });
  const line = points.map((point, index) => `${index === 0 ? "M" : "L"}${point.x},${point.y}`).join(" ");
  const area = `${line} L${points[points.length - 1].x},${y0} L${points[0].x},${y0} Z`;
  const dots = points
    .map((point) => {
      const id = `day-${point.index}`;
      const fill = elColor(id, selectedElementId === id || point.index === highlightedIndex ? $("highlightColor").value : color);
      return `<circle class="chart-hit ${selectedElementId === id ? "is-selected" : ""}" data-el-id="${id}" data-el-label="${point.date}" cx="${point.x}" cy="${point.y}" r="${selectedElementId === id || point.index === highlightedIndex ? 8 : 5}" fill="${fill}"><title>${point.date}: ${point.value}</title></circle>`;
    })
    .join("");
  const labels = points
    .filter((_, index) => index === 0 || index === points.length - 1 || index === Math.floor(points.length / 2))
    .map((point) => `<text x="${point.x}" y="${y0 + 28}" text-anchor="middle" font-size="14" fill="${CHART_MUTED}">${String(point.date).slice(0, 10)}</text>`)
    .join("");
  const xLabel = axis.xLabel || "时间 / 类别";
  const yLabel = axis.yLabel || "数值";
  $("mainChart").innerHTML = `
    <text x="96" y="36" fill="${CHART_MUTED}" font-size="18" font-weight="700">${axis.title || `${xLabel} 趋势`}</text>
    ${axisOverlay({ orientation: "vertical", maxValue: max, xLabel, yLabel, x0, y0, x1: x0 + plotW, y1: y0 - plotH })}
    ${filled ? `<path d="${area}" fill="${color}" opacity="0.15"></path>` : ""}
    <path d="${line}" fill="none" stroke="${color}" stroke-width="3.5"></path>
    ${dots}${labels}
  `;
  bindChartInteractions();
}

function drawDonut(items, solidPie = false) {
  if (!items.length) return emptyChart("缺少占比数据");
  const total = items.reduce((sum, item) => sum + item.value, 0) || 1;
  const palette = [$("barColor").value, $("pointColor").value, $("highlightColor").value, PALETTE.mint, PALETTE.blue, PALETTE.ink];
  let angle = -Math.PI / 2;
  const cx = 300;
  const cy = 270;
  const r = 150;
  const slices = items
    .map((item, index) => {
      const slice = (item.value / total) * Math.PI * 2;
      const x1 = cx + r * Math.cos(angle);
      const y1 = cy + r * Math.sin(angle);
      angle += slice;
      const x2 = cx + r * Math.cos(angle);
      const y2 = cy + r * Math.sin(angle);
      const large = slice > Math.PI ? 1 : 0;
      const id = `slice-${index}`;
      const fill = elColor(id, palette[index % palette.length]);
      return `<path class="chart-hit ${selectedElementId === id ? "is-selected" : ""}" data-el-id="${id}" data-el-label="${text(item.label)}" d="M ${cx} ${cy} L ${x1} ${y1} A ${r} ${r} 0 ${large} 1 ${x2} ${y2} Z" fill="${fill}" opacity="0.92"></path>`;
    })
    .join("");
  const legend = items
    .map((item, index) => {
      const y = 90 + index * 36;
      const id = `slice-${index}`;
      return `
        <rect x="560" y="${y}" width="14" height="14" rx="3" fill="${elColor(id, palette[index % palette.length])}"></rect>
        <text x="584" y="${y + 12}" font-size="18" fill="${CHART_INK}" font-weight="700">${item.label} · ${item.value}（${Math.round((item.value / total) * 100)}%）</text>
      `;
    })
    .join("");
  $("mainChart").innerHTML = `
    ${slices}
    ${solidPie ? "" : `<circle cx="${cx}" cy="${cy}" r="72" fill="#fff"></circle><text x="${cx}" y="${cy + 8}" text-anchor="middle" font-size="28" font-weight="900" fill="${CHART_INK}">${total}</text>`}
    <text x="70" y="40" fill="${CHART_MUTED}" font-size="20" font-weight="700">${solidPie ? "饼图" : "环图"} · 结构占比</text>
    ${legend}
  `;
  bindChartInteractions();
}

function drawBoxplot(groups) {
  if (!groups.length) return emptyChart("箱线图需要分属地数值分布");
  const allMax = Math.max(...groups.map((item) => item.max), 1);
  const color = $("barColor").value;
  const boxes = groups
    .map((item, index) => {
      const x = 110 + index * 110;
      const scale = (value) => 470 - (value / allMax) * 360;
      const y1 = scale(item.max);
      const y3 = scale(item.q3);
      const y2 = scale(item.median);
      const y4 = scale(item.q1);
      const y5 = scale(item.min);
      const id = `box-${index}`;
      const fill = elColor(id, selectedElementId === id ? $("highlightColor").value : color);
      return `
        <line x1="${x + 20}" y1="${y1}" x2="${x + 20}" y2="${y5}" stroke="${CHART_AXIS}" stroke-width="2"></line>
        <rect class="chart-hit ${selectedElementId === id ? "is-selected" : ""}" data-el-id="${id}" data-el-label="${text(item.label)}" x="${x}" y="${y3}" width="40" height="${Math.max(y4 - y3, 2)}" fill="${fill}" opacity="0.4" stroke="${fill}"></rect>
        <line x1="${x}" y1="${y2}" x2="${x + 40}" y2="${y2}" stroke="${$("highlightColor").value}" stroke-width="3"></line>
        <text x="${x + 20}" y="500" text-anchor="middle" font-size="17" fill="${CHART_MUTED}">${text(item.label).slice(0, 4)}</text>
      `;
    })
    .join("");
  $("mainChart").innerHTML = `
    <line x1="80" y1="470" x2="820" y2="470" stroke="${CHART_AXIS}"/>
    <text x="80" y="40" fill="${CHART_MUTED}" font-size="20" font-weight="700">分属地评论点赞箱线</text>
    ${boxes}
  `;
  bindChartInteractions();
}

function drawHeatmapMain(profile) {
  const corr = profile.correlation || {};
  const preferred = ["liked_count", "comment_count", "share_count", "comment_like_count", "sub_comment_count"];
  const cols = preferred.filter((name) => corr[name]).concat(Object.keys(corr).filter((name) => !preferred.includes(name))).slice(0, 5);
  if (cols.length < 2) return emptyChart("至少需要两个数值字段");
  const size = 68;
  const cells = [];
  cols.forEach((row, yIndex) => {
    cols.forEach((col, xIndex) => {
      const value = corr[row][col] || 0;
      const id = `heat-${yIndex}-${xIndex}`;
      const base = value >= 0.75 ? PALETTE.teal : value >= 0.35 ? PALETTE.accent : value <= -0.35 ? PALETTE.coral : "#f0f1f1";
      const color = elColor(id, selectedElementId === id ? $("highlightColor").value : base);
      const textColor = Math.abs(value) >= 0.35 || selectedElementId === id ? "#ffffff" : CHART_INK;
      cells.push(`<rect class="chart-hit ${selectedElementId === id ? "is-selected" : ""}" data-el-id="${id}" data-el-label="${row}×${col}" x="${180 + xIndex * size}" y="${90 + yIndex * size}" width="${size - 8}" height="${size - 8}" fill="${color}" rx="10"></rect>`);
      cells.push(`<text x="${196 + xIndex * size}" y="${128 + yIndex * size}" font-size="18" fill="${textColor}" font-weight="700">${Number(value).toFixed(2)}</text>`);
    });
  });
  const labels = cols
    .map((col, index) => {
      const short = col.replace(/_count$/i, "").slice(0, 10);
      return `<text x="28" y="${128 + index * size}" font-size="17" fill="${CHART_MUTED}">${short}</text><text x="${180 + index * size}" y="68" font-size="17" fill="${CHART_MUTED}">${short}</text>`;
    })
    .join("");
  $("mainChart").innerHTML = `<text x="28" y="36" fill="${CHART_MUTED}" font-size="20" font-weight="700">原帖去重后的相关矩阵</text>${labels}${cells.join("")}`;
  bindChartInteractions();
}

function drawRadar(means) {
  const entries = Object.entries(means || {}).slice(0, 6);
  if (entries.length < 3) return emptyChart("雷达图至少需要 3 个指标均值");
  const cx = 420;
  const cy = 280;
  const radius = 170;
  const max = Math.max(...entries.map(([, value]) => Number(value) || 0), 1);
  const angleStep = (Math.PI * 2) / entries.length;
  const points = entries.map(([, value], index) => {
    const angle = -Math.PI / 2 + index * angleStep;
    const r = (Number(value) / max) * radius;
    return [cx + r * Math.cos(angle), cy + r * Math.sin(angle)];
  });
  const poly = points.map((point) => point.join(",")).join(" ");
  const axes = entries
    .map(([key, value], index) => {
      const angle = -Math.PI / 2 + index * angleStep;
      const x = cx + radius * Math.cos(angle);
      const y = cy + radius * Math.sin(angle);
      const id = `radar-${index}`;
      const fill = elColor(id, selectedElementId === id ? $("highlightColor").value : $("pointColor").value);
      const lx = cx + (radius + 28) * Math.cos(angle);
      const ly = cy + (radius + 28) * Math.sin(angle);
      return `
        <line x1="${cx}" y1="${cy}" x2="${x}" y2="${y}" stroke="${CHART_AXIS}"></line>
        <circle class="chart-hit ${selectedElementId === id ? "is-selected" : ""}" data-el-id="${id}" data-el-label="${key}" cx="${points[index][0]}" cy="${points[index][1]}" r="7" fill="${fill}"></circle>
        <text x="${lx}" y="${ly}" text-anchor="middle" font-size="16" fill="${CHART_MUTED}">${key.replace(/_count$/i, "").slice(0, 10)}(${value})</text>
      `;
    })
    .join("");
  $("mainChart").innerHTML = `
    <text x="70" y="40" fill="${CHART_MUTED}" font-size="20" font-weight="700">多指标均值雷达</text>
    <polygon points="${poly}" fill="${$("barColor").value}" opacity="0.22" stroke="${$("barColor").value}" stroke-width="2"></polygon>
    ${axes}
  `;
  bindChartInteractions();
}

function drawWordCloud(terms) {
  if (!terms.length) return emptyChart("缺少词频数据");
  const max = Math.max(...terms.map((item) => item.count), 1);
  const palette = [$("barColor").value, $("pointColor").value, $("highlightColor").value, PALETTE.mint, PALETTE.blue, PALETTE.ink];
  const nodes = terms.slice(0, 16).map((item, index) => {
    const id = `wc-${index}`;
    const size = 22 + (item.count / max) * 42;
    const x = 80 + (index % 4) * 180 + (index % 2) * 20;
    const y = 90 + Math.floor(index / 4) * 100 + (index % 3) * 8;
    const fill = elColor(id, selectedElementId === id ? $("highlightColor").value : palette[index % palette.length]);
    return `<text class="chart-hit ${selectedElementId === id ? "is-selected" : ""}" data-el-id="${id}" data-el-label="${item.term}" x="${x}" y="${y}" font-size="${size}" font-weight="900" fill="${fill}" style="cursor:pointer">${item.term}<title>${item.term}: ${item.count}</title></text>`;
  });
  $("mainChart").innerHTML = `<text x="70" y="40" fill="${CHART_MUTED}" font-size="20" font-weight="700">词云 · 文本焦点词</text>${nodes.join("")}`;
  bindChartInteractions();
}

function drawSelectedChart() {
  if (!currentProfile) return;
  const profile = currentProfile;
  const series = profile.chart_series || {};
  const meta = findChartMeta(selectedChartId, profile) || {
    chart: "自选列图表",
    chapter: "自选列",
    family: "自定义",
    best_for: "按所选列绘制",
  };
  const rows = series.source_rows || profile.shape.rows;
  const select = $("chartTypeSelect");
  if (select && [...select.options].some((opt) => opt.value === selectedChartId) && select.value !== selectedChartId) {
    select.value = selectedChartId;
  }

  if (selectedChartId === "custom") {
    if (!customPlotSpec) {
      runCustomPlot();
      return;
    }
    drawFromCustomSpec(customPlotSpec);
    return;
  }

  switch (selectedChartId) {
    case "grouped_bar":
      setChartMeta(meta, `全量 ${rows} 行 · 属地×性别分组柱状`);
      drawGroupedBars(series.grouped_bars || []);
      break;
    case "rank_bar":
    case "geo_rank":
      setChartMeta(
        meta,
        `全量 ${rows} 行 · ${(series.location_field || "类别").replace(/_/g, " ")} TOP`
      );
      drawVerticalBars(
        series.locations || [],
        selectedChartId === "geo_rank"
          ? (series.location_field && series.location_field.includes("ip") ? "地域声量分布" : `${series.location_field || "类别"} 分布`)
          : `${series.location_field || "类别"} 排行`
      );
      break;
    case "lollipop":
      setChartMeta(meta, `全量属地棒棒糖排序`);
      drawLollipop(series.locations || [], "棒棒糖排行");
      break;
    case "word_rank":
      setChartMeta(meta, `全量文本词频 TOP`);
      drawHorizontalBars(
        (series.top_terms || []).map((item) => ({ label: item.term, value: item.count })),
        "词频排行"
      );
      break;
    case "word_cloud":
      setChartMeta(meta, `全量文本词云`);
      drawWordCloud(series.top_terms || []);
      break;
    case "scatter":
      setChartMeta(meta, `全量 ${series.unique_posts || rows} 条原帖去重散点`);
      drawScatterOrBubble(series.engagement_posts || [], false);
      break;
    case "bubble":
      setChartMeta(meta, `全量原帖气泡图（转发为半径）`);
      drawScatterOrBubble(series.engagement_posts || [], true);
      break;
    case "histogram":
      setChartMeta(meta, `全量 ${(series.histogram && series.histogram.field) || "数值"} 分布`);
      drawVerticalBars((series.histogram && series.histogram.bins) || [], "直方图");
      break;
    case "boxplot":
      setChartMeta(meta, `全量分属地箱线 · TOP 属地`);
      drawBoxplot(series.boxplot_groups || []);
      break;
    case "line":
      setChartMeta(meta, `全量 ${rows} 条评论按日折线`);
      drawTimeline(series.time_series || [], false);
      break;
    case "area":
      setChartMeta(meta, `全量 ${rows} 条评论按日面积`);
      drawTimeline(series.time_series || [], true);
      break;
    case "donut":
      setChartMeta(meta, `全量结构占比`);
      drawDonut(series.gender_share || series.locations?.slice(0, 5) || [], false);
      break;
    case "pie":
      setChartMeta(meta, `全量属地/性别饼图`);
      drawDonut((series.locations || []).slice(0, 6), true);
      break;
    case "radar":
      setChartMeta(meta, `全量指标均值雷达`);
      drawRadar(series.metric_means || {});
      break;
    case "heatmap":
      setChartMeta(meta, `全量数据 · 原帖去重相关`);
      drawHeatmapMain(profile);
      break;
    default:
      setChartMeta(meta, "请选择图表类型");
      emptyChart("未知图表类型");
  }
}

function drawAllCharts() {
  if (!currentProfile) return;
  drawSelectedChart();
}

function domainLabel(domain) {
  return {
    social_media: "社媒数据",
    time_series_business: "时序数据",
    text_dataset: "文本数据",
    general_tabular: "表格数据",
  }[domain] || domain || "—";
}

function renderProfile(profile) {
  if (currentProfile !== profile) ui2_resetQa();
  currentProfile = profile;
  ui2_animateNumber($("rowCount"), profile.shape.rows);
  ui2_animateNumber($("colCount"), profile.shape.columns);
  $("missingCount").textContent = profile.quality.missing_cells;
  $("datasetDomain").textContent = domainLabel(profile.dataset_domain);
  renderCaseSpotlight(profile);
  renderInsights(profile);
  renderQuality(profile);
  renderRoles(profile);
  renderSmartMethods(profile);
  renderRecommendations(profile.visualization_recommendations);
  renderMethodLibrary(profile.analysis_methods);
  updatePointSelector(profile);
  updateVizScope(profile);
  populateVizColumnSelectors(profile);
  selectedChartId = "custom";
  populateChartTypeSelect(profile);
  runCustomPlot();
}

async function runAnalysis() {
  const csv = $("csvInput").value.trim();
  if (!csv) {
    showToast("请先载入样例或导入 CSV", true);
    return;
  }
  const btn = $("runAnalysis");
  btn.disabled = true;
  btn.textContent = "分析中…";
  try {
    const profile = await getJson("/api/v1/analysis/run", {
      method: "POST",
      body: JSON.stringify({
        csv_text: $("csvInput").value,
        dataset_name: $("datasetName").value || CASE_NAME,
      }),
    });
    highlightedIndex = null;
    renderProfile(profile);
    showToast(`「${$("datasetName").value || CASE_NAME}」分析完成`);
  } catch (error) {
    showToast(error.message, true);
  } finally {
    btn.disabled = false;
    btn.textContent = "运行分析";
  }
}

async function loadCaseCsv() {
  $("datasetName").value = CASE_NAME;
  $("ingestTable").innerHTML = "<p class='empty'>正在载入样例数据…</p>";
  $("ingestMeta").textContent = "载入中…";
  const response = await fetch(CASE_CSV_URL);
  if (!response.ok) {
    throw new Error("样例 CSV 加载失败，请确认 samples 文件已部署");
  }
  setCsvText(await response.text());
}

async function loadCsvFile(file) {
  if (!file) return;
  if (!/\.csv$/i.test(file.name) && file.type && !file.type.includes("csv") && !file.type.includes("text")) {
    showToast("请选择 CSV 文件", true);
    return;
  }
  $("datasetName").value = file.name.replace(/\.csv$/i, "");
  setCsvText(await file.text());
  await runAnalysis();
}

function setupDropZone() {
  const zone = $("dropZone");
  ["dragenter", "dragover"].forEach((eventName) => {
    zone.addEventListener(eventName, (event) => {
      event.preventDefault();
      zone.classList.add("dragover");
    });
  });
  ["dragleave", "drop"].forEach((eventName) => {
    zone.addEventListener(eventName, (event) => {
      event.preventDefault();
      zone.classList.remove("dragover");
    });
  });
  zone.addEventListener("drop", async (event) => {
    const file = event.dataTransfer.files[0];
    if (file) await loadCsvFile(file);
  });
}

function setupNavSpy() {
  const links = [...document.querySelectorAll("#sideNav a")];
  const sections = links
    .map((link) => document.querySelector(link.getAttribute("href")))
    .filter(Boolean);

  const setActive = (id) => {
    links.forEach((link) => {
      link.classList.toggle("active", link.dataset.nav === id);
    });
  };

  links.forEach((link) => {
    link.addEventListener("click", () => setActive(link.dataset.nav));
  });

  const observer = new IntersectionObserver(
    (entries) => {
      const visible = entries
        .filter((entry) => entry.isIntersecting)
        .sort((a, b) => b.intersectionRatio - a.intersectionRatio)[0];
      if (visible) setActive(visible.target.id);
    },
    { rootMargin: "-18% 0px -55% 0px", threshold: [0.15, 0.4, 0.7] }
  );
  sections.forEach((section) => observer.observe(section));
}

async function refreshSkillStatus() {
  try {
    const status = await getJson("/api/v1/skill/status");
    const deep = status.deepanalyze || {};
    const deepTag = deep.remote_enabled ? "DeepAnalyze远程" : "DeepAnalyze本地";
    if (status.installed && status.case_ready) {
      $("skillStatusPill").textContent = `${deepTag} · 报告就绪`;
    } else if (status.installed) {
      $("skillStatusPill").textContent = `${deepTag} · 技能已装`;
    } else {
      $("skillStatusPill").textContent = `${deepTag} · 增强报告可用`;
    }
  } catch (error) {
    $("skillStatusPill").textContent = "技能状态不可用";
  }
}

function renderSkillReport(report) {
  const findings = (report.findings || [])
    .map(
      (item) =>
        `<div class="finding-item"><strong>${item.title}</strong><p>${item.content}</p><small>来源：${item.data_source || "—"} · 影响 ${item.impact_pct ?? "—"}%</small></div>`
    )
    .join("");
  const deep = report.deepanalyze || {};
  const sections = (deep.sections || [])
    .map(
      (item) =>
        `<div class="finding-item"><strong>${item.stage || ""} · ${item.title || ""}</strong><p>${item.content || ""}</p></div>`
    )
    .join("");
  const methods = (report.method_playbook || [])
    .map((item) => `<li><strong>${item.method || ""}</strong> — ${item.reason || ""}</li>`)
    .join("");
  const metrics = (report.metric_brief || [])
    .slice(0, 6)
    .map((item) => `<li>${item.field}：均值 ${item.mean ?? "—"}，范围 ${item.min ?? "—"} ~ ${item.max ?? "—"}</li>`)
    .join("");
  const validation = report.validation || {};
  const ok = validation.ok ? "校验通过" : "校验未完全通过";
  const remote = deep.remote && deep.remote.ok ? " · DeepAnalyze 远程已叠加" : "";
  $("skillReportBox").className = "skill-report-box";
  $("skillReportBox").innerHTML = `
    <h3>执行摘要</h3>
    <p style="white-space:pre-wrap">${report.executive_summary || ""}</p>
    <p><small>引擎：${report.skill_identifier || report.skill || "report"} · 任务：${report.case_id || "—"} · ${ok}${remote}</small></p>
    <h3 style="margin-top:18px">DeepAnalyze 流水线</h3>
    ${sections || "<p class='empty-state'>本地流水线未返回分段</p>"}
    <h3 style="margin-top:18px">主要发现</h3>
    ${findings}
    <h3 style="margin-top:18px">数值画像（全量）</h3>
    <ul>${metrics || "<li>暂无数值字段</li>"}</ul>
    <h3 style="margin-top:18px">方法建议</h3>
    <ul>${methods || "<li>暂无</li>"}</ul>
    <h3 style="margin-top:18px">数据边界</h3>
    <ul>${(report.data_gaps || []).map((item) => `<li>${item}</li>`).join("")}</ul>
    <h3 style="margin-top:18px">下一步</h3>
    <ul>${(report.next_steps || []).map((item) => `<li>${item}</li>`).join("")}</ul>
  `;
  if ($("reportMeta")) {
    $("reportMeta").textContent = `生成于 ${new Date().toLocaleString("zh-CN", { hour12: false })} · ${ok}`;
  }
  updatePipeline(["import", "quality", "method", "report"]);
  updateWorkflowProgress(5);
}

async function generateSkillReport(asHtml = false) {
  if (!currentProfile) {
    showToast("请先运行数据分析", true);
    return;
  }
  const btn = $("generateSkillReport");
  btn.disabled = true;
  btn.textContent = "生成中…";
  try {
    if (asHtml) {
      const response = await fetch("/api/v1/skill/report", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          profile: currentProfile,
          question: $("reportQuestion").value,
          as_html: true,
        }),
      });
      if (!response.ok) throw new Error(await response.text());
      const html = await response.text();
      const blob = new Blob([html], { type: "text/html;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      window.open(url, "_blank");
      showToast("已打开 HTML 报告");
      return;
    }
    const report = await getJson("/api/v1/skill/report", {
      method: "POST",
      body: JSON.stringify({
        profile: currentProfile,
        question: $("reportQuestion").value,
        as_html: false,
      }),
    });
    renderSkillReport(report);
    showToast(report.validation && report.validation.ok ? "分析报告已生成并通过校验" : "报告已生成，请查看校验提示");
  } catch (error) {
    showToast(error.message, true);
  } finally {
    btn.disabled = false;
    btn.textContent = "生成分析报告";
  }
}

async function boot() {
  $("loadWeiboSample").addEventListener("click", async () => {
    try {
      await loadCaseCsv();
      await runAnalysis();
    } catch (error) {
      showToast(error.message, true);
    }
  });

  $("runAnalysis").addEventListener("click", runAnalysis);
  $("generateSkillReport").addEventListener("click", () => generateSkillReport(false));
  $("openSkillReportHtml").addEventListener("click", () => generateSkillReport(true));

  $("csvFile").addEventListener("change", async (event) => {
    await loadCsvFile(event.target.files[0]);
    event.target.value = "";
  });

  ["barColor", "pointColor", "highlightColor"].forEach((id) => {
    $(id).addEventListener("input", drawAllCharts);
  });

  $("chartTypeSelect").addEventListener("change", () => {
    selectedChartId = $("chartTypeSelect").value;
    selectedElementId = null;
    if ($("selectedElLabel")) $("selectedElLabel").value = "尚未选中元素";
    if ($("selectedElBadge")) $("selectedElBadge").textContent = "未选中";
    if (selectedChartId === "custom") runCustomPlot();
    else drawSelectedChart();
  });

  if ($("drawCustomChart")) {
    $("drawCustomChart").addEventListener("click", runCustomPlot);
  }
  ["downloadChartPng", "downloadChartPngTop"].forEach((id) => {
    if ($(id)) $(id).addEventListener("click", () => downloadMainChart("png"));
  });
  if ($("downloadChartSvg")) {
    $("downloadChartSvg").addEventListener("click", () => downloadMainChart("svg"));
  }
  ["vizXColumn", "vizYColumn", "vizAgg", "vizTopN", "vizCustomKind"].forEach((id) => {
    if ($(id)) {
      $(id).addEventListener("change", () => {
        if (selectedChartId === "custom") runCustomPlot();
      });
    }
  });

  if ($("elementColor")) {
    $("elementColor").addEventListener("input", () => {
      if (!selectedElementId) {
        showToast("请先点击图中的点或色块", true);
        return;
      }
      elementColors[selectedElementId] = $("elementColor").value;
      drawSelectedChart();
      showToast(`已修改「${selectedElementLabel}」颜色`);
    });
  }

  $("highlightPoint").addEventListener("click", () => {
    const selector = $("pointSelector");
    if (!selector || selector.value === "") {
      showToast("没有可标记的全量聚合类别", true);
      return;
    }
    const option = selector.selectedOptions[0];
    highlightedIndex = Number(selector.value);
    if (Number.isNaN(highlightedIndex) || highlightedIndex >= 1000) {
      // term/day/gender options use offset ids; prefer element id for coloring
      highlightedIndex = -1;
    }
    selectedElementId = option?.dataset?.elId || `bar-${selector.value}`;
    selectedElementLabel = option?.dataset?.elLabel || (option ? option.textContent : selectedElementId);
    if ($("selectedElLabel")) $("selectedElLabel").value = selectedElementLabel;
    if ($("selectedElBadge")) $("selectedElBadge").textContent = `已选：${selectedElementLabel}`;
    drawAllCharts();
    showToast(`已在全量图中高亮「${selectedElementLabel}」`);
  });

  $("fetchPublic").addEventListener("click", async () => {
    const url = $("publicUrl").value.trim();
    if (!url) {
      showToast("请填写目标 URL", true);
      return;
    }
    $("fetchPublic").disabled = true;
    if ($("collectWeibo")) $("collectWeibo").disabled = true;
    updateWorkflowProgress(1);
    const stopProgress = startCrawlProgress([
      "开始公开网页采集…",
      `请求地址：${url}`,
      "拉取页面 HTML…",
      "抽取标题 / 正文 / 链接…",
      "生成 CSV 表格…",
    ]);
    try {
      const result = await getJson("/api/v1/public/fetch", {
        method: "POST",
        body: JSON.stringify({ url }),
      });
      const csv = publicFetchToCsv(result);
      const rows = Math.max(0, csv.split(/\n/).length - 1);
      const name = (result.title || "网页采集").slice(0, 40);
      stopProgress();
      setCrawlLog(
        [
          "公开网页采集完成",
          `标题：${result.title || "—"}`,
          `字数：${result.word_count || 0}`,
          `表格行数：${rows}`,
          "正在写入接入区并运行分析…",
        ].join("\n")
      );
      rememberCrawlBundle({ type: "public", csv, name, raw: result }, true);
      await ingestAndAnalyze(csv, name, `网页「${name}」已接入，总览与可视化已更新`);
      appendCrawlLog("分析完成。也可再次点击下载或应用结果。");
    } catch (error) {
      stopProgress();
      setCrawlLog(`采集失败：${error.message}`);
      showToast(error.message, true);
    } finally {
      $("fetchPublic").disabled = false;
      if ($("collectWeibo")) $("collectWeibo").disabled = false;
    }
  });

  $("collectWeibo").addEventListener("click", async () => {
    const targetUrl = $("weiboUrl").value.trim();
    if (!targetUrl) {
      showToast("请填写微博页面 URL", true);
      return;
    }
    $("collectWeibo").disabled = true;
    if ($("fetchPublic")) $("fetchPublic").disabled = true;
    updateWorkflowProgress(1);
    const stopProgress = startCrawlProgress([
      "开始微博扫码采集…",
      "正在启动本机浏览器窗口…",
      "请在弹出窗口扫码登录（约 3 分钟内）…",
      "登录后将自动进入目标页…",
      "滚动页面并解析帖子中…",
      "生成 CSV 并刷新总览 / 可视化…",
    ]);
    try {
      const result = await getJson("/api/v1/weibo/collect", {
        method: "POST",
        body: JSON.stringify({
          target_url: targetUrl,
          max_posts: Math.min(10000, Math.max(1, Number($("weiboMax").value) || 100)),
        }),
        timeoutMs: 3600000,
      });
      const posts = result.posts || [];
      if (!posts.length) {
        throw new Error(result.message || "未采集到帖子");
      }
      const csv = weiboPostsToCsv(posts, targetUrl);
      const name = `微博采集_${result.collected || posts.length}条`;
      stopProgress();
      const stepLines = (result.steps || []).map((item) => `· ${item}`);
      setCrawlLog(
        [
          "微博采集完成",
          result.message || `已采集 ${posts.length} 条`,
          result.login_reused ? "登录态：复用本地会话" : "登录态：本次扫码",
          ...stepLines,
          "正在写入接入区并运行分析…",
        ].join("\n")
      );
      rememberCrawlBundle({ type: "weibo", csv, name, raw: result }, true);
      await ingestAndAnalyze(csv, name, result.message || `已采集 ${posts.length} 条并刷新分析`);
      appendCrawlLog("分析完成。也可再次点击下载或应用结果。");
    } catch (error) {
      stopProgress();
      setCrawlLog(`采集失败：${error.message}`);
      showToast(error.message, true);
    } finally {
      $("collectWeibo").disabled = false;
      if ($("fetchPublic")) $("fetchPublic").disabled = false;
    }
  });

  if ($("downloadCrawlCsv")) {
    $("downloadCrawlCsv").addEventListener("click", () => {
      if (!lastCrawlBundle || !lastCrawlBundle.csv) {
        showToast("暂无可下载的采集表格", true);
        return;
      }
      const stamp = new Date().toISOString().slice(0, 19).replace(/[:T]/g, "-");
      const prefix = lastCrawlBundle.type === "weibo" ? "weibo" : "web";
      downloadTextFile(`${prefix}-crawl-${stamp}.csv`, lastCrawlBundle.csv);
      appendCrawlLog(`已下载：${prefix}-crawl-${stamp}.csv`);
      showToast("采集表格已开始下载");
    });
  }

  setupDropZone();
  setupNavSpy();
  setupEditorialChrome();
  refreshSkillStatus();

  try {
    const health = await getJson("/health");
    const analysisOk = health.analysis && health.analysis.status === "ok";
    const crawlerOk = health.crawler && health.crawler.status === "ok";
    let label = "未就绪";
    if (health.status === "ok" && analysisOk && crawlerOk) label = "正常";
    else if (health.status === "ok") label = "部分可用";
    else label = String(health.status || "异常");
    $("serviceStatus").textContent = label;
    if ($("serviceStatusTop")) $("serviceStatusTop").textContent = label;
    if ($("navLiveDot")) $("navLiveDot").classList.toggle("live", label === "正常" || label === "部分可用");
  } catch (error) {
    $("serviceStatus").textContent = "未就绪";
    if ($("serviceStatusTop")) $("serviceStatusTop").textContent = "未就绪";
  }

  try {
    await loadCaseCsv();
    await runAnalysis();
  } catch (error) {
    showToast(error.message, true);
    if ($("dropZone")) $("dropZone").classList.add("is-empty");
  }
}

function setupEditorialChrome() {
  const tick = () => {
    if ($("heroClock")) {
      $("heroClock").textContent = new Date().toLocaleString("zh-CN", {
        hour12: false,
        month: "2-digit",
        day: "2-digit",
        hour: "2-digit",
        minute: "2-digit",
      });
    }
  };
  tick();
  setInterval(tick, 30000);

  if ($("navToggle") && $("sideAside")) {
    $("navToggle").addEventListener("click", () => {
      $("sideAside").classList.toggle("open");
    });
    document.querySelectorAll("#sideNav a").forEach((link) => {
      link.addEventListener("click", () => $("sideAside").classList.remove("open"));
    });
  }

  if ($("helpBtn")) {
    $("helpBtn").addEventListener("click", () => {
      showToast("流程：采集 → 总览 → 接入 → 推荐与报告 → 可视化");
    });
  }

  if ($("useCrawlResult")) {
    $("useCrawlResult").addEventListener("click", async () => {
      if (!lastCrawlBundle || !lastCrawlBundle.csv) {
        showToast("还没有可应用的采集结果，请先抓取网页或微博", true);
        return;
      }
      try {
        $("useCrawlResult").disabled = true;
        appendCrawlLog("正在再次应用最近采集结果…");
        await ingestAndAnalyze(
          lastCrawlBundle.csv,
          lastCrawlBundle.name,
          "已重新应用最近一次采集结果"
        );
        appendCrawlLog("再次应用完成。");
      } catch (error) {
        appendCrawlLog(`再次应用失败：${error.message}`);
        showToast(error.message, true);
      } finally {
        $("useCrawlResult").disabled = !lastCrawlBundle;
      }
    });
  }

  const presets = $("palettePresets");
  if (presets) {
    presets.innerHTML = PRESET_SWATCHES.map(
      (color, index) =>
        `<button type="button" data-color="${color}" style="background:${color}" title="${color}" aria-label="预设色 ${index + 1}"></button>`
    ).join("");
    presets.querySelectorAll("button").forEach((button) => {
      button.addEventListener("click", () => {
        const color = button.dataset.color;
        presets.querySelectorAll("button").forEach((node) => node.classList.remove("active"));
        button.classList.add("active");
        if ($("barColor")) $("barColor").value = color;
        if ($("pointColor")) $("pointColor").value = PRESET_SWATCHES[(PRESET_SWATCHES.indexOf(color) + 1) % PRESET_SWATCHES.length];
        if ($("highlightColor")) $("highlightColor").value = PALETTE.coral;
        if ($("elementColor")) $("elementColor").value = color;
        drawAllCharts();
        showToast(`已套用色板 ${color}`);
      });
    });
  }

  if ($("dropZone") && !$("csvInput").value.trim()) $("dropZone").classList.add("is-empty");
  renderMethodLibrary([]);
  updateWorkflowProgress(1);

  const revealNodes = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    const io = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            io.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.12, rootMargin: "0px 0px -8% 0px" }
    );
    revealNodes.forEach((node, index) => {
      node.style.transitionDelay = `${Math.min(index * 0.05, 0.35)}s`;
      io.observe(node);
    });
  } else {
    revealNodes.forEach((node) => node.classList.add("is-visible"));
  }
}

boot();

/* =====================================================================
   INTERACTION ATLAS v2 —— UI 组件层（⌘K 命令面板 / 动态数字 / Python 渲染
   / 数据问答 / Before-After 对比 / 分段控制器）。全部以 ui2_ 前缀隔离。
   ===================================================================== */

const ui2_state = {
  engine: "echarts",            // echarts(前端SVG) | python(服务端)
  lastPythonSpec: null,
  pythonBusy: false,
  qaHistory: [],
  qaBusy: false,
  qaRevision: 0,
  cmdkItems: [],
  cmdkActive: 0,
};

/* —— 动态数字（IntersectionObserver + requestAnimationFrame）—— */
function ui2_animateNumber(el, target, formatter) {
  if (!el) return;
  const format = (v) => (formatter ? formatter(v) : Math.round(v).toLocaleString("zh-CN"));
  const start = Number(String(el.dataset.value || "0").replace(/[^\d.-]/g, "")) || 0;
  const end = Number(target) || 0;
  if (start === end) { el.textContent = format(end); return; }
  el.dataset.value = String(end);
  el.classList.remove("count-flashing");
  void el.offsetWidth;
  el.classList.add("count-flashing");
  const reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reduce) { el.textContent = format(end); return; }
  const duration = 700;
  const t0 = performance.now();
  const step = (now) => {
    const p = Math.min(1, (now - t0) / duration);
    const eased = 1 - Math.pow(1 - p, 3);
    el.textContent = format(start + (end - start) * eased);
    if (p < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

/* —— 分段控制器：渲染引擎切换 —— */
function ui2_initSegmented() {
  const seg = $("renderEngineSeg");
  if (!seg) return;
  seg.addEventListener("click", (event) => {
    const btn = event.target.closest("button[data-engine]");
    if (!btn) return;
    ui2_state.engine = btn.dataset.engine;
    [...seg.querySelectorAll("button")].forEach((b) => b.classList.toggle("active", b === btn));
    const svg = $("mainChart");
    const pyBox = $("pythonChartBox");
    if (ui2_state.engine === "python") {
      showToast("已切换 Python 服务端渲染（matplotlib）");
      if (typeof drawSelectedChart === "function" && currentProfile) drawSelectedChart();
    } else {
      if (svg) svg.style.display = "";
      if (pyBox) pyBox.hidden = true;
      showToast("已切换前端 SVG 渲染");
      if (typeof drawSelectedChart === "function" && currentProfile) drawSelectedChart();
    }
  });
}

/* —— Python 服务端渲染 —— */
function ui2_currentPalette() {
  return {
    palette: [
      ($("barColor") && $("barColor").value) || "#0A0A0A",
      ($("pointColor") && $("pointColor").value) || "#3B82F6",
      ($("highlightColor") && $("highlightColor").value) || "#D4F542",
    ],
  };
}

function ui2_buildCustomSpec(spec) {
  const rows = (typeof loadFullRows === "function" && loadFullRows()) || [];
  if (!rows.length) return null;
  const kind = spec.kind || "bar";
  const title = spec.yCol
    ? `${spec.xCol} × ${spec.yCol}（${spec.agg}）`
    : `${spec.xCol}（${spec.agg || "count"}）`;
  const style = { ...ui2_currentPalette(), value_labels: true };
  if (kind === "scatter") {
    const points = (typeof buildScatterPoints === "function")
      ? buildScatterPoints(rows, spec.xCol, spec.yCol)
      : [];
    if (!points.length) return null;
    return { type: "scatter", title, data: { x: points.map((p) => p.x), y: points.map((p) => p.y) }, style };
  }
  if (kind === "histogram") {
    const bins = (typeof buildHistogramBins === "function")
      ? buildHistogramBins(rows, spec.yCol || spec.xCol)
      : [];
    if (!bins.length) return null;
    return {
      type: "bar",
      title: `${spec.yCol || spec.xCol} 分布`,
      data: { categories: bins.map((b) => b.label), values: bins.map((b) => b.value) },
      style,
    };
  }
  const items = (typeof aggregateByColumn === "function")
    ? aggregateByColumn(rows, spec.xCol, spec.yCol, spec.agg, spec.topN)
    : [];
  if (!items.length) return null;
  const data = { categories: items.map((it) => it.label), values: items.map((it) => it.value) };
  if (kind === "hbar" || kind === "lollipop") return { type: "hbar", title, data, style };
  if (kind === "line" || kind === "area") return { type: "line", title, data, style };
  if (kind === "pie" || kind === "donut") return { type: "pie", title, data: { categories: data.categories.slice(0, 8), values: data.values.slice(0, 8) }, style };
  return { type: "bar", title, data, style };
}

function ui2_buildPresetSpec() {
  if (!currentProfile) return null;
  const series = currentProfile.chart_series || {};
  const style = { ...ui2_currentPalette(), value_labels: false };
  const locs = series.locations || [];
  switch (selectedChartId) {
    case "rank_bar":
    case "geo_rank":
    case "lollipop":
      if (!locs.length) return null;
      return { type: selectedChartId === "lollipop" ? "hbar" : "bar", title: "属地声量排行", data: { categories: locs.map((d) => d.label), values: locs.map((d) => d.value) }, style: { ...style, value_labels: true } };
    case "word_rank": {
      const terms = series.top_terms || [];
      if (!terms.length) return null;
      return { type: "hbar", title: "词频排行", data: { categories: terms.map((t) => t.term), values: terms.map((t) => t.count) }, style };
    }
    case "scatter":
    case "bubble": {
      const posts = series.engagement_posts || [];
      if (!posts.length) return null;
      return { type: "scatter", title: "互动散点", data: { x: posts.map((p) => p.x), y: posts.map((p) => p.y) }, style };
    }
    case "histogram": {
      const bins = (series.histogram && series.histogram.bins) || [];
      if (!bins.length) return null;
      return { type: "bar", title: `${(series.histogram && series.histogram.field) || "数值"} 分布`, data: { categories: bins.map((b) => b.label), values: bins.map((b) => b.value) }, style };
    }
    case "line":
    case "area": {
      const tl = series.time_series || [];
      if (!tl.length) return null;
      return { type: "line", title: "按日热度折线", data: { categories: tl.map((d) => d.date), values: tl.map((d) => d.value) }, style };
    }
    case "pie":
    case "donut": {
      const source = (series.gender_share && series.gender_share.length ? series.gender_share : locs.slice(0, 6));
      if (!source.length) return null;
      const first = source[0];
      const labelKey = first.term !== undefined ? "term" : first.label !== undefined ? "label" : "name";
      const valueKey = first.count !== undefined ? "count" : "value";
      return { type: "pie", title: "结构占比", data: { categories: source.map((d) => d[labelKey] ?? d.label ?? d.term), values: source.map((d) => d[valueKey] ?? d.value ?? d.count) }, style };
    }
    case "heatmap": {
      const corr = currentProfile.correlation || {};
      const labels = Object.keys(corr);
      if (!labels.length) return null;
      const matrix = labels.map((r) => labels.map((c) => corr[r][c] ?? 0));
      return { type: "heatmap", title: "数值字段相关矩阵", data: { matrix, labels }, style: { ...style, value_labels: true } };
    }
    default:
      return null;
  }
}

async function ui2_renderPythonChart(spec) {
  const svg = $("mainChart");
  const pyBox = $("pythonChartBox");
  const img = $("pythonChartImg");
  if (!pyBox || !img || !spec) return;
  if (ui2_state.pythonBusy) { showToast("正在渲染，请稍候…", true); return; }
  ui2_state.pythonBusy = true;
  ui2_state.lastPythonSpec = spec;
  try {
    const response = await fetch("/api/v1/render/chart", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...spec, format: "png" }),
    });
    if (!response.ok) {
      const detail = await response.text().catch(() => "");
      throw new Error(detail.slice(0, 160) || `HTTP ${response.status}`);
    }
    const blob = await response.blob();
    if (img.src.startsWith("blob:")) URL.revokeObjectURL(img.src);
    img.src = URL.createObjectURL(blob);
    if (svg) svg.style.display = "none";
    pyBox.hidden = false;
    showToast("Python 服务端渲染完成");
  } catch (error) {
    showToast(`服务端渲染失败：${error.message}`, true);
    if (svg) svg.style.display = "";
    pyBox.hidden = true;
  } finally {
    ui2_state.pythonBusy = false;
  }
}

/* —— 渲染分发 / 下载拦截（monkey-patch，签名不变）—— */
const ui2_origDrawSelectedChart = drawSelectedChart;
drawSelectedChart = function () {
  if (ui2_state.engine === "python" && currentProfile) {
    let spec = null;
    if (selectedChartId === "custom" && customPlotSpec) {
      spec = ui2_buildCustomSpec(customPlotSpec);
    } else {
      spec = ui2_buildPresetSpec();
    }
    if (spec) return ui2_renderPythonChart(spec);
    showToast("该图表暂不支持 Python 渲染，已回退前端 SVG", true);
  }
  const svg = $("mainChart");
  const pyBox = $("pythonChartBox");
  if (svg) svg.style.display = "";
  if (pyBox) pyBox.hidden = true;
  return ui2_origDrawSelectedChart.apply(this, arguments);
};

const ui2_origDownloadMainChart = downloadMainChart;
downloadMainChart = function (format = "png") {
  if (ui2_state.engine === "python" && ui2_state.lastPythonSpec) {
    const spec = { ...ui2_state.lastPythonSpec, format };
    fetch("/api/v1/render/chart", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(spec),
    })
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.blob();
      })
      .then((blob) => {
        const stamp = new Date().toISOString().slice(0, 19).replace(/[:T]/g, "-");
        const url = URL.createObjectURL(blob);
        const anchor = document.createElement("a");
        anchor.href = url;
        anchor.download = `datashine-python-${stamp}.${format === "svg" ? "svg" : "png"}`;
        document.body.appendChild(anchor);
        anchor.click();
        anchor.remove();
        URL.revokeObjectURL(url);
        showToast(`Python ${format.toUpperCase()} 已开始下载`);
      })
      .catch((error) => showToast(`下载失败：${error.message}`, true));
    return;
  }
  return ui2_origDownloadMainChart.apply(this, arguments);
};

async function ui2_postJson(url, payload, timeoutMs = 90000) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      signal: controller.signal,
    });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    return await response.json();
  } finally {
    clearTimeout(timer);
  }
}

/* —— 数据问答 —— */
function ui2_resetQa() {
  ui2_state.qaRevision += 1;
  ui2_state.qaHistory = [];
  ui2_state.qaBusy = false;
  const box = $("qaMessages");
  if (box) {
    box.querySelectorAll(".qa-msg").forEach((message) => message.remove());
    box.querySelector(".qa-empty").hidden = false;
  }
  const badge = $("qaEngineBadge");
  if (badge) badge.hidden = true;
  const send = $("qaSend");
  if (send) send.disabled = false;
}

function ui2_qaAddMessage(role, text, engine) {
  const box = $("qaMessages");
  if (!box) return null;
  const empty = box.querySelector(".qa-empty");
  if (empty) empty.hidden = true;
  const msg = document.createElement("div");
  msg.className = `qa-msg ${role}`;
  // 轻量 Markdown：标题/加粗/换行（先转义，避免注入）
  const safe = String(text)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
  msg.innerHTML = safe
    .replace(/^#{1,4}\s*(.+)$/gm, "<strong>$1</strong>")
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/^\s*[-*]\s+(.+)$/gm, "• $1")
    .replace(/\n/g, "<br>");
  if (engine) {
    const meta = document.createElement("span");
    meta.className = "qa-meta";
    meta.textContent = engine === "deepseek" ? `DEEPSEEK · ${new Date().toLocaleTimeString("zh-CN", { hour12: false })}` : `规则引擎 · ${new Date().toLocaleTimeString("zh-CN", { hour12: false })}`;
    msg.appendChild(meta);
  }
  box.appendChild(msg);
  box.scrollTop = box.scrollHeight;
  return msg;
}

async function ui2_qaSubmit() {
  const input = $("qaInput");
  const badge = $("qaEngineBadge");
  if (!input || ui2_state.qaBusy) return;
  const question = input.value.trim();
  if (!question) { showToast("请输入问题", true); return; }
  if (!currentProfile) { showToast("请先载入数据并运行分析，再进行提问", true); return; }
  const revision = ui2_state.qaRevision;
  ui2_state.qaBusy = true;
  const sendBtn = $("qaSend");
  if (sendBtn) sendBtn.disabled = true;
  input.value = "";
  ui2_qaAddMessage("user", question);
  const skeleton = document.createElement("div");
  skeleton.className = "qa-msg assistant qa-pending";
  skeleton.textContent = "正在思考…";
  const box = $("qaMessages");
  if (box) { box.appendChild(skeleton); box.scrollTop = box.scrollHeight; }
  try {
    const payload = {
      question,
      profile: currentProfile,
      history: ui2_state.qaHistory.slice(-6),
    };
    const data = await ui2_postJson("/api/v1/qa/ask", payload);
    if (revision !== ui2_state.qaRevision) return;
    skeleton.remove();
    ui2_qaAddMessage("assistant", data.answer || "（空回答）", data.engine);
    ui2_state.qaHistory.push({ role: "user", content: question });
    ui2_state.qaHistory.push({ role: "assistant", content: data.answer || "" });
    if (badge) {
      badge.hidden = false;
      badge.textContent = data.engine === "deepseek" ? "DEEPSEEK" : "规则引擎";
    }
  } catch (error) {
    if (revision !== ui2_state.qaRevision) return;
    skeleton.remove();
    ui2_qaAddMessage("assistant", `请求失败：${error.message}（请检查 analysis 服务是否在线）`);
    showToast("问答请求失败", true);
  } finally {
    if (revision === ui2_state.qaRevision) {
      ui2_state.qaBusy = false;
      if (sendBtn) sendBtn.disabled = false;
      input.focus();
    }
  }
}

function ui2_initQa() {
  const send = $("qaSend");
  const input = $("qaInput");
  const clear = $("qaClearBtn");
  if (send) send.addEventListener("click", ui2_qaSubmit);
  if (input) input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.isComposing) ui2_qaSubmit();
  });
  if (clear) clear.addEventListener("click", () => {
    ui2_resetQa();
    showToast("问答已清空");
  });
}

/* —— Before / After：规则推荐 vs LLM 点评 —— */
function ui2_renderRuleSide(profile) {
  const recs = (profile.visualization_recommendations || []).slice(0, 6);
  const lines = recs.map((r, i) => `${i + 1}. ${r.chart || r.method || "图表"} —— ${r.reason || r.best_for || "基于字段结构推荐"}`);
  return lines.length
    ? `【规则引擎推荐 · 可复核】\n${lines.join("\n")}`
    : "规则引擎暂无推荐，请先运行分析。";
}

async function ui2_runLlmCompare() {
  const btn = $("llmRecommendBtn");
  const badge = $("baEngineBadge");
  if (!btn || !currentProfile) { showToast("请先运行数据分析", true); return; }
  if (btn.disabled) return;
  btn.disabled = true;
  btn.textContent = "生成中…";
  $("baBefore").textContent = ui2_renderRuleSide(currentProfile);
  const clip = $("baAfterClipped");
  clip.textContent = "DeepSeek 正在生成点评…";
  clip.classList.add("skeleton");
  try {
    const payload = {
      profile: currentProfile,
      recommendations: currentProfile.visualization_recommendations || [],
    };
    const data = await ui2_postJson("/api/v1/llm/recommend", payload);
    clip.classList.remove("skeleton");
    if (data.engine === "deepseek" && data.llm_notes) {
      clip.textContent = `【LLM 增强 · DeepSeek】\n${data.llm_notes}`;
      if (badge) { badge.hidden = false; badge.textContent = "DEEPSEEK"; }
    } else {
      clip.textContent = "【规则引擎】DeepSeek 未配置或调用失败，已降级为规则推荐（左侧内容）。可稍后重试。";
      if (badge) { badge.hidden = false; badge.textContent = "规则引擎"; }
    }
    ["baClip", "baDivider", "baRange", "baLegend"].forEach((id) => { if ($(id)) $(id).hidden = false; });
    const range = $("baRange");
    if (range) {
      range.value = 50;
      ui2_moveBaSplit(50);
    }
    showToast("LLM 推荐对比已生成，拖动滑块查看");
  } catch (error) {
    clip.classList.remove("skeleton");
    clip.textContent = `请求失败：${error.message}`;
    showToast("LLM 对比生成失败", true);
  } finally {
    btn.disabled = false;
    btn.textContent = "生成 LLM 对比";
  }
}

function ui2_moveBaSplit(pct) {
  const stage = $("baStage");
  if (stage) stage.style.setProperty("--ba-split", `${Math.max(0, Math.min(100, pct))}%`);
}

function ui2_initBa() {
  const btn = $("llmRecommendBtn");
  if (btn) btn.addEventListener("click", ui2_runLlmCompare);
  const range = $("baRange");
  if (range) range.addEventListener("input", (e) => ui2_moveBaSplit(Number(e.target.value)));
  const stage = $("baStage");
  if (stage && window.PointerEvent) {
    let dragging = false;
    const move = (clientX) => {
      const rect = stage.getBoundingClientRect();
      ui2_moveBaSplit(((clientX - rect.left) / rect.width) * 100);
    };
    stage.addEventListener("pointerdown", (e) => {
      if ($("baRange") && $("baRange").hidden) return;
      dragging = true;
      move(e.clientX);
    });
    window.addEventListener("pointermove", (e) => { if (dragging) move(e.clientX); });
    window.addEventListener("pointerup", () => { dragging = false; });
  }
}

/* —— ⌘K 命令面板 —— */
function ui2_cmdkActions() {
  return [
    { group: "模块 MODULES", label: "01 数据采集", hint: "crawler", fn: () => ui2_scrollTo("crawler") },
    { group: "模块 MODULES", label: "02 数据总览", hint: "overview", fn: () => ui2_scrollTo("overview") },
    { group: "模块 MODULES", label: "03 数据接入", hint: "ingest", fn: () => ui2_scrollTo("ingest") },
    { group: "模块 MODULES", label: "04 推荐与报告", hint: "recommend", fn: () => ui2_scrollTo("recommend") },
    { group: "模块 MODULES", label: "05 可视化工坊", hint: "visuals", fn: () => ui2_scrollTo("visuals") },
    { group: "模块 MODULES", label: "06 SQL 实验室", hint: "sql", fn: () => ui2_scrollTo("sql") },
    { group: "模块 MODULES", label: "07 统计工作台", hint: "stats", fn: () => ui2_scrollTo("stats") },
    { group: "模块 MODULES", label: "08 方法库", hint: "methods", fn: () => ui2_scrollTo("methods") },
    { group: "模块 MODULES", label: "09 MCP 工具", hint: "mcp", fn: () => ui2_scrollTo("mcp") },
    { group: "模块 MODULES", label: "09 文献图谱", hint: "papers", fn: () => { window.location.href = "/literature"; } },
    { group: "操作 ACTIONS", label: "导入 CSV 数据", hint: "upload", fn: () => { const f = $("csvFile"); if (f) f.click(); } },
    { group: "操作 ACTIONS", label: "载入微博样例", hint: "sample", fn: () => { const b = $("loadWeiboSample"); if (b) b.click(); } },
    { group: "操作 ACTIONS", label: "运行数据分析", hint: "analyze", fn: () => { const b = $("runAnalysis"); if (b) b.click(); } },
    { group: "操作 ACTIONS", label: "生成分析报告", hint: "report", fn: () => { const b = $("generateSkillReport"); if (b) b.click(); } },
    { group: "操作 ACTIONS", label: "生成 LLM 推荐对比", hint: "compare", fn: () => { ui2_scrollTo("recommend"); const b = $("llmRecommendBtn"); if (b) b.click(); } },
    { group: "操作 ACTIONS", label: "提问当前数据集", hint: "ask", fn: () => { ui2_scrollTo("recommend"); const i = $("qaInput"); if (i) setTimeout(() => i.focus(), 350); } },
    { group: "操作 ACTIONS", label: "切换渲染引擎（前端/Python）", hint: "engine", fn: () => { ui2_scrollTo("visuals"); const seg = $("renderEngineSeg"); if (!seg) return; const next = ui2_state.engine === "python" ? "echarts" : "python"; const btn = seg.querySelector(`button[data-engine="${next}"]`); if (btn) btn.click(); } },
    { group: "操作 ACTIONS", label: "下载当前图表 PNG", hint: "export", fn: () => { const b = $("downloadChartPng"); if (b) b.click(); } },
    { group: "操作 ACTIONS", label: "运行 SQL 查询", hint: "sql", fn: () => { ui2_scrollTo("sql"); const b = $("runSqlBtn"); if (b) b.click(); } },
    { group: "操作 ACTIONS", label: "运行统计检验", hint: "stats", fn: () => { ui2_scrollTo("stats"); const b = $("runStatBtn"); if (b) b.click(); } },
  ];
}

function ui2_scrollTo(id) {
  const el = $(id);
  if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
}

function ui2_cmdkFilter(query) {
  const q = query.trim().toLowerCase();
  const all = ui2_cmdkActions();
  const items = q
    ? all.filter((item) => (item.label + item.hint + item.group).toLowerCase().includes(q))
    : all;
  ui2_state.cmdkItems = items;
  ui2_state.cmdkActive = 0;
  ui2_cmdkRender();
}

function ui2_cmdkRender() {
  const list = $("cmdkList");
  if (!list) return;
  const items = ui2_state.cmdkItems;
  if (!items.length) {
    list.innerHTML = '<div class="cmdk-empty">没有匹配的模块或操作</div>';
    return;
  }
  let html = "";
  let lastGroup = "";
  items.forEach((item, index) => {
    if (item.group !== lastGroup) {
      html += `<div class="cmdk-group">${item.group}</div>`;
      lastGroup = item.group;
    }
    html += `<button class="cmdk-item${index === ui2_state.cmdkActive ? " active" : ""}" data-index="${index}" type="button">
      <span class="cmdk-no">${String(index + 1).padStart(2, "0")}</span>
      <span class="cmdk-label">${item.label}</span>
      <span class="cmdk-hint">${item.hint}</span>
    </button>`;
  });
  list.innerHTML = html;
  list.querySelectorAll(".cmdk-item").forEach((btn) => {
    btn.addEventListener("click", () => {
      const item = ui2_state.cmdkItems[Number(btn.dataset.index)];
      ui2_cmdkClose();
      if (item) item.fn();
    });
    btn.addEventListener("mousemove", () => {
      ui2_state.cmdkActive = Number(btn.dataset.index);
      list.querySelectorAll(".cmdk-item").forEach((b) => b.classList.toggle("active", b === btn));
    });
  });
}

function ui2_cmdkOpen() {
  const overlay = $("cmdkOverlay");
  const input = $("cmdkInput");
  if (!overlay) return;
  overlay.hidden = false;
  if (input) { input.value = ""; input.focus(); }
  ui2_cmdkFilter("");
}

function ui2_cmdkClose() {
  const overlay = $("cmdkOverlay");
  if (overlay) overlay.hidden = true;
}

function ui2_initCmdk() {
  const trigger = $("cmdkTrigger");
  if (trigger) trigger.addEventListener("click", ui2_cmdkOpen);
  const overlay = $("cmdkOverlay");
  if (overlay) overlay.addEventListener("click", (e) => { if (e.target === overlay) ui2_cmdkClose(); });
  const input = $("cmdkInput");
  if (input) input.addEventListener("input", (e) => ui2_cmdkFilter(e.target.value));
  document.addEventListener("keydown", (e) => {
    if ((e.metaKey || e.ctrlKey) && (e.key === "k" || e.key === "K")) {
      e.preventDefault();
      const overlay = $("cmdkOverlay");
      if (!overlay || overlay.hidden) ui2_cmdkOpen(); else ui2_cmdkClose();
      return;
    }
    const overlay = $("cmdkOverlay");
    if (!overlay || overlay.hidden) return;
    if (e.key === "Escape") { e.preventDefault(); ui2_cmdkClose(); }
    else if (e.key === "ArrowDown") {
      e.preventDefault();
      if (!ui2_state.cmdkItems.length) return;
      ui2_state.cmdkActive = Math.min(ui2_state.cmdkItems.length - 1, ui2_state.cmdkActive + 1);
      ui2_cmdkRender();
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      ui2_state.cmdkActive = Math.max(0, ui2_state.cmdkActive - 1);
      ui2_cmdkRender();
    } else if (e.key === "Enter") {
      e.preventDefault();
      const item = ui2_state.cmdkItems[ui2_state.cmdkActive];
      ui2_cmdkClose();
      if (item) item.fn();
    }
  });
}

/* —— v2 初始化 —— */
function ui2_boot() {
  ui2_initSegmented();
  ui2_initQa();
  ui2_initBa();
  ui2_initCmdk();
  ui2_initSqlLab();
  ui2_initStats();
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", ui2_boot);
} else {
  ui2_boot();
}

/* =====================================================================
   v2 追加：SQL 实验室（DuckDB 只读查询 / 示例 chips / 结果图表化）
   ===================================================================== */
ui2_state.sqlBusy = false;
ui2_state.lastSqlResult = null;

function ui2_sqlEscapeHtml(value) {
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

function ui2_sqlQuoteIdent(name) {
  return '"' + String(name).replace(/"/g, '""') + '"';
}

function ui2_sqlCsvText() {
  const el = $("csvInput");
  return el ? String(el.value || "").trim() : "";
}

function ui2_sqlBuildExamples() {
  const box = $("sqlExampleChips");
  if (!box) return;
  const profile = currentProfile;
  if (!profile || !Array.isArray(profile.columns) || !profile.columns.length) {
    box.innerHTML = '<span class="empty-hint">载入数据后显示示例查询</span>';
    return;
  }
  const roles = profile.column_roles || {};
  const textCol = (roles.text && roles.text[0]) || profile.columns[0];
  const metricCol = (roles.metric && roles.metric[0]) || null;
  const q = ui2_sqlQuoteIdent;
  const examples = [
    "SELECT * FROM data LIMIT 10",
    "SELECT count(*) AS total_rows FROM data",
    `SELECT ${q(textCol)}, count(*) AS n\nFROM data GROUP BY 1 ORDER BY n DESC LIMIT 15`,
  ];
  if (metricCol && metricCol !== textCol) {
    examples.push(
      `SELECT min(${q(metricCol)}) AS min_v,\n  round(avg(${q(metricCol)}), 2) AS mean_v,\n  max(${q(metricCol)}) AS max_v\nFROM data`
    );
    examples.push(
      `SELECT ${q(textCol)}, round(avg(${q(metricCol)}), 2) AS avg_val\nFROM data GROUP BY 1 ORDER BY avg_val DESC LIMIT 10`
    );
  }
  const meta = $("sqlMetaPill");
  if (meta) meta.textContent = `表 data · ${profile.columns.length} 列 · ${profile.shape.rows} 行`;
  box.innerHTML = "";
  examples.forEach((sql) => {
    const chip = document.createElement("button");
    chip.type = "button";
    chip.className = "sql-chip";
    chip.title = sql;
    chip.textContent = sql.replace(/\s+/g, " ").slice(0, 64);
    chip.addEventListener("click", () => {
      const input = $("sqlInput");
      if (input) input.value = sql;
      showToast("示例已填入，点击「运行查询」或 Ctrl+Enter 执行");
    });
    box.appendChild(chip);
  });
}

function ui2_sqlRenderResult(data) {
  const wrap = $("sqlResultWrap");
  if (!wrap) return;
  if (!data || !Array.isArray(data.columns) || !data.columns.length) {
    wrap.innerHTML = '<p class="empty">查询没有返回任何列。</p>';
    return;
  }
  const esc = ui2_sqlEscapeHtml;
  const head = data.columns.map((c) => `<th>${esc(c)}</th>`).join("");
  const body = data.rows
    .map((row) => {
      const cells = row
        .map((cell) => {
          const isNum = typeof cell === "number";
          const text = cell === null ? "NULL" : typeof cell === "object" ? JSON.stringify(cell) : String(cell);
          return `<td${isNum ? ' class="sql-cell-num"' : ""}>${esc(text)}</td>`;
        })
        .join("");
      return `<tr>${cells}</tr>`;
    })
    .join("");
  wrap.innerHTML = `<table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>`;
  const rowsPill = $("sqlRowsPill");
  if (rowsPill) {
    rowsPill.textContent = `${data.row_count} rows${data.truncated ? ` · 截断（实际 ${data.total_rows}）` : ""}`;
  }
  const elapsedPill = $("sqlElapsedPill");
  if (elapsedPill) elapsedPill.textContent = `${data.elapsed_ms} ms`;
}

function ui2_sqlErrorText(message) {
  try {
    const outer = JSON.parse(message);
    const detail = outer && outer.detail;
    if (typeof detail === "string" && detail.trim().startsWith("{")) {
      const inner = JSON.parse(detail);
      if (inner && inner.detail) return String(inner.detail);
    }
    if (typeof detail === "string" && detail) return detail;
  } catch (error) { /* 非 JSON 报文，原样返回 */ }
  return message;
}

async function ui2_runSql() {
  const btn = $("runSqlBtn");
  const input = $("sqlInput");
  if (!btn || ui2_state.sqlBusy) return;
  const sql = input ? String(input.value || "").trim() : "";
  const csv = ui2_sqlCsvText();
  if (!sql) { showToast("请输入 SQL 语句", true); return; }
  if (!csv) { showToast("请先载入数据（导入 CSV / 采集 / 样例），再运行 SQL", true); return; }
  ui2_state.sqlBusy = true;
  btn.disabled = true;
  btn.textContent = "查询中…";
  try {
    const response = await fetch("/api/v1/sql/query", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ csv_text: csv, sql, max_rows: 500 }),
    });
    if (!response.ok) {
      const text = await response.text().catch(() => "");
      throw new Error(ui2_sqlErrorText(text.slice(0, 300)) || `HTTP ${response.status}`);
    }
    const data = await response.json();
    ui2_state.lastSqlResult = data;
    ui2_sqlRenderResult(data);
    const chartBtn = $("sqlToChartBtn");
    if (chartBtn) chartBtn.disabled = false;
    showToast(`查询完成 · ${data.row_count} 行 · ${data.elapsed_ms} ms`);
  } catch (error) {
    const wrap = $("sqlResultWrap");
    if (wrap) wrap.innerHTML = `<p class="sql-error">${ui2_sqlEscapeHtml(error.message)}</p>`;
    const rowsPill = $("sqlRowsPill");
    if (rowsPill) rowsPill.textContent = "0 rows";
    showToast("SQL 执行失败", true);
  } finally {
    ui2_state.sqlBusy = false;
    btn.disabled = false;
    btn.textContent = "运行查询";
  }
}

async function ui2_sqlToChart() {
  const data = ui2_state.lastSqlResult;
  const box = $("sqlChartBox");
  const img = $("sqlChartImg");
  if (!data || !box || !img) return;
  if (!data.rows.length || !data.columns.length) { showToast("没有可用的查询结果", true); return; }
  const valueIdx = data.rows[0].findIndex((cell) => typeof cell === "number");
  if (valueIdx < 0) { showToast("结果中没有数值列，无法转为图表", true); return; }
  const catIdx = valueIdx === 0 ? (data.columns.length > 1 ? 1 : 0) : 0;
  const top = data.rows.slice(0, 15);
  const spec = {
    type: "bar",
    title: `SQL 结果 · ${data.columns[valueIdx]}`,
    data: {
      categories: top.map((row) => String(row[catIdx] ?? "")),
      values: top.map((row) => Number(row[valueIdx]) || 0),
    },
    style: { ...ui2_currentPalette(), value_labels: true },
    format: "png",
  };
  try {
    const response = await fetch("/api/v1/render/chart", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(spec),
    });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const blob = await response.blob();
    if (img.src.startsWith("blob:")) URL.revokeObjectURL(img.src);
    img.src = URL.createObjectURL(blob);
    box.hidden = false;
    showToast("查询结果已转为图表");
  } catch (error) {
    showToast(`图表生成失败：${error.message}`, true);
  }
}

function ui2_initSqlLab() {
  const btn = $("runSqlBtn");
  if (btn) btn.addEventListener("click", ui2_runSql);
  const chartBtn = $("sqlToChartBtn");
  if (chartBtn) chartBtn.addEventListener("click", ui2_sqlToChart);
  const input = $("sqlInput");
  if (input) {
    input.addEventListener("keydown", (event) => {
      if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
        event.preventDefault();
        ui2_runSql();
      }
    });
  }
  // 分析完成后刷新示例查询（复用工作流进度钩子）
  const ui2_origUpdateProgress = updateWorkflowProgress;
  updateWorkflowProgress = function (step) {
    ui2_origUpdateProgress.apply(this, arguments);
    if (step >= 3 && currentProfile) ui2_sqlBuildExamples();
  };
}

/* =====================================================================
   v2 追加：统计工作台（SPSS 风格检验 / 动态字段表单 / AI 解读面板）
   ===================================================================== */
ui2_state.statBusy = false;

/* 各检验的字段规格：kind=metric 优先展示数值列，kind=any 全部列，kind=multi 多选自变量 */
const ui2_STAT_FIELD_SPECS = {
  independent_t: {
    desc: "比较两组独立样本的均值是否存在显著差异（Welch 校正），报告 Cohen's d。",
    fields: [
      { key: "value", label: "数值列（因变量）", kind: "metric" },
      { key: "group", label: "分组列（类别）", kind: "any" },
      { key: "group_a", label: "组 A（可选，默认第一水平）", kind: "any", optional: true },
      { key: "group_b", label: "组 B（可选，默认第二水平）", kind: "any", optional: true },
    ],
  },
  paired_t: {
    desc: "比较同一批样本在两列上的均值差异（如整改前后），报告配对差值 CI。",
    fields: [
      { key: "col_a", label: "配对列 A（前测）", kind: "metric" },
      { key: "col_b", label: "配对列 B（后测）", kind: "metric" },
    ],
  },
  anova: {
    desc: "比较多个组的均值是否全部相等，报告 η² 效应量。",
    fields: [
      { key: "value", label: "数值列（因变量）", kind: "metric" },
      { key: "group", label: "分组列（因子）", kind: "any" },
    ],
  },
  chi_square: {
    desc: "检验两个类别变量是否相互独立，输出列联表、χ² 与 Cramér's V。",
    fields: [
      { key: "row", label: "行变量（类别）", kind: "any" },
      { key: "col", label: "列变量（类别）", kind: "any" },
    ],
  },
  pearson: {
    desc: "衡量两个数值列的线性相关强度与方向，附 Fisher z 置信区间。",
    fields: [
      { key: "col_a", label: "数值列 A", kind: "metric" },
      { key: "col_b", label: "数值列 B", kind: "metric" },
    ],
  },
  spearman: {
    desc: "基于秩次的单调相关，对异常值与非正态数据更稳健。",
    fields: [
      { key: "col_a", label: "数值列 A", kind: "metric" },
      { key: "col_b", label: "数值列 B", kind: "metric" },
    ],
  },
  normality: {
    desc: "Shapiro-Wilk 检验数值列是否服从正态分布（n>5000 自动切换 D'Agostino）。",
    fields: [
      { key: "col", label: "数值列", kind: "metric" },
    ],
  },
  linear_regression: {
    desc: "用多个自变量预测数值因变量，输出系数表、R² 与整体 F 检验。",
    fields: [
      { key: "y", label: "因变量（数值）", kind: "metric" },
      { key: "x", label: "自变量（可多选）", kind: "multi" },
    ],
  },
  logistic_regression: {
    desc: "预测二分类结果的概率，输出优势比 OR 与 McFadden R²。",
    fields: [
      { key: "y", label: "因变量（二分类）", kind: "any" },
      { key: "x", label: "自变量（可多选）", kind: "multi" },
    ],
  },
};

function ui2_statColumns(kind) {
  const profile = currentProfile;
  if (!profile || !Array.isArray(profile.columns) || !profile.columns.length) return [];
  const all = profile.columns.slice();
  if (kind !== "metric") return all;
  const roles = profile.column_roles || {};
  const metrics = (roles.metric || []).filter((c) => all.includes(c));
  return metrics.length ? metrics.concat(all.filter((c) => !metrics.includes(c))) : all;
}

function ui2_statBuildFields() {
  const box = $("statParamFields");
  const typeSelect = $("statTestType");
  if (!box || !typeSelect) return;
  const spec = ui2_STAT_FIELD_SPECS[typeSelect.value];
  if (!spec) return;
  const desc = $("statTestDesc");
  if (desc) desc.textContent = spec.desc;

  const profile = currentProfile;
  if (!profile || !Array.isArray(profile.columns) || !profile.columns.length) {
    box.innerHTML = '<p class="empty">先载入数据（导入 CSV / 采集 / 样例），字段下拉会自动填充。</p>';
    const meta = $("statMetaPill");
    if (meta) meta.textContent = "等待数据";
    return;
  }
  const meta = $("statMetaPill");
  if (meta) meta.textContent = `${profile.columns.length} 列 · ${profile.shape.rows} 行可选`;

  box.innerHTML = "";
  spec.fields.forEach((field) => {
    const wrap = document.createElement("div");
    wrap.className = "stat-field";
    const label = document.createElement("label");
    label.className = "field-label";
    label.setAttribute("for", `statParam_${field.key}`);
    label.textContent = field.label + (field.optional ? "" : "");
    const select = document.createElement("select");
    select.id = `statParam_${field.key}`;
    if (field.kind === "multi") {
      select.multiple = true;
      select.size = Math.min(6, Math.max(3, ui2_statColumns("metric").length));
      select.className = "stat-multi";
    }
    if (field.optional) {
      const placeholder = document.createElement("option");
      placeholder.value = "";
      placeholder.textContent = "（自动选择）";
      select.appendChild(placeholder);
    }
    ui2_statColumns(field.kind === "multi" ? "metric" : field.kind).forEach((col) => {
      const option = document.createElement("option");
      option.value = col;
      option.textContent = col;
      select.appendChild(option);
    });
    if (!field.optional && select.options.length) select.selectedIndex = field.optional ? 0 : 0;
    wrap.appendChild(label);
    wrap.appendChild(select);
    box.appendChild(wrap);
  });
}

function ui2_statCollectParams() {
  const typeSelect = $("statTestType");
  const spec = ui2_STAT_FIELD_SPECS[typeSelect ? typeSelect.value : ""];
  if (!spec) return {};
  const params = {};
  spec.fields.forEach((field) => {
    const select = $(`statParam_${field.key}`);
    if (!select) return;
    if (field.kind === "multi") {
      const picked = Array.from(select.selectedOptions).map((o) => o.value).filter(Boolean);
      if (picked.length) params[field.key] = picked;
    } else if (select.value) {
      params[field.key] = select.value;
    }
  });
  return params;
}

function ui2_statEscapeHtml(value) {
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

function ui2_statFmtP(p) {
  if (p === null || p === undefined) return "—";
  return p < 0.001 ? "< 0.001" : p.toFixed(4);
}

function ui2_statRenderResult(data) {
  const wrap = $("statResultWrap");
  if (!wrap) return;
  const esc = ui2_statEscapeHtml;
  const isRegression = data.test === "linear_regression" || data.test === "logistic_regression";

  let html = `<div class="stat-headline">
    <span class="stat-test-name">${esc(data.test_label)}</span>
    <span class="stat-stars" data-stars="${esc(data.significance)}">${esc(data.significance)}</span>
  </div>`;

  if (isRegression && Array.isArray((data.detail || {}).coefficients)) {
    const cols = data.test === "linear_regression"
      ? ["变量", "系数", "标准误", "t 值", "p 值", "95% CI"]
      : ["变量", "系数", "标准误", "z 值", "p 值", "OR", "95% CI"];
    const rows = data.detail.coefficients.map((c) => {
      if (data.test === "linear_regression") {
        return `<tr><td>${esc(c.name)}</td><td>${c.coef}</td><td>${c.std_err}</td><td>${c.t}</td><td>${ui2_statFmtP(c.p)}</td><td>${Array.isArray(c.ci) ? `[${c.ci[0]}, ${c.ci[1]}]` : "—"}</td></tr>`;
      }
      return `<tr><td>${esc(c.name)}</td><td>${c.coef}</td><td>${c.std_err}</td><td>${c.z}</td><td>${ui2_statFmtP(c.p)}</td><td>${c.odds_ratio}</td><td>${Array.isArray(c.ci) ? `[${c.ci[0]}, ${c.ci[1]}]` : "—"}</td></tr>`;
    }).join("");
    html += `<table class="stat-table stat-coef-table"><thead><tr>${cols.map((c) => `<th>${esc(c)}</th>`).join("")}</tr></thead><tbody>${rows}</tbody></table>`;
    const fitRows = Object.entries(data.detail)
      .filter(([key]) => key !== "coefficients" && key !== "自变量" && key !== "因变量")
      .map(([key, value]) => {
        const text = typeof value === "object" && value !== null ? JSON.stringify(value) : String(value);
        return `<tr><th>${esc(key)}</th><td>${esc(text)}</td></tr>`;
      }).join("");
    html += `<table class="stat-table"><tbody>${fitRows}</tbody></table>`;
  } else {
    const mainRows = [
      ["统计量", `${data.statistic_label ?? "统计量"} = ${data.statistic ?? "—"}`],
      ["自由度 df", data.df ?? "—"],
      ["p 值", ui2_statFmtP(data.p_value)],
      ["显著性", `${data.significance}（${data.significant ? "显著" : "不显著"}）`],
    ];
    if (data.effect_label) {
      mainRows.push(["效应量", `${data.effect_label} = ${data.effect_size ?? "—"}${data.ci ? "" : ""}`]);
    }
    if (Array.isArray(data.ci)) {
      mainRows.push(["95% 置信区间", `[${data.ci[0]}, ${data.ci[1]}]`]);
    }
    mainRows.push(["样本量 n", data.n ?? "—"]);
    if (data.detail && data.detail["列联表"] && Array.isArray(data.detail["列联表"].values)) {
      const table = data.detail["列联表"];
      const head = `<tr><th></th>${table.cols.map((c) => `<th>${esc(c)}</th>`).join("")}</tr>`;
      const body = table.rows.map((r, i) => `<tr><th>${esc(r)}</th>${table.values[i].map((v) => `<td>${v}</td>`).join("")}</tr>`).join("");
      html += `<table class="stat-table stat-cross-table"><thead>${head}</thead><tbody>${body}</tbody></table>`;
      mainRows.push(["列联表规格", `${table.rows.length} 行 × ${table.cols.length} 列`]);
    }
    html += `<table class="stat-table"><tbody>${mainRows
      .map(([k, v]) => `<tr><th>${esc(k)}</th><td>${esc(String(v))}</td></tr>`)
      .join("")}</tbody></table>`;
    const detailRows = Object.entries(data.detail || {})
      .filter(([key]) => key !== "列联表")
      .map(([key, value]) => {
        const text = typeof value === "object" && value !== null ? JSON.stringify(value) : String(value);
        return `<tr><th>${esc(key)}</th><td>${esc(text)}</td></tr>`;
      }).join("");
    if (detailRows) {
      html += `<table class="stat-table stat-detail-table"><tbody>${detailRows}</tbody></table>`;
    }
  }

  if (data.conclusion_hint) {
    html += `<p class="stat-rule-note">${esc(data.conclusion_hint)}</p>`;
  }
  wrap.innerHTML = html;

  const starsPill = $("statStarsPill");
  if (starsPill) {
    starsPill.hidden = false;
    starsPill.textContent = `显著性 ${data.significance}`;
  }
  const enginePill = $("statEnginePill");
  if (enginePill) {
    enginePill.textContent = data.engine === "deepseek" ? "DEEPSEEK 解读" : "规则解读";
  }
  const interpretBox = $("statInterpretBox");
  const interpretText = $("statInterpretText");
  const badge = $("statEngineBadge");
  if (interpretBox && interpretText) {
    interpretBox.hidden = false;
    interpretText.textContent = data.interpretation || data.conclusion_hint || "";
    if (badge) badge.textContent = data.engine === "deepseek" ? "DEEPSEEK" : "RULE";
  }
}

async function ui2_runStat() {
  const btn = $("runStatBtn");
  if (!btn || ui2_state.statBusy) return;
  const csv = ui2_sqlCsvText();
  if (!csv) { showToast("请先载入数据（导入 CSV / 采集 / 样例），再运行统计检验", true); return; }
  const typeSelect = $("statTestType");
  const test = typeSelect ? typeSelect.value : "";
  const params = ui2_statCollectParams();
  ui2_state.statBusy = true;
  btn.disabled = true;
  btn.textContent = "检验中…";
  const started = performance.now();
  try {
    const response = await fetch("/api/v1/stat/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ csv_text: csv, test, params }),
    });
    if (!response.ok) {
      const text = await response.text().catch(() => "");
      throw new Error(ui2_sqlErrorText(text.slice(0, 300)) || `HTTP ${response.status}`);
    }
    const data = await response.json();
    ui2_statRenderResult(data);
    showToast(`${data.test_label}完成 · p ${data.p_value < 0.001 ? "< 0.001" : Number(data.p_value).toFixed(3)} · ${data.significance}`);
  } catch (error) {
    const wrap = $("statResultWrap");
    if (wrap) wrap.innerHTML = `<p class="sql-error">${ui2_statEscapeHtml(error.message)}</p>`;
    const interpretBox = $("statInterpretBox");
    if (interpretBox) interpretBox.hidden = true;
    const starsPill = $("statStarsPill");
    if (starsPill) starsPill.hidden = true;
    showToast("统计检验失败", true);
  } finally {
    const elapsed = Math.round(performance.now() - started);
    const elapsedPill = $("statElapsedPill");
    if (elapsedPill) elapsedPill.textContent = `${elapsed} ms`;
    ui2_state.statBusy = false;
    btn.disabled = false;
    btn.textContent = "运行检验";
  }
}

function ui2_initStats() {
  const typeSelect = $("statTestType");
  if (typeSelect) typeSelect.addEventListener("change", ui2_statBuildFields);
  const btn = $("runStatBtn");
  if (btn) btn.addEventListener("click", ui2_runStat);
  document.addEventListener("keydown", (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
      const stats = $("stats");
      if (stats && btn && document.activeElement && stats.contains(document.activeElement)) {
        event.preventDefault();
        ui2_runStat();
      }
    }
  });
  ui2_statBuildFields();
  // 分析完成后刷新字段下拉（叠加在工作流进度钩子链上）
  const prevUpdateProgress = updateWorkflowProgress;
  updateWorkflowProgress = function (step) {
    prevUpdateProgress.apply(this, arguments);
    if (step >= 3 && currentProfile) ui2_statBuildFields();
  };
}
