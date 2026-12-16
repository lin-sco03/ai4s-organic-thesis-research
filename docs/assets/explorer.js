(() => {
  "use strict";

  const root = document.getElementById("response-explorer");
  const data = window.RESPONSE_DATA;
  if (!root || !data || !Array.isArray(data.groups)) {
    return;
  }

  const groupFilter = document.getElementById("group-filter");
  const amendmentFilter = document.getElementById("amendment-filter");
  const sortOrder = document.getElementById("sort-order");
  const resetButton = document.getElementById("reset-explorer");
  const chartHost = document.getElementById("interactive-chart");
  const summaryHost = document.getElementById("explorer-summary");
  const detailHost = document.getElementById("chart-detail");
  const tableBody = document.getElementById("explorer-table-body");
  const tableCaption = document.getElementById("explorer-table-caption");
  if (![groupFilter, amendmentFilter, sortOrder, resetButton, chartHost, summaryHost, detailHost, tableBody, tableCaption].every(Boolean)) {
    return;
  }

  const groupOrder = [...new Set(data.groups.map((item) => item.outcome_group))];
  const outcomeOrder = [...new Set(data.groups.map((item) => item.outcome))];
  const amendmentOrder = [...new Set(data.groups.map((item) => item.amendment_type))];
  const colorByAmendment = Object.fromEntries(amendmentOrder.map((name, index) => [name, `var(--series-${(index % 2) + 1})`]));
  let selectedKey = null;

  function addOption(select, value, label) {
    const option = document.createElement("option");
    option.value = value;
    option.textContent = label;
    select.appendChild(option);
  }

  addOption(groupFilter, "all", "全部结果域");
  groupOrder.forEach((name) => addOption(groupFilter, name, name));
  addOption(amendmentFilter, "all", "全部肥料类别");
  amendmentOrder.forEach((name) => addOption(amendmentFilter, name, name));

  function keyFor(item) {
    return `${item.outcome_group}||${item.outcome}||${item.amendment_type}`;
  }

  function compactNumber(value, digits = 3) {
    return Number(value).toFixed(digits);
  }

  function signedPercent(value) {
    const numeric = Number(value);
    return `${numeric >= 0 ? "+" : ""}${numeric.toFixed(1)}%`;
  }

  function currentRows() {
    return data.groups.filter((item) => {
      const groupMatch = groupFilter.value === "all" || item.outcome_group === groupFilter.value;
      const amendmentMatch = amendmentFilter.value === "all" || item.amendment_type === amendmentFilter.value;
      return groupMatch && amendmentMatch;
    });
  }

  function orderedOutcomes(rows) {
    const scores = new Map();
    rows.forEach((item) => {
      if (!scores.has(item.outcome)) {
        scores.set(item.outcome, { maxMedian: -Infinity, minMedian: Infinity, n: 0, order: outcomeOrder.indexOf(item.outcome) });
      }
      const score = scores.get(item.outcome);
      score.maxMedian = Math.max(score.maxMedian, item.median_lrr);
      score.minMedian = Math.min(score.minMedian, item.median_lrr);
      score.n += item.n;
    });
    const names = [...scores.keys()];
    if (sortOrder.value === "median-desc") {
      names.sort((a, b) => scores.get(b).maxMedian - scores.get(a).maxMedian);
    } else if (sortOrder.value === "median-asc") {
      names.sort((a, b) => scores.get(a).minMedian - scores.get(b).minMedian);
    } else if (sortOrder.value === "n-desc") {
      names.sort((a, b) => scores.get(b).n - scores.get(a).n);
    } else {
      names.sort((a, b) => scores.get(a).order - scores.get(b).order);
    }
    return names;
  }

  function updateDetail(item) {
    detailHost.replaceChildren();
    if (!item) {
      const empty = document.createElement("p");
      empty.textContent = "当前筛选条件没有可显示的指标。";
      detailHost.appendChild(empty);
      return;
    }
    selectedKey = keyFor(item);
    const values = [
      ["结果域", item.outcome_group],
      ["指标", item.outcome],
      ["肥料类别", item.amendment_type],
      ["观测数 n", String(item.n)],
      ["lnRR 中位数", compactNumber(item.median_lrr)],
      ["中位响应比变化", signedPercent(item.median_response_percent)],
      ["四分位距 Q1–Q3", `${compactNumber(item.q1_lrr)} 至 ${compactNumber(item.q3_lrr)}`],
      ["正响应比例", `${Number(item.positive_percent).toFixed(1)}%`],
    ];
    values.forEach(([label, value]) => {
      const block = document.createElement("div");
      block.className = "detail-item";
      const term = document.createElement("span");
      term.textContent = label;
      const description = document.createElement("strong");
      description.textContent = value;
      block.append(term, description);
      detailHost.appendChild(block);
    });
  }

  function renderTable(rows, outcomes) {
    tableBody.replaceChildren();
    const ordered = outcomes.flatMap((outcome) =>
      amendmentOrder
        .map((amendment) =>
          rows.find((item) => item.outcome === outcome && item.amendment_type === amendment)
        )
        .filter(Boolean)
    );
    tableCaption.textContent = `当前显示 ${ordered.length} 个“指标 × 肥料类别”汇总，共 ${ordered.reduce((sum, item) => sum + item.n, 0)} 条观测。`;
    ordered.forEach((item) => {
      const row = document.createElement("tr");
      row.dataset.key = keyFor(item);
      const values = [
        item.outcome_group,
        item.outcome,
        item.amendment_type,
        String(item.n),
        compactNumber(item.median_lrr),
        `${compactNumber(item.q1_lrr)}–${compactNumber(item.q3_lrr)}`,
        `${Number(item.positive_percent).toFixed(1)}%`,
      ];
      values.forEach((value, index) => {
        const cell = document.createElement("td");
        if (index === 1) {
          const button = document.createElement("button");
          button.type = "button";
          button.className = "row-select";
          button.textContent = value;
          button.addEventListener("click", () => {
            updateDetail(item);
            renderChart(currentRows(), orderedOutcomes(currentRows()), item);
          });
          cell.appendChild(button);
        } else {
          cell.textContent = value;
        }
        row.appendChild(cell);
      });
      tableBody.appendChild(row);
    });
  }

  function niceStep(span) {
    if (span <= 0) return 0.2;
    const raw = span / 5;
    const power = 10 ** Math.floor(Math.log10(raw));
    const fraction = raw / power;
    const nice = fraction <= 1 ? 1 : fraction <= 2 ? 2 : fraction <= 2.5 ? 2.5 : fraction <= 5 ? 5 : 10;
    return nice * power;
  }

  function renderChart(rows, outcomes, preferred) {
    chartHost.replaceChildren();
    if (!rows.length) {
      return;
    }
    const width = Math.max(300, Math.round(chartHost.clientWidth || 860));
    const compact = width < 560;
    const rowHeight = compact ? 54 : 45;
    const labelWidth = compact ? 96 : width < 760 ? 150 : 210;
    const plotLeft = labelWidth + 12;
    const plotRight = width - 20;
    const plotTop = 32;
    const plotBottom = plotTop + outcomes.length * rowHeight + 8;
    const height = plotBottom + 58;
    const allValues = rows.flatMap((item) => [item.q1_lrr, item.q3_lrr, item.median_lrr]);
    let domainMin = Math.min(0, ...allValues);
    let domainMax = Math.max(0, ...allValues);
    const padding = Math.max(0.12, (domainMax - domainMin) * 0.08);
    domainMin -= padding;
    domainMax += padding;
    const x = (value) => plotLeft + ((value - domainMin) / (domainMax - domainMin)) * (plotRight - plotLeft);

    const svgNS = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(svgNS, "svg");
    svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-labelledby", "interactive-chart-title interactive-chart-desc");
    svg.classList.add("response-chart");
    const title = document.createElementNS(svgNS, "title");
    title.id = "interactive-chart-title";
    title.textContent = "有机肥响应的交互式描述图";
    const desc = document.createElementNS(svgNS, "desc");
    desc.id = "interactive-chart-desc";
    desc.textContent = "每行是一个结果指标，点和四分位距横线表示不同肥料类别的原始 lnRR 分布汇总。";
    svg.append(title, desc);

    const step = niceStep(domainMax - domainMin);
    const firstTick = Math.ceil(domainMin / step) * step;
    const ticks = [];
    for (let value = firstTick; value <= domainMax + step * 0.001; value += step) {
      ticks.push(Number(value.toFixed(8)));
    }

    ticks.forEach((tick) => {
      const tx = x(tick);
      const grid = document.createElementNS(svgNS, "line");
      grid.setAttribute("x1", tx);
      grid.setAttribute("x2", tx);
      grid.setAttribute("y1", plotTop - 7);
      grid.setAttribute("y2", plotBottom);
      grid.setAttribute("class", tick === 0 ? "zero-line" : "grid-line");
      svg.appendChild(grid);
      const label = document.createElementNS(svgNS, "text");
      label.setAttribute("x", tx);
      label.setAttribute("y", plotBottom + 22);
      label.setAttribute("text-anchor", "middle");
      label.setAttribute("class", "axis-label");
      label.textContent = Number(tick).toFixed(Math.abs(step) < 1 ? 1 : 0);
      svg.appendChild(label);
    });

    const axisTitle = document.createElementNS(svgNS, "text");
    axisTitle.setAttribute("x", (plotLeft + plotRight) / 2);
    axisTitle.setAttribute("y", height - 12);
    axisTitle.setAttribute("text-anchor", "middle");
    axisTitle.setAttribute("class", "axis-title");
    axisTitle.textContent = "ln(处理 / 对照)";
    svg.appendChild(axisTitle);

    const firstSorted = outcomes
      .flatMap((outcome) => amendmentOrder.map((amendment) => rows.find((item) => item.outcome === outcome && item.amendment_type === amendment)))
      .find(Boolean);
    const firstVisible = preferred || firstSorted || rows[0];
    if (!preferred && (!selectedKey || !rows.some((item) => keyFor(item) === selectedKey))) {
      selectedKey = keyFor(firstVisible);
    }

    outcomes.forEach((outcome, rowIndex) => {
      const yCenter = plotTop + rowIndex * rowHeight + rowHeight / 2 - 3;
      const label = document.createElementNS(svgNS, "text");
      label.setAttribute("x", 4);
      label.setAttribute("y", yCenter + 4);
      label.setAttribute("class", "outcome-label");
      label.textContent = outcome;
      svg.appendChild(label);

      const series = amendmentOrder.map((amendment) => rows.find((item) => item.outcome === outcome && item.amendment_type === amendment)).filter(Boolean);
      series.forEach((item, seriesIndex) => {
        const offset = series.length > 1 ? (seriesIndex === 0 ? -5 : 5) : 0;
        const y = yCenter + offset;
        const stroke = colorByAmendment[item.amendment_type];
        const interactive = document.createElementNS(svgNS, "g");
        interactive.setAttribute("class", "chart-series");
        interactive.setAttribute("tabindex", "0");
        interactive.setAttribute("role", "button");
        interactive.setAttribute("aria-label", `${outcome}，${item.amendment_type}，n=${item.n}，lnRR 中位数 ${compactNumber(item.median_lrr)}，四分位距 ${compactNumber(item.q1_lrr)} 至 ${compactNumber(item.q3_lrr)}`);
        interactive.addEventListener("pointerenter", () => updateDetail(item));
        interactive.addEventListener("focus", () => updateDetail(item));
        interactive.addEventListener("click", () => updateDetail(item));

        const interval = document.createElementNS(svgNS, "line");
        interval.setAttribute("x1", x(item.q1_lrr));
        interval.setAttribute("x2", x(item.q3_lrr));
        interval.setAttribute("y1", y);
        interval.setAttribute("y2", y);
        interval.setAttribute("class", "interval-line");
        interval.setAttribute("style", `stroke:${stroke}`);
        interactive.appendChild(interval);

        const markerX = x(item.median_lrr);
        const targetWidth = Math.max(34, Math.abs(x(item.q3_lrr) - x(item.q1_lrr)) + 18);
        const targetX = Math.min(plotRight - targetWidth, Math.max(plotLeft, markerX - targetWidth / 2));
        const hit = document.createElementNS(svgNS, "rect");
        hit.setAttribute("x", targetX);
        hit.setAttribute("y", y - 9);
        hit.setAttribute("width", targetWidth);
        hit.setAttribute("height", 18);
        hit.setAttribute("class", "chart-hit");
        interactive.appendChild(hit);

        let marker;
        if (item.amendment_type === "FOF") {
          marker = document.createElementNS(svgNS, "path");
          marker.setAttribute("d", `M ${markerX} ${y - 6} L ${markerX + 6} ${y} L ${markerX} ${y + 6} L ${markerX - 6} ${y} Z`);
        } else {
          marker = document.createElementNS(svgNS, "circle");
          marker.setAttribute("cx", markerX);
          marker.setAttribute("cy", y);
          marker.setAttribute("r", 5.5);
        }
        marker.setAttribute("class", "median-marker");
        marker.setAttribute("style", `fill:${stroke}`);
        interactive.appendChild(marker);
        svg.appendChild(interactive);
      });
    });

    chartHost.appendChild(svg);
    const selected = preferred || rows.find((item) => keyFor(item) === selectedKey) || rows[0];
    updateDetail(selected);
  }

  function render() {
    const rows = currentRows();
    const outcomes = orderedOutcomes(rows);
    const observationTotal = rows.reduce((sum, item) => sum + item.n, 0);
    const positiveWeighted = observationTotal
      ? rows.reduce((sum, item) => sum + item.n * item.positive_percent, 0) / observationTotal
      : 0;
    summaryHost.textContent = rows.length
      ? `当前显示 ${outcomes.length} 个指标、${rows.length} 个汇总组、${observationTotal} 条观测；观测加权正响应比例为 ${positiveWeighted.toFixed(1)}%。不同 n 的组按观测数加权。`
      : "当前筛选条件没有可显示的汇总。";
    renderTable(rows, outcomes);
    renderChart(rows, outcomes);
  }

  [groupFilter, amendmentFilter, sortOrder].forEach((control) => control.addEventListener("change", () => {
    selectedKey = null;
    render();
  }));
  resetButton.addEventListener("click", () => {
    groupFilter.value = "all";
    amendmentFilter.value = "all";
    sortOrder.value = "original";
    selectedKey = null;
    render();
  });

  if ("ResizeObserver" in window) {
    let resizeFrame = null;
    new ResizeObserver(() => {
      window.cancelAnimationFrame(resizeFrame);
      resizeFrame = window.requestAnimationFrame(render);
    }).observe(chartHost);
  }
  render();
})();
