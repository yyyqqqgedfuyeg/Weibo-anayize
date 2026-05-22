const totalCountElement = document.getElementById("totalCount");
const dominantSentimentElement = document.getElementById("dominantSentiment");
const topTopicElement = document.getElementById("topTopic");
const pieStatusElement = document.getElementById("pieStatus");
const wordcloudStatusElement = document.getElementById("wordcloudStatus");
const recordsStatusElement = document.getElementById("recordsStatus");
const wordcloudImageElement = document.getElementById("wordcloudImage");
const globalErrorElement = document.getElementById("globalError");
const topicListElement = document.getElementById("topicList");
const recordsBodyElement = document.getElementById("recordsBody");
const jobStatusTextElement = document.getElementById("jobStatusText");
const jobStatusMetaElement = document.getElementById("jobStatusMeta");
const keywordInputElement = document.getElementById("keywordInput");
const pagesInputElement = document.getElementById("pagesInput");
const cookieInputElement = document.getElementById("cookieInput");
const refreshButtonElement = document.getElementById("refreshButton");
const crawlFormElement = document.getElementById("crawlForm");
const uploadFormElement = document.getElementById("uploadForm");

const pieChart = echarts.init(document.getElementById("pieChart"));
const trendChart = echarts.init(document.getElementById("trendChart"));

let currentGranularity = "day";

function showError(message) {
  globalErrorElement.textContent = message;
  globalErrorElement.classList.remove("hidden");
}

function clearError() {
  globalErrorElement.textContent = "";
  globalErrorElement.classList.add("hidden");
}

function setJobStatus(text, meta) {
  jobStatusTextElement.textContent = text;
  jobStatusMetaElement.textContent = meta;
}

async function requestJson(url, options = {}) {
  const response = await fetch(url, options);
  const payload = await response.json();
  if (!response.ok || !payload.success) {
    throw new Error(payload.message || "接口请求失败");
  }
  return payload.data;
}

function renderPie(data) {
  const sortedEntries = [...data.pie_data].sort((left, right) => right.value - left.value);
  pieStatusElement.textContent = `${data.pie_data.length} 个情感类别`;
  dominantSentimentElement.textContent = sortedEntries[0]?.name || "-";
  pieChart.setOption({
    backgroundColor: "transparent",
    tooltip: { trigger: "item" },
    legend: {
      bottom: 0,
      textStyle: { color: "#91a3bf" },
    },
    series: [
      {
        name: "情感占比",
        type: "pie",
        radius: ["40%", "68%"],
        itemStyle: { borderRadius: 4, borderColor: "#0b1220", borderWidth: 2 },
        label: { color: "#e6edf7" },
        data: sortedEntries,
      },
    ],
  });
}

function renderTrend(data) {
  trendChart.setOption({
    backgroundColor: "transparent",
    tooltip: { trigger: "axis" },
    legend: {
      top: 0,
      textStyle: { color: "#91a3bf" },
    },
    grid: {
      left: 42,
      right: 18,
      top: 42,
      bottom: 34,
    },
    xAxis: {
      type: "category",
      data: data.xAxis,
      axisLine: { lineStyle: { color: "#3b4f73" } },
      axisLabel: { color: "#91a3bf" },
    },
    yAxis: {
      type: "value",
      axisLine: { lineStyle: { color: "#3b4f73" } },
      splitLine: { lineStyle: { color: "rgba(145,163,191,0.14)" } },
      axisLabel: { color: "#91a3bf" },
    },
    series: data.series,
  });
}

function renderTopics(topics = []) {
  topicListElement.innerHTML = "";
  if (!topics.length) {
    topicListElement.innerHTML = '<div class="topic-item"><span>暂无主题数据</span><strong>0</strong></div>';
    topTopicElement.textContent = "-";
    return;
  }

  topTopicElement.textContent = topics[0].topic;
  topics.forEach((item) => {
    const row = document.createElement("div");
    row.className = "topic-item";
    row.innerHTML = `<span>${item.topic}</span><strong>${item.count}</strong>`;
    topicListElement.appendChild(row);
  });
}

function sentimentClassName(label) {
  if (label === "正向") {
    return "sentiment-positive";
  }
  if (label === "负向") {
    return "sentiment-negative";
  }
  return "sentiment-neutral";
}

function renderRecords(records = []) {
  recordsBodyElement.innerHTML = "";
  recordsStatusElement.textContent = `${records.length} 条`;
  if (!records.length) {
    recordsBodyElement.innerHTML = '<tr><td colspan="6">暂无数据</td></tr>';
    return;
  }

  records.forEach((record) => {
    const row = document.createElement("tr");
    row.innerHTML = `
      <td>${record.created_at || "-"}</td>
      <td>${record.author || "-"}</td>
      <td><span class="sentiment-tag ${sentimentClassName(record.sentiment_label)}">${record.sentiment_label}</span></td>
      <td>${record.topic || "-"}</td>
      <td class="record-text">${record.text || "-"}</td>
      <td>赞 ${record.likes} / 评 ${record.comments} / 转 ${record.reposts}</td>
    `;
    recordsBodyElement.appendChild(row);
  });
}

async function loadSummary() {
  const data = await requestJson("/api/summary");
  totalCountElement.textContent = data.total_count;
  renderPie(data);
  renderTopics(data.top_topics || []);
}

async function loadTrend(granularity = "day") {
  const data = await requestJson(`/api/trend?granularity=${granularity}`);
  renderTrend(data);
}

async function loadWordcloud() {
  const data = await requestJson("/api/wordcloud");
  wordcloudImageElement.src = data.image_base64;
  wordcloudStatusElement.textContent = "已更新";
}

async function loadRecords() {
  const data = await requestJson("/api/records?limit=12");
  renderRecords(data.records || []);
}

async function loadBootstrap() {
  const data = await requestJson("/api/bootstrap");
  const defaults = data.defaults || {};
  if (defaults.keyword_list?.length) {
    keywordInputElement.value = defaults.keyword_list[0];
  }
  pagesInputElement.value = defaults.search_pages || 3;
  if (!defaults.has_cookie) {
    setJobStatus("等待操作", "未检测到默认 Cookie，在线抓取前需要手动填写");
  }
  renderRecords(data.records || []);
  renderPie(data.summary || { pie_data: [] });
  renderTopics(data.summary?.top_topics || []);
  totalCountElement.textContent = data.summary?.total_count || 0;
}

async function refreshDashboard() {
  clearError();
  try {
    await Promise.all([loadSummary(), loadTrend(currentGranularity), loadWordcloud(), loadRecords()]);
  } catch (error) {
    pieStatusElement.textContent = "加载失败";
    wordcloudStatusElement.textContent = "加载失败";
    recordsStatusElement.textContent = "加载失败";
    showError(error.message);
  }
}

async function bootstrapDashboard() {
  clearError();
  try {
    await loadBootstrap();
    await refreshDashboard();
  } catch (error) {
    showError(error.message);
  }
}

crawlFormElement.addEventListener("submit", async (event) => {
  event.preventDefault();
  clearError();
  setJobStatus("执行中", "正在调用爬虫、分析文本并写入数据库");

  try {
    const payload = {
      keyword: keywordInputElement.value.trim(),
      pages: Number(pagesInputElement.value || 3),
      cookie: cookieInputElement.value.trim(),
      clear_existing: document.getElementById("crawlClearInput").checked,
    };
    const data = await requestJson("/api/pipeline/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    setJobStatus(
      "执行完成",
      `新增 ${data.import_result.inserted_rows} 条，重复 ${data.import_result.duplicate_rows} 条，CSV: ${data.csv_path}`
    );
    await refreshDashboard();
  } catch (error) {
    setJobStatus("执行失败", error.message);
    showError(error.message);
  }
});

uploadFormElement.addEventListener("submit", async (event) => {
  event.preventDefault();
  clearError();
  setJobStatus("执行中", "正在上传 CSV、分析文本并写入数据库");

  try {
    const fileInput = document.getElementById("csvFileInput");
    if (!fileInput.files.length) {
      throw new Error("请选择一个 CSV 文件");
    }
    const formData = new FormData();
    formData.append("file", fileInput.files[0]);
    formData.append("clear_existing", document.getElementById("uploadClearInput").checked ? "true" : "false");

    const data = await requestJson("/api/pipeline/upload-csv", {
      method: "POST",
      body: formData,
    });
    setJobStatus(
      "执行完成",
      `新增 ${data.import_result.inserted_rows} 条，重复 ${data.import_result.duplicate_rows} 条，CSV: ${data.csv_path}`
    );
    fileInput.value = "";
    await refreshDashboard();
  } catch (error) {
    setJobStatus("执行失败", error.message);
    showError(error.message);
  }
});

document.querySelectorAll(".toolbar-button").forEach((button) => {
  button.addEventListener("click", async () => {
    document.querySelectorAll(".toolbar-button").forEach((item) => item.classList.remove("active"));
    button.classList.add("active");
    currentGranularity = button.dataset.granularity;
    try {
      await loadTrend(currentGranularity);
      clearError();
    } catch (error) {
      showError(error.message);
    }
  });
});

refreshButtonElement.addEventListener("click", async () => {
  await refreshDashboard();
});

window.addEventListener("resize", () => {
  pieChart.resize();
  trendChart.resize();
});

bootstrapDashboard();
