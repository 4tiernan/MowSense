import { html, nothing } from "lit";
import { Draft } from "../draft";
import { actionField, entityField, listField, numberField, saveBar, selectField, textField, toggleField } from "../form";
import { Page, define } from "../page";
import { name } from "../text";
import type { Config, Mower } from "../types";

type SettingsForm = Pick<Config, "weather" | "ollama" | "notifications" | "retention"> & {
  mower: Omit<Mower, "id">;
};
interface Model {
  name: string;
  vision: boolean | null;
}

const OVERRIDES: [string, string, string][] = [
  ["temperature", "Temperature", "sensor"],
  ["humidity", "Humidity", "sensor"],
  ["wind", "Wind speed", "sensor"],
  ["solar", "Solar radiation", "sensor"],
  ["rainfall", "Rainfall", "sensor"],
  ["rain_state", "Raining", "binary_sensor"],
];
const EVENTS: [string, string][] = [
  ["vision_problem", "Obstacle or failed check"],
  ["mower_passage_problem", "Mower or passage problem (urgent)"],
  ["which_zone", "Which zone was mowed?"],
  ["started_finished", "Started and finished"],
  ["delayed_skipped", "Delayed or skipped"],
  ["sensor_problem", "A sensor problem blocks mowing"],
];

class SettingsPage extends Page {
  private draft = new Draft<SettingsForm>(this);
  private models: Model[] | null = null;
  private modelError = "";

  override get form() {
    return this.draft;
  }

  private async save(): Promise<void> {
    const { changes } = this.draft;
    if (await this.draft.save(() => this.app.call("config/update", { changes }))) this.app.notify("Saved.");
  }

  private async findModels(): Promise<void> {
    const { url } = this.draft.value.ollama;
    const result = await this.run<{ models: Model[]; error: string | null }>("ollama/models", url ? { url } : {});
    if (!result) return;
    this.models = result.models;
    this.modelError = result.error ? `${name(result.error)}.` : result.models.length ? "" : "The server has no models.";
    this.requestUpdate();
  }

  private mower() {
    const { mower } = this.draft.value;
    return html`<section class="card">
      <h2>Mower</h2>
      <div class="grid">
        ${entityField(this.draft, "mower.entity_id", "Mower", this.app, ["lawn_mower"])}
        ${entityField(this.draft, "mower.battery_entity_id", "Battery sensor", this.app, ["sensor"], {
          optional: "None",
          help: "With one, a scheduled mow needs 80% charge.",
        })}
        ${numberField(this.draft, "mower.recharge_threshold", "Recharge threshold", {
          unit: "%",
          help: "A mower that goes home with less battery than this is recharging.",
        })}
        ${numberField(this.draft, "mower.start_confirm_timeout_s", "Must report mowing within", {
          unit: "s",
          help: "Increase this if your mower leaves the dock slowly or waits for a position fix.",
        })}
      </div>
      <p class="note ${mower.battery_entity_id ? "" : "caution"}" data-hint="manual-dock">
        Telling a manual dock from a recharge needs a battery sensor. Without one, every early return to the dock counts
        as a recharge.
      </p>
      <details>
        <summary>Current zone, for mows that were started by hand</summary>
        <div class="grid">
          ${mower.current_zone_template
            ? nothing
            : entityField(this.draft, "mower.current_zone_entity_id", "Sensor with the current zone", this.app, [], {
                optional: "None",
              })}
          ${mower.current_zone_entity_id
            ? nothing
            : textField(this.draft, "mower.current_zone_template", "Or a template", {
                optional: true,
                help: "Must give the name or ID of a zone.",
              })}
        </div>
      </details>
      <details>
        <summary>Custom dock, pause and resume actions</summary>
        <div class="stack">
          ${actionField(this.draft, "mower.dock_action", "Dock (YAML)", "Empty: lawn_mower.dock")}
          ${actionField(this.draft, "mower.pause_action", "Pause (YAML)", "Empty: lawn_mower.pause")}
          ${actionField(this.draft, "mower.resume_action", "Resume (YAML)", "Empty: lawn_mower.start_mowing")}
        </div>
      </details>
      <details>
        <summary>Go-to actions, for occupancy rules</summary>
        <div class="stack">
          ${mower.go_to_actions.map(
            (_, i) =>
              html`<div class="stack">
                ${textField(this.draft, `mower.go_to_actions.${i}.name`, "Name", { placeholder: "Behind the shed" })}
                ${actionField(this.draft, `mower.go_to_actions.${i}.action`, "Actions (YAML)")}
                <div class="row">
                  <button
                    type="button"
                    class="danger"
                    @click=${() => {
                      this.draft.forget("mower.go_to_actions.");
                      this.draft.set(
                        "mower.go_to_actions",
                        mower.go_to_actions.filter((__, other) => other !== i),
                      );
                    }}
                  >
                    Remove
                  </button>
                </div>
              </div>`,
          )}
          <div class="row">
            <button
              type="button"
              @click=${() => this.draft.set("mower.go_to_actions", [...mower.go_to_actions, { name: "", action: [] }])}
            >
              Add a go-to action
            </button>
          </div>
        </div>
      </details>
    </section>`;
  }

  private weather() {
    const { units } = this.app;
    const { weather } = this.draft.value;
    return html`<section class="card">
      <h2>Weather</h2>
      <div class="grid">
        ${selectField(this.draft, "weather.source", "Source", [
          ["ha_entity", "Home Assistant weather entity"],
          ["open_meteo", "Open-Meteo (online service)"],
        ])}
        ${weather.source === "ha_entity"
          ? entityField(this.draft, "weather.entity_id", "Weather entity", this.app, ["weather"], {
              help: "Must have an hourly forecast.",
            })
          : nothing}
      </div>
      ${weather.source === "open_meteo"
        ? html`<p class="note" data-hint="open-meteo">
            Open-Meteo is run by a third party. MowSense sends it your home coordinates, rounded to two decimals.
          </p>`
        : nothing}
      <h3>Do not mow when</h3>
      <div class="grid">
        ${numberField(this.draft, "weather.wetness_limit", "Wetness is at least", { unit: "of 100" })}
        ${numberField(this.draft, "weather.rain_probability_limit", "Chance of rain is at least", {
          unit: "%",
          help: "Within 3 hours.",
        })}
        ${numberField(this.draft, "weather.rain_amount_limit_mm", "Expected rain is at least", {
          quantity: { kind: "length", units },
          help: "Within 3 hours.",
        })}
        ${numberField(this.draft, "weather.frost_limit_c", "Temperature is at most", {
          quantity: { kind: "temperature", units },
          help: "Now or in the past 3 hours.",
        })}
      </div>
      <details>
        <summary>Local sensors</summary>
        <div class="grid">
          ${OVERRIDES.map(([key, label, domain]) =>
            entityField(this.draft, `weather.overrides.${key}`, label, this.app, [domain], { optional: "Use the weather source" }),
          )}
          ${weather.overrides["rainfall"]
            ? selectField(
                this.draft,
                "weather.overrides.rainfall_kind",
                "Rainfall sensor shows",
                [
                  ["last_24h", "Rain in the last 24 hours"],
                  ["growing_total", "A total that keeps growing"],
                ],
                { help: "Not used if the sensor shows a rate, such as mm/h." },
              )
            : nothing}
        </div>
      </details>
    </section>`;
  }

  private ollama() {
    const { model } = this.draft.value.ollama;
    const choices = (this.models ?? [])
      .filter((item) => item.vision !== false)
      .map((item): [string, string] => [item.name, item.vision ? item.name : `${item.name} (may not support pictures)`]);
    return html`<section class="card" id="ollama">
      <h2>Ollama</h2>
      <p class="muted">The local server that looks for obstacles. Choose a model that can read pictures.</p>
      <div class="grid">
        ${textField(this.draft, "ollama.url", "Address", {
          type: "url",
          optional: true,
          placeholder: "http://192.168.1.10:11434",
          help: "For example http://192.168.1.10:11434. Ollama uses port 11434 unless you changed it.",
        })}
        ${this.models
          ? selectField(this.draft, "ollama.model", "Model", choices, { optional: "None" })
          : html`<div class="field"><label>Model</label><span>${model ?? "None"}</span></div>`}
      </div>
      ${this.app.isAdmin
        ? html`<div class="row">
            <button type="button" ?disabled=${this.working} @click=${() => this.findModels()}>Find models</button>
            ${this.modelError ? html`<span class="wrong" role="alert">${this.modelError}</span>` : nothing}
          </div>`
        : nothing}
    </section>`;
  }

  private notifications() {
    const services = Object.keys(this.app.hass.services["notify"] ?? {})
      .filter((service) => service.startsWith("mobile_app_"))
      .map((service): [string, string] => [`notify.${service}`, service.slice(11).replaceAll("_", " ")]);
    return html`<section class="card">
      <h2>Notifications</h2>
      <div class="cards">
        ${EVENTS.map(
          ([key, label]) =>
            html`<fieldset class="stack">
              <legend>${label}</legend>
              ${toggleField(this.draft, `notifications.${key}.persistent`, "In Home Assistant")}
              ${listField(this.draft, `notifications.${key}.mobile_services`, "On phones", services, {
                empty: "No other phones",
              })}
            </fieldset>`,
        )}
      </div>
    </section>`;
  }

  protected override content() {
    const { weather, ollama, notifications, retention, mowers } = this.config;
    const { id: _, ...mower } = mowers[0]!;
    this.draft.load("settings", { mower, weather, ollama, notifications, retention });
    return html`
      ${this.viewOnly()}
      <fieldset class="stack" ?disabled=${!this.app.isAdmin}>
        ${this.mower()} ${this.weather()} ${this.ollama()} ${this.notifications()}
        <section class="card">
          <h2>Storage</h2>
          <div class="grid">
            ${numberField(this.draft, "retention.history_days", "Keep history for", { unit: "days" })}
            ${numberField(this.draft, "retention.dataset_max_mb", "Dataset size limit", {
              unit: "MB",
              help: "The oldest items are deleted first. Clean references are never deleted by themselves.",
            })}
          </div>
        </section>
      </fieldset>
      ${saveBar(this.draft, () => this.save())}
    `;
  }
}

define("mowsense-settings", SettingsPage);
