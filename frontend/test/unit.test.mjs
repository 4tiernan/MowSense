// Tests of the code without a browser: node --test frontend/test/unit.test.mjs
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { build } from "esbuild";

async function load(...names) {
  const contents = names.map((name) => `export * from "./${name}";`).join("\n");
  const resolveDir = fileURLToPath(new URL("../src", import.meta.url));
  const { outputFiles } = await build({
    stdin: { contents, resolveDir },
    bundle: true,
    format: "esm",
    write: false,
  });
  return import(`data:text/javascript;base64,${Buffer.from(outputFiles[0].contents).toString("base64")}`);
}

const code = await load("units", "polygon", "week", "draft", "text");
const fixtures = JSON.parse(readFileSync(new URL("fixtures.json", import.meta.url), "utf8"));
const { config } = fixtures["config/get"];

const hass = (temperature, accumulated_precipitation) => ({
  config: { time_zone: "Australia/Sydney", unit_system: { temperature, accumulated_precipitation } },
  locale: { language: "en-GB", time_format: "24" },
});
const host = { requestUpdate() {} };

test("values are shown in the units of Home Assistant and stored in metric", () => {
  const metric = new code.Units(hass("°C", "mm"));
  assert.equal(metric.text(65, "length"), "65 mm");
  assert.equal(metric.store(2.5, "temperature"), 2.5);
  const us = new code.Units(hass("°F", "in"));
  assert.equal(us.text(63.5, "length"), "2.5 in");
  assert.equal(us.store(2.5, "length"), 63.5);
  assert.equal(us.show(2, "temperature"), 35.6);
  assert.equal(us.store(35.6, "temperature"), 2);
});

test("times are in the time zone of Home Assistant", () => {
  const units = new code.Units(hass("°C", "mm"));
  assert.match(units.time("2026-06-03T00:10:00+00:00"), /10:10/);
  assert.equal(units.time(null, "Never"), "Never");
});

test("points are normalised and stay inside the picture", () => {
  assert.deepEqual(code.clampPoint(-0.2, 1.7), [0, 1]);
  assert.deepEqual(code.clampPoint(0.123456, 0.5), [0.1235, 0.5]);
});

test("a new point goes into the nearest edge", () => {
  const square = [[0, 0], [1, 0], [1, 1], [0, 1]];
  assert.deepEqual(code.insertPoint(square, [0.5, 0.9], 1)[3], [0.5, 0.9]);
  assert.deepEqual(code.insertPoint(square, [0.1, 0.5], 1)[4], [0.1, 0.5]);
  assert.deepEqual(code.insertPoint([[0, 0]], [1, 1], 1), [[0, 0], [1, 1]]);
});

test("an outline that crosses itself is found", () => {
  assert.equal(code.crossesItself([[0, 0], [1, 0], [1, 1], [0, 1]]), false);
  assert.equal(code.crossesItself([[0, 0], [1, 1], [1, 0], [0, 1]]), true);
  assert.equal(code.crossesItself([[0, 0], [1, 0], [1, 1]]), false);
});

test("the week shows windows, and what passes midnight on both days", () => {
  const week = code.weekBars(config, config.zones[0]);
  const bars = (day, kind) => week[day].filter((bar) => bar.kind === kind).map((bar) => [bar.from, bar.to]);
  assert.deepEqual(bars(0, "window"), [[600, 900]]);
  assert.deepEqual(bars(6, "window"), []);
  assert.deepEqual(bars(2, "quiet").sort((a, b) => a[0] - b[0]), [[0, 480], [1080, 1440]]);
  assert.deepEqual(bars(5, "blockout"), [[1320, 1440]]);
  assert.deepEqual(bars(6, "blockout"), [[0, 120]]);
  const other = { ...config, blockouts: [{ ...config.blockouts[0], zone_ids: ["back"] }] };
  assert.equal(code.weekBars(other, config.zones[0])[5].some((bar) => bar.kind === "blockout"), false);
});

test("a draft sends only what was edited", async () => {
  const draft = new code.Draft(host);
  const zone = config.zones[0];
  draft.load("front", zone);
  assert.equal(draft.dirty, false);
  draft.set("turf.t_opt", 21);
  assert.deepEqual(Object.keys(draft.changes), ["turf"]);
  assert.equal(zone.turf.t_opt, 20);
  draft.load("front", { ...zone, name: "Renamed elsewhere" });
  assert.equal(draft.value.turf.t_opt, 21, "newer data must not undo edits");
  await draft.save(async () => undefined);
  assert.equal(draft.dirty, false);
  draft.load("front", { ...zone, name: "Renamed elsewhere" });
  assert.equal(draft.value.name, "Renamed elsewhere");
});

test("edits made while saving are not lost", async () => {
  const draft = new code.Draft(host);
  draft.load("x", { value: 1 });
  draft.set("value", 2);
  await draft.save(async () => draft.set("value", 3));
  assert.deepEqual(draft.changes, { value: 3 });
});

test("a draft with an invalid field is not sent", async () => {
  const draft = new code.Draft(host);
  draft.load("x", { value: 1 });
  const read = (text) => {
    if (!Number(text)) throw new Error("Enter a number.");
    return Number(text);
  };
  draft.type("value", "abc", read);
  assert.equal(draft.problem("value"), "Enter a number.");
  let sent = false;
  assert.equal(await draft.save(async () => (sent = true)), false);
  assert.equal(sent, false);
  draft.type("value", "2.", read);
  assert.equal(draft.text("value", "2"), "2.");
  assert.equal(await draft.save(async () => (sent = true)), true);
});

test("server errors find their field", () => {
  const find = (message) => code.readError({ message }).path;
  assert.equal(find("turf.t_opt: must be above t_base"), "turf.t_opt");
  assert.equal(find("zones[0].passage_ids: refers to an unknown passage"), "passage_ids");
  assert.equal(find("blockouts[1].weekdays: must list days from 0 to 6"), "blockouts.1.weekdays");
  assert.equal(find("The mow was not started: Frost."), "");
});

test("actions survive YAML, templates included", () => {
  const action = config.zones[0].start_action;
  assert.deepEqual(code.fromYaml(code.toYaml(action)), action);
  assert.deepEqual(code.fromYaml("action: script.mow"), [{ action: "script.mow" }]);
  assert.deepEqual(code.fromYaml("  "), []);
  assert.throws(() => code.fromYaml("just text"), /list of Home Assistant actions/);
  assert.throws(() => code.fromYaml("a: [1"), /not valid YAML/);
});

test("a button press is told from other actions", () => {
  for (const id of ["button.mow_back", "input_button.mow_side"]) assert.equal(code.buttonOf(code.pressButton(id)), id);
  assert.equal(code.pressButton("input_button.x")[0].action, "input_button.press");
  const press = code.pressButton("button.a");
  assert.equal(code.buttonOf([]), null);
  assert.equal(code.buttonOf([...press, ...press]), null);
  assert.equal(code.buttonOf([{ ...press[0], enabled: false }]), null);
  assert.equal(code.buttonOf(config.zones[0].start_action), null);
});

test("every blocker and log entry has a text", () => {
  assert.equal(code.reason("wet_lawn"), "Lawn is too wet");
  for (const entry of fixtures["history/list log"].items) {
    const { title, detail } = code.describeEntry(entry);
    assert.ok(title);
    assert.doesNotMatch(title + detail, /undefined|_/);
  }
});
