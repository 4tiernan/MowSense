// Runs the built bundle in an installed Chrome or Edge, with Home Assistant mocked.
// Nothing is downloaded. Set CHROME_PATH if the browser is somewhere else, and
// SCREENSHOTS to a folder to keep a picture of every page.
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { mkdir, mkdtemp, readFile, rm, writeFile } from "node:fs/promises";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { fileURLToPath } from "node:url";

const PAGES = ["overview", "zones", "camera", "passages", "occupancy", "schedule", "history", "settings"];
const DESKTOP = { width: 1280, height: 900 };
const MOBILE = { width: 390, height: 844, mobile: true };
const BROWSERS = [
  process.env.CHROME_PATH,
  "C:/Program Files/Google/Chrome/Application/chrome.exe",
  "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
  "/usr/bin/google-chrome",
  "/usr/bin/chromium",
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
];
const here = (path) => fileURLToPath(new URL(path, import.meta.url));
const FILES = {
  "/": ["page.html", "text/html"],
  "/mock.js": ["mock.js", "text/javascript"],
  "/fixtures.json": ["fixtures.json", "application/json"],
  "/mowsense-panel.js": ["../../custom_components/mowsense/frontend/mowsense-panel.js", "text/javascript"],
};
const LAWN = `<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="480"><rect width="1600" height="480" fill="#4a4"/></svg>`;

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
let server, browser, profile, socket, origin;
let problems = [];
let lastId = 0;
const waiting = new Map();

function send(method, params = {}) {
  const id = ++lastId;
  socket.send(JSON.stringify({ id, method, params }));
  return new Promise((resolve, reject) => waiting.set(id, { resolve, reject }));
}

function onMessage({ data }) {
  const { id, method, params, result, error } = JSON.parse(data);
  if (id) {
    const { resolve, reject } = waiting.get(id);
    waiting.delete(id);
    if (error) reject(new Error(error.message));
    else resolve(result);
  } else if (method === "Runtime.exceptionThrown") {
    problems.push(params.exceptionDetails.exception?.description ?? params.exceptionDetails.text);
  } else if (method === "Runtime.consoleAPICalled" && ["error", "warning", "assert"].includes(params.type)) {
    problems.push(params.args.map((arg) => arg.value ?? arg.description).join(" "));
  } else if (method === "Log.entryAdded" && params.entry.level === "error") {
    problems.push(`${params.entry.text} ${params.entry.url ?? ""}`);
  }
}

/** Run an expression in the page. ``$`` finds elements inside every component. */
async function run(expression) {
  const source = `(async () => {
    const roots = () => {
      const found = [document];
      for (const root of found) for (const item of root.querySelectorAll("*")) if (item.shadowRoot) found.push(item.shadowRoot);
      return found;
    };
    const $$ = (selector) => roots().flatMap((root) => [...root.querySelectorAll(selector)]);
    const $ = (selector) => $$(selector)[0];
    const button = (text, within) => [...(within ? within.querySelectorAll("button") : $$("button"))].find((item) => item.textContent.trim() === text);
    const field = (label) => {
      const found = $$("label").find((item) => item.textContent.trim().startsWith(label));
      return found?.querySelector("input") ?? found?.getRootNode().getElementById(found.htmlFor);
    };
    const enter = (label, value, type = "input") => {
      const item = field(label);
      item.value = value;
      item.dispatchEvent(new Event(type, { bubbles: true }));
    };
    const text = () => $("mowsense-panel").shadowRoot.querySelector("main > *").shadowRoot?.textContent ?? "";
    const sent = (type) => mock.calls.filter((call) => call.type === "mowsense/" + type);
    const result = await (${expression});
    return result instanceof Node ? true : result;
  })()`;
  const { result, exceptionDetails } = await send("Runtime.evaluate", {
    expression: source,
    awaitPromise: true,
    returnByValue: true,
  });
  if (exceptionDetails) throw new Error(exceptionDetails.exception?.description ?? exceptionDetails.text);
  return result.value;
}

async function until(expression, what = expression) {
  for (let i = 0; i < 100; i++) {
    if (await run(expression)) return;
    await sleep(30);
  }
  throw new Error(`Never happened: ${what}. ${problems.join("\n")}`);
}

async function open(page, query = "", size = DESKTOP) {
  problems = [];
  await send("Emulation.setDeviceMetricsOverride", { deviceScaleFactor: 1, mobile: false, ...size });
  await send("Page.navigate", { url: `${origin}/?path=/${page}&${query}` });
  await until(`window.mock?.panel?.shadowRoot?.querySelector("main > mowsense-${page}")?.shadowRoot?.querySelector(".stack")`, `${page} is shown`);
  await sleep(120);
}

const click = (expression) => run(`(${expression}).click()`);

async function mouse(type, x, y) {
  await send("Input.dispatchMouseEvent", { type, x, y, button: "left", buttons: type === "mouseReleased" ? 0 : 1, clickCount: 1 });
}

before(async () => {
  const path = BROWSERS.find((item) => item && existsSync(item));
  assert.ok(path, "No Chrome or Edge was found. Set CHROME_PATH.");
  server = createServer(async (request, response) => {
    const { pathname } = new URL(request.url, "http://localhost");
    const [file, type] = FILES[pathname] ?? [];
    if (pathname.startsWith("/api/mowsense/")) {
      response.writeHead(200, { "Content-Type": "image/svg+xml" }).end(LAWN);
    } else if (file) {
      response.writeHead(200, { "Content-Type": type }).end(await readFile(here(file)));
    } else {
      response.writeHead(404).end();
    }
  });
  await new Promise((resolve) => server.listen(0, "localhost", resolve));
  origin = `http://localhost:${server.address().port}`;
  profile = await mkdtemp(join(process.env.BROWSER_PROFILES ?? tmpdir(), "mowsense-test-"));
  const flags = ["--headless=new", "--remote-debugging-port=0", "--no-first-run", "--disable-extensions"];
  if (process.env.CI) flags.push("--no-sandbox");
  browser = spawn(path, [...flags, `--user-data-dir=${profile}`, "about:blank"], { stdio: ["ignore", "ignore", "pipe"] });
  let output = "";
  browser.stderr.on("data", (data) => (output = (output + data).slice(-2000)));
  const portFile = join(profile, "DevToolsActivePort");
  // The first start on a busy CI machine can take much longer than 10 seconds.
  let port;
  for (const end = Date.now() + 45000; !port && Date.now() < end && browser.exitCode === null; await sleep(50)) {
    const [line, path] = (await readFile(portFile, "utf8").catch(() => "")).split("\n");
    if (path) port = line; // both lines are written
  }
  assert.ok(port, `The browser did not start (exit code ${browser.exitCode}): ${output.replaceAll("\n", " | ")}`);
  const targets = await (await fetch(`http://localhost:${port}/json`)).json();
  socket = new WebSocket(targets.find((item) => item.type === "page").webSocketDebuggerUrl);
  socket.onmessage = onMessage;
  await new Promise((resolve, reject) => Object.assign(socket, { onopen: resolve, onerror: reject }));
  await Promise.all(["Page", "Runtime", "Log"].map((domain) => send(`${domain}.enable`)));
});

after(async () => {
  if (socket?.readyState === WebSocket.OPEN) {
    send("Browser.close").catch(() => {});
    await Promise.race([new Promise((resolve) => browser.once("exit", resolve)), sleep(5000)]);
  }
  browser?.kill();
  socket?.close();
  server?.closeAllConnections();
  server?.close();
  if (profile) await rm(profile, { recursive: true, force: true, maxRetries: 10, retryDelay: 200 });
});

const WIDTH_CHECK = `(() => {
  const wide = $$("*").filter((item) => {
    if (item.closest("nav, .large, .hidden, svg, option, select")) return false;
    const box = item.getBoundingClientRect();
    return box.width && box.right > innerWidth + 1;
  });
  return [document.documentElement.scrollWidth > innerWidth, ...wide.slice(0, 3).map((item) => item.outerHTML.slice(0, 120))].filter(Boolean);
})()`;

for (const [label, size] of [["desktop", DESKTOP], ["mobile", MOBILE]]) {
  for (const query of ["", "dark", "visitor", "empty"]) {
    test(`every page renders: ${label} ${query || "light"}`, async () => {
      for (const page of PAGES) {
        await open(page, query, size);
        assert.deepEqual(problems, [], page);
        assert.ok((await run("text().trim().length")) > 40, `${page} is not empty`);
        assert.doesNotMatch(await run("text()"), /undefined|NaN|\[object/, page);
        assert.deepEqual(await run(WIDTH_CHECK), [], `${page} fits the width`);
        if (query === "visitor") {
          assert.equal(await run(`$$("fieldset").every((item) => item.closest("fieldset:disabled") || item.disabled)`), true, page);
          const buttons = await run(`$$("button").filter((item) => !item.closest("header, fieldset:disabled")).map((item) => item.textContent.trim())`);
          const allowed = /^(|Front lawn|Back lawn .*|Side gate|Kids|Obstacle checks|Decision log|Dataset|Refresh|Show more)$/;
          assert.deepEqual(buttons.filter((text) => !allowed.test(text)), [], page);
        }
        if (process.env.SCREENSHOTS) {
          const { contentSize } = await send("Page.getLayoutMetrics").then((m) => ({ contentSize: m.cssContentSize }));
          const clip = { x: 0, y: 0, width: size.width, height: Math.min(contentSize.height, 4000), scale: 1 };
          const { data } = await send("Page.captureScreenshot", { clip, captureBeyondViewport: true });
          await mkdir(process.env.SCREENSHOTS, { recursive: true });
          await writeFile(join(process.env.SCREENSHOTS, `${page}-${label}-${query || "light"}.png`), data, "base64");
        }
      }
    });
  }
}

test("pages open from the tabs, and the menu opens on phones", async () => {
  await open("overview", "", MOBILE);
  await click(`$("[aria-label='Open the sidebar']")`);
  assert.equal(await run("mock.toggled"), 1);
  for (const [title, name] of [["Zones", "zones"], ["Settings", "settings"], ["Overview", "overview"]]) {
    await click(`button("${title}", $("nav"))`);
    await until(`$("mowsense-${name}")`);
    assert.equal(await run("location.pathname"), `/mowsense/${name}`);
  }
  assert.deepEqual(problems, []);
});

test("warnings of the spec are shown", async () => {
  await open("zones");
  assert.ok(await run(`$("[data-hint=growth-target]") && $("[data-hint=partial]")`));
  assert.match(await run("text()"), /Dormant winter turf/);
  await open("settings");
  assert.match(await run(`$("[data-hint=manual-dock]").textContent`), /battery sensor/);
  await open("camera");
  assert.ok(await run(`$("[data-hint=references]") && $("[data-hint=mismatched]")`));
  await open("passages");
  assert.ok(await run(`$("[data-hint=unavailable]")`));
  assert.match(await run(`$("[data-hint=charging]").textContent`), /3 hours/);
  await run(`enter("Passage", "stay_closed", "change")`);
  await until(`$("[data-hint=charging]").textContent.includes("may hit")`);
  await run(`enter("Passage", "open_before_departure", "change")`);
  await until(`$("[data-hint=charging]").textContent.includes("must be below")`);
  await open("overview");
  assert.match(await run("text()"), /Just Mow does not open a gate/);
  assert.match(await run("text()"), /Dry run is on/);
});

test("Just Mow and Bypass All Checks ask first", async () => {
  await open("overview");
  for (const [label, confirm, action] of [
    ["Just Mow", "Just Mow", "just_mow"],
    ["Force mow: bypass all checks", "Mow", "force_mow_bypass_all"],
  ]) {
    const start = `button("${label}", $("[data-zone=front]"))`;
    await until(`!${start}.disabled`);
    await click(start);
    await until(`$("dialog")?.open`);
    assert.equal(await run(`sent("zone/action").length`), 0);
    await click(`button("Cancel", $("dialog"))`);
    await until(`!$("dialog")`);
    assert.equal(await run(`sent("zone/action").length`), 0);
    await click(start);
    await until(`$("dialog")?.open`);
    await click(`button("${confirm}", $("dialog"))`);
    await until(`sent("zone/action").length === 1`);
    assert.deepEqual(await run(`sent("zone/action")[0]`), { type: "mowsense/zone/action", zone_id: "front", action });
    await run("mock.calls.length = 0");
  }
  // A zone without a start action offers no mow.
  assert.equal(await run(`button("Just Mow", $("[data-zone=back]")).disabled`), true);
  assert.deepEqual(problems, []);
});

test("alerts, holds and manual mows can be answered", async () => {
  await open("overview");
  await click(`button("Skip Today", $("[data-alert]"))`);
  await until(`sent("alert/action").length`);
  assert.equal(await run(`sent("alert/action")[0].action`), "skip_today");
  await until(`$(".toast")?.textContent.includes("Skipped for today")`);
  await click(`button("Mow Anyway", $("[data-alert]"))`);
  await until(`$("dialog")?.open`);
  await click(`button("Cancel", $("dialog"))`);
  await click(`button("Resume")`);
  await until(`sent("session/resume").length`);
  await until(`!button("Front lawn").disabled`);
  await click(`button("Front lawn")`);
  await until(`sent("zone/action").length`);
  assert.equal(await run(`sent("zone/action")[0].run_id`), "run");
  assert.deepEqual(problems, []);
});

test("a refused switch goes back", async () => {
  await open("overview");
  await run(`mock.failures["switch/set"] = { code: "x", message: "No start action." }`);
  await click(`field("Automatic mowing")`);
  await until(`$(".toast.bad")?.textContent.includes("No start action")`);
  assert.equal(await run(`field("Automatic mowing").checked`), true);
});

test("a form sends what was edited and shows the server's answer at the field", async () => {
  await open("zones");
  await run(`enter("Typical duration", "4")`);
  await run(`enter("Typical duration", "45.")`);
  await until(`$(".savebar")`);
  assert.equal(await run(`field("Typical duration").value`), "45.");
  await run(`mock.failures["zone/save"] = { code: "invalid_format", message: "typical_duration_min: must be at most 30" }`);
  await click(`button("Save")`);
  await until(`$(".savebar .wrong")`);
  assert.equal(await run(`field("Typical duration").getAttribute("aria-invalid")`), "true");
  await run(`delete mock.failures["zone/save"]`);
  await click(`button("Save")`);
  await until(`!$(".savebar")`);
  assert.deepEqual(await run(`sent("zone/save").at(-1)`), {
    type: "mowsense/zone/save",
    item_id: "front",
    changes: { typical_duration_min: 45 },
  });
  // Broken input stays on the page.
  await run(`enter("Typical duration", "abc")`);
  await run(`enter("Home Assistant actions", "a: [1")`);
  await click(`button("Save")`);
  await until(`$(".savebar .wrong")`);
  assert.equal(await run(`sent("zone/save").length`), 2);
  // Leaving asks first.
  await click(`button("Settings", $("nav"))`);
  await until(`$("dialog")?.open`);
  await click(`button("Cancel", $("dialog"))`);
  assert.ok(await run(`$("mowsense-zones")`));
  await click(`button("Discard")`);
  await until(`!$(".savebar")`);
  assert.equal(await run(`field("Typical duration").value`), "45");
  assert.match(await run(`field("Home Assistant actions").value`), /script\.mow/);
  assert.deepEqual(problems, []);
});

test("a preset fills in the turf values, and a new zone gets one", async () => {
  await open("zones");
  await run(`enter("Grass type", "kikuyu", "change")`);
  await until(`field("Target cut height").value === "45"`);
  await click(`button("Discard")`);
  await until(`field("Target cut height").value === "65"`);
  assert.equal(await run(`field("Grass type").value`), "cool_season_mix");
  await click(`button("Add a zone")`);
  await until(`button("Add zone")`);
  await run(`enter("Name", "Side")`);
  await click(`button("Add zone")`);
  await until(`sent("zone/save").length`);
  const { changes, item_id: id } = await run(`sent("zone/save")[0]`);
  assert.equal(id, undefined);
  assert.equal(changes.turf.target_cut_height_mm, 65);
  await until(`button("Side")?.getAttribute("aria-pressed") === "true"`);
  assert.deepEqual(problems, []);
});

test("values are converted for people who use inches", async () => {
  await open("zones", "us");
  assert.equal(await run(`field("Target cut height").value`), "2.56");
  await run(`enter("Target cut height", "3")`);
  await click(`button("Save")`);
  await until(`sent("zone/save").length`);
  assert.equal(await run(`sent("zone/save")[0].changes.turf.target_cut_height_mm`), 76.2);
});

for (const size of [DESKTOP, MOBILE]) {
  test(`an area can be drawn at ${size.width} px`, async () => {
    await open("camera", "", size);
    await until(`$(".drawing img")?.complete`);
    await click(`button("Clear")`);
    await run(`$(".drawing").scrollIntoView({ block: "center" })`);
    const box = await run(`(({ left, top, width, height }) => ({ left, top, width, height }))($(".drawing").getBoundingClientRect())`);
    assert.ok(Math.abs(box.width / box.height - 16 / 9) < 0.02, "keeps the shape of the picture");
    const at = ([x, y]) => [box.left + x * box.width, box.top + y * box.height];
    const tap = async (point) => {
      await mouse("mousePressed", ...at(point));
      await mouse("mouseReleased", ...at(point));
      await sleep(40);
    };
    for (const point of [[0.2, 0.2], [0.8, 0.2], [0.8, 0.8]]) await tap(point);
    await until(`$$(".handle").length === 3`);
    await mouse("mousePressed", ...at([0.8, 0.8]));
    await mouse("mouseMoved", ...at([0.7, 0.7]));
    await mouse("mouseMoved", ...at([0.5, 0.9]));
    await mouse("mouseReleased", ...at([0.5, 0.9]));
    await sleep(60);
    assert.equal(await run(`$$(".handle").length`), 3, "dragging adds no point");
    await click(`button("Preview mask")`);
    await until(`$(".preview")`);
    await click(`button("Save")`);
    await until(`sent("zone/save").length`);
    const { polygon } = await run(`sent("zone/save")[0].changes`);
    const wanted = [[0.2, 0.2], [0.8, 0.2], [0.5, 0.9]];
    assert.equal(polygon.length, 3);
    polygon.forEach((point, i) => point.forEach((value, axis) => assert.ok(Math.abs(value - wanted[i][axis]) < 0.02, JSON.stringify(polygon))));
    await click(`button("Undo")`);
    await until(`button("Save")`);
    assert.deepEqual(problems, []);
  });
}

test("Test Vision Now shows its progress and can be cancelled", async () => {
  await open("camera");
  await click(`button("Test Vision Now")`);
  for (const [state, pattern] of [["queued", /Queued/], ["running", /Running/]]) {
    await run(`mock.testEvents({ state: "${state}" })`);
    await until(`$("[data-test=${state}]")`);
    assert.match(await run(`$("[data-test]").textContent`), pattern);
  }
  await run(`mock.testEvents(mock.fixtures["vision/test"])`);
  await until(`$("[data-test=done]")`);
  assert.match(await run(`$("[data-test]").textContent`), /Not clear\s*\(91%\): garden hose/);
  await until(`mock.calls.some((call) => call.of === "mowsense/vision/test")`);
  await run("mock.calls.length = 0");
  await click(`button("Test Vision Now")`);
  await click(`button("Cancel")`);
  await until(`mock.calls.some((call) => call.of === "mowsense/vision/test")`);
  assert.deepEqual(problems, []);
});

test("passages, rules and blockouts can be added", async () => {
  await open("passages");
  await click(`button("Open")`);
  await until(`$(".toast")?.textContent.includes("Simulated")`);
  await click(`$$("button").find((item) => item.textContent.includes("+ Add"))`);
  await until(`field("Name").value === ""`);
  await run(`enter("Name", "Back door")`);
  await run(`enter("Cover", "cover.gate", "change")`);
  await click(`button("Save")`);
  await until(`button("Back door")?.getAttribute("aria-pressed") === "true"`);
  const passage = await run(`sent("passage/save")[0]`);
  assert.equal(passage.item_id, undefined);
  assert.equal("id" in passage.changes, false);
  assert.equal(passage.changes.charging, "keep_open");

  await open("occupancy");
  await run(`enter("The mower should", "dock", "change")`);
  await click(`button("Save")`);
  await until(`sent("occupancy/save").length`);
  assert.deepEqual(await run(`sent("occupancy/save")[0].changes`), { action: "dock", go_to_action_id: null });

  await open("schedule");
  const before = await run(`$$(".bar.blockout").length`);
  await click(`button("Add a blockout")`);
  await until(`$$("[data-blockout]").length === 2`);
  await run(`[...$$("[data-blockout]")[1].querySelectorAll("input[type=checkbox]")][2].click()`);
  await until(`$$(".bar.blockout").length === ${before + 1}`, "the week shows the new blockout");
  await click(`button("Save")`);
  await until(`sent("config/update").length`);
  assert.deepEqual(await run(`Object.keys(sent("config/update")[0].changes)`), ["blockouts"]);
  assert.equal(await run(`sent("zone/save").length`), 0);
  assert.deepEqual(problems, []);
});

test("history has pictures, feedback and the log", async () => {
  await open("history");
  await until(`$$("mowsense-image").length === 2`);
  await click(`button("Correct, clear", $("[data-snapshot=snap1]"))`);
  await until(`sent("history/feedback").length`);
  assert.equal(await run(`sent("history/feedback")[0].snapshot_id`), "snap1");
  await until(`!button("Correct, clear")`);
  await click(`button("Show more")`);
  await until(`sent("history/list").some((call) => call.before === "snap1")`);
  await click(`button("Decision log")`);
  await until(`text().includes("Start rejected")`);
  assert.match(await run("text()"), /Lawn is too wet, Raining/);
  await click(`button("Dataset")`);
  await until(`$("[data-item]")`);
  assert.deepEqual(problems, []);
});

test("settings find models and send only their section", async () => {
  await open("settings");
  await click(`button("Find models")`);
  await until(`$$("option").some((item) => item.value === "mystery-model")`);
  assert.equal(await run(`$$("option").some((item) => item.value === "text-only")`), false);
  await run(`enter("Source", "open_meteo", "change")`);
  await until(`$("[data-hint=open-meteo]")`);
  await run(`enter("Recharge threshold", "25")`);
  await click(`button("Save")`);
  await until(`sent("config/update").length`);
  const { changes } = await run(`sent("config/update")[0]`);
  assert.deepEqual(Object.keys(changes).sort(), ["mower", "weather"]);
  assert.equal("id" in changes.mower, false);
  assert.deepEqual(problems, []);
});

test("new data arrives while a page is open", async () => {
  await open("overview");
  await run(`mock.events({ overview: { ...mock.fixtures.subscribe.overview, alerts: [], session: null } })`);
  await until(`!$("[data-alert]") && text().includes("No mow is active")`);
  await run(`mock.events({ overview: null })`);
  await until(`$("mowsense-panel").shadowRoot.textContent.includes("MowSense is not running")`);
  assert.deepEqual(problems, []);
});

test("a new zone leads to its start action, which can press a button", async () => {
  await open("zones", "empty");
  await until(`button("Add zone")`);
  await run(`enter("Name", "Side")`);
  await click(`button("Add zone")`);
  await until(`$("mowsense-zones").shadowRoot.activeElement?.id === "way"`, "the cursor is in the start action");
  assert.ok(await run(`(({ top }) => top > 0 && top < innerHeight / 2)($("#start_action").getBoundingClientRect())`), "it is in view");
  await run(`enter("Button", "input_button.mow_side", "change")`);
  await click(`button("Save")`);
  await until(`sent("zone/save").length === 2`);
  assert.deepEqual(await run(`sent("zone/save")[1].changes`), {
    start_action: [{ action: "input_button.press", target: { entity_id: "input_button.mow_side" } }],
  });
  await run(`enter("How does the mower", "yaml", "change")`);
  await until(`field("Home Assistant actions")?.value.includes("input_button.press")`);
  assert.match(await run("text()"), /lawn_mower\.start_mowing/);
  assert.deepEqual(problems, []);
});

test("the overview leads to a missing start action and updates every zone", async () => {
  await open("overview");
  assert.match(await run(`$("[data-calculated]").textContent`), /calculated:\s+Wed.*12:00/);
  await click(`button("Update all zones now")`);
  await until(`sent("evaluate").length === 1`);
  await click(`button("Set the start action", $("[data-zone=back]"))`);
  await until(`$("mowsense-zones")?.shadowRoot.activeElement?.id === "way"`);
  assert.equal(await run(`button("Back lawn behind the very long garden shed").getAttribute("aria-pressed")`), "true");
  assert.ok(await run(`$("[data-next]")`));
  assert.deepEqual(problems, []);
});

test("entities are searched in a list that is always current", async () => {
  await open("settings");
  const picker = `field("Battery sensor")`;
  const type = (text) => run(`(() => {
    const input = ${picker}.shadowRoot.querySelector("input");
    input.focus();
    input.value = ${JSON.stringify(text)};
    input.dispatchEvent(new Event("input", { bubbles: true, composed: true }));
  })()`);
  const options = `[...${picker}.shadowRoot.querySelectorAll("[role=option]")]`;
  await type("battery MOWER");
  await until(`${options}.length === 1`);
  await type("spare");
  await until(`${picker}.shadowRoot.querySelector(".hint")?.textContent === "No matching entity."`);
  // Home Assistant replaces its object at every change.
  await run(`mock.panel.hass = { ...mock.hass, states: { ...mock.hass.states, "sensor.spare": { entity_id: "sensor.spare", state: "50", attributes: { friendly_name: "Spare" } } } }`);
  await type("spar");
  await until(`${options}.length === 1`);
  for (const key of ["ArrowDown", "Enter"]) await send("Input.dispatchKeyEvent", { type: "keyDown", key, code: key });
  await until(`${picker}.value === "sensor.spare"`);
  await until(`${picker}.shadowRoot.querySelector("input").value === "Spare (sensor.spare)"`);
  await type("nothing like this");
  await run(`${picker}.shadowRoot.querySelector("input").blur()`);
  await until(`${picker}.shadowRoot.querySelector("input").value === "Spare (sensor.spare)"`, "text that was not chosen is dropped");
  await click(`button("Save")`);
  await until(`sent("config/update").length`);
  assert.equal(await run(`sent("config/update")[0].changes.mower.battery_entity_id`), "sensor.spare");
  assert.deepEqual(problems, []);
});

test("several sensors can be picked one after another", async () => {
  await open("occupancy");
  await run(`enter("Sensors", "binary_sensor.gate", "change")`);
  await until(`button("Save") && field("Sensors").value === ""`);
  await click(`button("Save")`);
  await until(`sent("occupancy/save").length`);
  assert.ok((await run(`sent("occupancy/save")[0].changes.sensor_entity_ids`)).includes("binary_sensor.gate"));
});

test("the camera picture and area are shown at once, and Ollama's settings are one tap away", async () => {
  await open("camera");
  await until(`$(".drawing polygon") && $$(".handle").length === 4`);
  await run(`mock.failures["polygon/preview"] = { code: "x", message: "The camera gave no picture." }`);
  await click(`button("New picture")`);
  await until(`$(".toast.bad")`);
  assert.ok(await run(`$(".drawing")`), "the last picture stays");
  await run(`enter("Camera", "", "change")`);
  await until(`!$(".drawing")`);
  await click(`button("Discard")`);
  await until(`button("Show picture")`, "it can be tried again");

  await open("camera");
  await run(`(mock.fixtures["config/get"].config.ollama.model = null, mock.events({ config_changed: true }))`);
  await until(`$("[data-hint=ollama]")`);
  await run(`mock.fixtures["vision/test"] = { ...mock.fixtures["vision/test"], status: "failed", confidence: null, objects: [], reasoning: "", error: "not_configured" }`);
  await click(`button("Test Vision Now")`);
  await run(`mock.testEvents(mock.fixtures["vision/test"])`);
  await until(`$("[data-test=done]")`);
  assert.match(await run(`$("[data-test]").textContent`), /Failed\.\s+No Ollama server and model are set up\. Enter them under Settings > Ollama\./);
  await click(`button("Open the Ollama settings")`);
  await until(`$("mowsense-settings")?.shadowRoot.activeElement?.id === "f-ollama-url"`);
  assert.deepEqual(problems, []);
});
