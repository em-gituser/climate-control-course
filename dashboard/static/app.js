"use strict";

// These limits mirror ControllerConfig in lib/climate. A test keeps the two in step.
const LIMITS = { temp_setpoint_mc: 24000, rh_limit_permille: 700, co2_limit_ppm: 3000, nh3_limit_ppb: 20000 };
const TEMP_BAND = 2; // degrees either side of the setpoint that count as on target

const MEASUREMENTS = [
  { key: "temp_mc", name: "Temperature", unit: "°C", scale: 1000, digits: 1, colour: "--temp",
    limit: LIMITS.temp_setpoint_mc / 1000, limitName: "setpoint" },
  { key: "rh_permille", name: "Relative humidity", unit: "%", scale: 10, digits: 1, colour: "--rh",
    limit: LIMITS.rh_limit_permille / 10, limitName: "limit" },
  { key: "co2_ppm", name: "CO₂", unit: "ppm", scale: 1, digits: 0, colour: "--co2",
    limit: LIMITS.co2_limit_ppm, limitName: "limit" },
  { key: "nh3_ppb", name: "NH₃", unit: "ppm", scale: 1000, digits: 1, colour: "--nh3",
    limit: LIMITS.nh3_limit_ppb / 1000, limitName: "limit" },
];
const ACTUATORS = [
  { key: "heater", name: "Heater" },
  { key: "fan", name: "Fans" },
  { key: "cooling", name: "Cooling pads" },
].map((a) => ({ ...a, unit: "%", scale: 10, digits: 0, colour: "--command" }));
const SERIES = [...MEASUREMENTS, ...ACTUATORS];
const COLUMNS = ["step", "mode", "heater", "fan", "cooling", "temp_mc", "rh_permille", "co2_ppm", "nh3_ppb"];

const $ = (id) => document.getElementById(id);
const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
const clock = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
const shown = (series, raw) => (raw / series.scale).toFixed(series.digits);

let rows = [];
let status = { state: "connecting", speed: 60, error: "" };
let replay = null; // { rows, timer } while a recording is playing
let charts = [];
let dirty = true;

// ---- cards ----

function buildCards() {
  for (const m of MEASUREMENTS) {
    $("measurements").insertAdjacentHTML("beforeend", `
      <article class="card" data-key="${m.key}">
        <h3><span class="key" style="background: var(${m.colour})"></span>${m.name}</h3>
        <div><span class="value">-</span><span class="unit">${m.unit}</span></div>
        <div class="note trend">&nbsp;</div>
        <div class="badge"><i></i><span></span></div>
      </article>`);
  }
  for (const a of ACTUATORS) {
    $("actuators").insertAdjacentHTML("beforeend", `
      <article class="card" data-key="${a.key}">
        <h3>${a.name}</h3>
        <div><span class="value">-</span><span class="unit">%</span></div>
        <div class="meter" role="presentation"><b style="width: 0"></b></div>
      </article>`);
  }
}

function judge(m, value) {
  if (m.key !== "temp_mc") {
    return value > m.limit ? ["critical", "!", "Over limit"] : ["good", "✓", "Within limit"];
  }
  const error = value - m.limit;
  const text = `${error >= 0 ? "+" : "−"}${Math.abs(error).toFixed(1)} °C from setpoint`;
  if (Math.abs(error) <= TEMP_BAND) return ["good", "✓", `On target, ${text}`];
  return ["warning", "!", `${error > 0 ? "Too warm" : "Too cold"}, ${text}`];
}

function updateCards() {
  const last = rows[rows.length - 1];
  const before = rows[Math.max(0, rows.length - 61)]; // one simulated minute earlier
  for (const s of SERIES) {
    const card = document.querySelector(`.card[data-key="${s.key}"]`);
    card.querySelector(".value").textContent = last ? shown(s, last[s.key]) : "-";
    const meter = card.querySelector(".meter b");
    if (meter) {
      meter.style.width = last ? `${last[s.key] / 10}%` : "0";
      continue;
    }
    const badge = card.querySelector(".badge");
    const trend = card.querySelector(".trend");
    if (!last) {
      badge.hidden = true;
      trend.textContent = " ";
      continue;
    }
    const change = (last[s.key] - before[s.key]) / s.scale;
    const flat = Math.abs(change).toFixed(s.digits) === (0).toFixed(s.digits);
    trend.textContent = flat ? "Steady over the last minute"
      : `${change > 0 ? "▲" : "▼"} ${Math.abs(change).toFixed(s.digits)} ${s.unit} in the last minute`;
    const [level, icon, text] = judge(s, last[s.key] / s.scale);
    badge.hidden = false;
    badge.className = `badge ${level}`;
    badge.querySelector("i").textContent = icon;
    badge.querySelector("span").textContent = text;
  }
}

// ---- charts ----

// A dashed line at the setpoint or limit, labelled at its right-hand end
function limitLine(series) {
  return (u) => {
    const { ctx, bbox } = u;
    const y = Math.round(u.valToPos(series.limit, "y", true));
    const ratio = devicePixelRatio;
    ctx.save();
    ctx.strokeStyle = ctx.fillStyle = css("--ink-2");
    ctx.lineWidth = 1.5 * ratio;
    ctx.setLineDash([6 * ratio, 4 * ratio]);
    ctx.beginPath();
    ctx.moveTo(bbox.left, y);
    ctx.lineTo(bbox.left + bbox.width, y);
    ctx.stroke();
    ctx.font = `${11 * ratio}px system-ui, sans-serif`;
    ctx.textAlign = "right";
    ctx.textBaseline = "bottom";
    ctx.fillText(`${series.limitName} ${series.limit} ${series.unit}`, bbox.left + bbox.width, y - 3 * ratio);
    ctx.restore();
  };
}

function yRange(series) {
  if (series.limit === undefined) return () => [0, 100];
  return (u, low, high) => {
    const bottom = Math.min(low ?? series.limit, series.limit);
    const top = Math.max(high ?? series.limit, series.limit);
    const room = (top - bottom) * 0.15 || 1;
    return [Math.max(0, bottom - room), top + room];
  };
}

function buildCharts() {
  for (const chart of charts) chart.plot.destroy();
  $("measurement-charts").replaceChildren();
  $("actuator-charts").replaceChildren();
  charts = SERIES.map((series) => {
    const box = document.createElement("div");
    box.className = "chart";
    box.innerHTML = `<h3>${series.name} (${series.unit})</h3>`;
    $(series.limit === undefined ? "actuator-charts" : "measurement-charts").append(box);
    const axis = {
      stroke: css("--ink-2"),
      grid: { stroke: css("--grid"), width: 1 },
      ticks: { stroke: css("--axis"), width: 1 },
    };
    const plot = new uPlot({
      width: Math.max(200, box.clientWidth - 16),
      height: series.limit === undefined ? 150 : 200,
      cursor: { sync: { key: "house" }, y: false },
      scales: { x: { time: false }, y: { range: yRange(series) } },
      axes: [
        { ...axis, values: (u, ticks) => ticks.map(clock), space: 60 },
        { ...axis, size: 48 },
      ],
      series: [
        { label: "Time", value: (u, v) => (v == null ? "-" : clock(v)) },
        { label: series.name, stroke: css(series.colour), width: 2, points: { show: false },
          value: (u, v) => (v == null ? "-" : `${v.toFixed(series.digits)} ${series.unit}`) },
      ],
      hooks: series.limit === undefined ? {} : { draw: [limitLine(series)] },
    }, [[], []], box);
    return { series, box, plot };
  });
  dirty = true;
}

function updateCharts() {
  const time = rows.map((row) => row.step);
  for (const { series, plot } of charts) {
    plot.setData([time, rows.map((row) => row[series.key] / series.scale)]);
  }
}

// ---- status, table and drawing ----

const STATE_NAMES = {
  connecting: "Connecting", starting: "Starting simulator", running: "Running", paused: "Paused",
  finished: "Finished", error: "Failed", offline: "No live simulation", replay: "Playing recording",
};

function updateStatus() {
  const last = rows[rows.length - 1];
  const state = replay ? "replay" : status.state;
  $("state").textContent = replay && replay.paused ? "Recording paused" : STATE_NAMES[state] || state;
  $("clock").textContent = last ? clock(last.step) : "0:00";
  $("mode").textContent = !last ? "-" : last.mode === "auto" ? "✓ Automatic" : "⚠ Safe mode";
  const paused = replay ? replay.paused : status.state === "paused";
  $("pause").textContent = paused ? "Resume" : "Pause";
  const live = !replay && !["connecting", "offline"].includes(status.state);
  $("pause").disabled = !(replay || (live && ["starting", "running", "paused"].includes(status.state)));
  $("restart").disabled = !(replay || live);
  $("speed").disabled = !(replay || live);
  if (!replay && live) $("speed").value = String(status.speed);
  $("save").hidden = !live;
  $("live").hidden = !replay;
}

function updateTable() {
  if (!$("table").closest("details").open) return;
  const picked = rows.filter((row, i) => row.step % 60 === 0 || i === 0 || i === rows.length - 1);
  const head = ["Time", ...SERIES.map((s) => `${s.name} (${s.unit})`), "Mode"];
  $("table").innerHTML =
    `<tr>${head.map((h) => `<th scope="col">${h}</th>`).join("")}</tr>` +
    picked.map((row) =>
      `<tr><td>${clock(row.step)}</td>${SERIES.map((s) => `<td>${shown(s, row[s.key])}</td>`).join("")}` +
      `<td>${row.mode === "auto" ? "auto" : "safe"}</td></tr>`).join("");
}

function draw() {
  if (dirty) {
    dirty = false;
    updateStatus();
    updateCards();
    updateCharts();
    updateTable();
  }
  requestAnimationFrame(draw);
}

function say(text) {
  $("message").textContent = text;
  $("message").hidden = !text;
}

// ---- recordings ----

function parseRecording(text) {
  const [header, ...lines] = text.trim().split(/\r?\n/);
  if (header !== COLUMNS.join(",")) throw new Error("This is not a run.csv from the simulator.");
  if (!lines.length) throw new Error("The recording has no rows.");
  return lines.map((line, i) => {
    const fields = line.split(",");
    const row = Object.fromEntries(COLUMNS.map((name, k) => [name, name === "mode" ? fields[k] : Number(fields[k])]));
    const bad = fields.length !== COLUMNS.length || !["auto", "safe"].includes(row.mode) ||
      COLUMNS.some((name) => name !== "mode" && !Number.isInteger(row[name]));
    if (bad) throw new Error(`Line ${i + 2} of the recording is damaged.`);
    return row;
  });
}

function playRecording(all) {
  stopRecording();
  rows = [];
  replay = { all, paused: false };
  let owed = 0;
  replay.timer = setInterval(() => {
    if (replay.paused || rows.length >= all.length) return;
    const speed = Number($("speed").value);
    owed += speed ? speed / 10 : all.length;
    const take = Math.floor(owed);
    owed -= take;
    if (take) {
      rows = all.slice(0, rows.length + take);
      dirty = true;
    }
  }, 100);
  dirty = true;
}

function stopRecording() {
  if (replay) clearInterval(replay.timer);
  replay = null;
}

// ---- live feed ----

let liveRows = [];
let feed = null;

function connect() {
  if (location.protocol === "file:") {
    status = { state: "offline", speed: 60, error: "" };
    return;
  }
  feed = new EventSource("events");
  feed.addEventListener("reset", () => {
    liveRows = [];
    if (!replay) rows = [];
    dirty = true;
  });
  feed.addEventListener("rows", (event) => {
    liveRows.push(...JSON.parse(event.data));
    if (!replay) rows = liveRows;
    dirty = true;
  });
  feed.addEventListener("status", (event) => {
    status = JSON.parse(event.data);
    if (!replay) say(status.error);
    dirty = true;
  });
  feed.onerror = () => {
    status = { ...status, state: "offline" };
    dirty = true;
  };
}

async function control(body) {
  const reply = await fetch("control", {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  }).catch(() => null);
  say(reply && reply.ok ? "" : "The simulation server did not accept that command.");
}

// ---- controls ----

$("pause").addEventListener("click", () => {
  if (replay) {
    replay.paused = !replay.paused;
    dirty = true;
  } else {
    control({ action: status.state === "paused" ? "resume" : "pause" });
  }
});
$("restart").addEventListener("click", () => (replay ? playRecording(replay.all) : control({ action: "restart" })));
$("speed").addEventListener("change", () => {
  if (!replay) control({ action: "speed", speed: Number($("speed").value) });
});
$("open").addEventListener("change", async () => {
  const [file] = $("open").files;
  if (!file) return;
  try {
    playRecording(parseRecording(await file.text()));
    say("");
  } catch (problem) {
    say(problem.message);
  }
  $("open").value = "";
});
$("live").addEventListener("click", () => {
  stopRecording();
  rows = liveRows;
  say(status.error);
  dirty = true;
});
$("table").closest("details").addEventListener("toggle", () => { dirty = true; });

buildCards();
buildCharts();
new ResizeObserver(() => {
  for (const { box, plot } of charts) {
    const width = Math.max(200, box.clientWidth - 16);
    if (width !== plot.width) plot.setSize({ width, height: plot.height });
  }
}).observe(document.querySelector("main"));
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", buildCharts);
connect();
requestAnimationFrame(draw);
