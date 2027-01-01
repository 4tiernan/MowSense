// A stand-in for Home Assistant around the built panel, with answers from fixtures.json.
const options = new URLSearchParams(location.search);
const fixtures = await (await fetch("/fixtures.json")).json();
const entities = {
  "lawn_mower.robot": "Robot",
  "weather.home": "Home",
  "camera.front": "Front camera",
  "cover.gate": "Side gate",
  "binary_sensor.gate": "Gate contact",
  "binary_sensor.yard": "Yard motion",
  "sensor.battery": "Mower battery",
  "button.mow_back": "Mow back lawn",
  "input_button.mow_side": "Mow side",
};
const state = { calls: [], failures: {}, toggled: 0, events: null };
window.mock = state;

const drawing = (width, height, colour) =>
  `data:image/svg+xml,${encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}"><rect width="100%" height="100%" fill="${colour}"/></svg>`,
  )}`;

const settings = fixtures["config/get"].config;
const template = structuredClone(settings.zones[0]);
if (options.has("empty")) {
  settings.zones = settings.passages = settings.occupancy_rules = settings.blockouts = [];
  fixtures.subscribe.overview = {
    ...fixtures.subscribe.overview,
    session: null,
    alerts: [],
    unassigned_runs: [],
    zones: {},
  };
}

/** Do what the server does with settings, as far as the panel can tell. */
function save(list, { item_id, changes }) {
  if (item_id) Object.assign(list.find((item) => item.id === item_id), changes);
  else list.push({ id: (item_id = `new${list.length}`), ...changes });
  return { id: item_id };
}

function answer({ type, ...fields }) {
  const command = type.replace("mowsense/", "");
  if (state.failures[command]) throw state.failures[command];
  switch (command) {
    case "auth/sign_path":
      return { path: `${fields.path}?authSig=x` };
    case "config/update":
      Object.assign(settings, fields.changes);
      return null;
    case "zone/save": {
      const zone = { ...structuredClone(template), auto_mow: false, start_action: [] };
      if (!fields.item_id) fields.changes = { ...zone, ...fields.changes, id: `new${settings.zones.length}` };
      return save(settings.zones, fields);
    }
    case "passage/save":
      return save(settings.passages, fields);
    case "occupancy/save":
      return save(settings.occupancy_rules, fields);
    case "history/list":
      return fixtures[`history/list ${fields.kind}`];
    case "zone/action":
      return fixtures[`zone/action ${fields.action}`] ?? null;
    case "polygon/preview": {
      const frame = fixtures[command];
      return { ...frame, image: drawing(frame.width, frame.height, fields.polygon.length ? "#242" : "#4a4") };
    }
    default:
      return fixtures[command] ?? null;
  }
}

const hass = {
  states: Object.fromEntries(
    Object.entries(entities).map(([id, name]) => [
      id,
      { entity_id: id, state: "on", attributes: { friendly_name: name } },
    ]),
  ),
  services: { notify: { mobile_app_phone: {}, mobile_app_old_tablet: {}, persistent_notification: {} } },
  user: { is_admin: !options.has("visitor") },
  config: {
    time_zone: "Australia/Sydney",
    unit_system: options.has("us")
      ? { temperature: "°F", accumulated_precipitation: "in" }
      : { temperature: "°C", accumulated_precipitation: "mm" },
  },
  locale: { language: "en", time_format: "24" },
  themes: { darkMode: options.has("dark") },
  hassUrl: (path) => path,
  async callWS(message) {
    const sent = structuredClone(message);
    if (sent.type !== "auth/sign_path") state.calls.push(sent);
    await new Promise((resolve) => setTimeout(resolve, 5));
    const result = structuredClone(answer(sent));
    if (/(save|delete|update|reorder|set)$/.test(sent.type)) state.events({ config_changed: true });
    return result;
  },
  connection: {
    async subscribeMessage(callback, message) {
      state.calls.push(structuredClone(message));
      let open = true;
      const send = (event) => open && callback(structuredClone(event));
      if (message.type === "mowsense/subscribe") {
        state.events = send;
        setTimeout(() => send(fixtures.subscribe));
      } else {
        state.testEvents = send;
      }
      return () => {
        open = false;
        state.calls.push({ type: "unsubscribe", of: message.type });
      };
    },
  },
};

document.body.classList.toggle("dark", options.has("dark"));
await import("/mowsense-panel.js");
const panel = document.createElement("mowsense-panel");
Object.assign(panel, { hass, narrow: innerWidth < 870, route: { prefix: "/mowsense", path: options.get("path") ?? "" } });
panel.addEventListener("hass-toggle-menu", () => state.toggled++);
document.body.append(panel);
state.panel = panel;
state.hass = hass;
state.fixtures = fixtures;
