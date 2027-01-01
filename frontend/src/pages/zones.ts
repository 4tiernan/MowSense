import { html, nothing } from "lit";
import { Draft } from "../draft";
import { actionField, listField, numberField, saveBar, selectField, textField, toggleField } from "../form";
import { Page, define } from "../page";
import type { TurfValues, Zone } from "../types";
import { windowFields } from "./windows";

const PRESETS: [string, string][] = [
  ["kentucky_bluegrass", "Kentucky bluegrass"],
  ["perennial_ryegrass", "Perennial ryegrass"],
  ["tall_fescue", "Tall fescue"],
  ["fine_fescue", "Fine fescue"],
  ["cool_season_mix", "Cool-season mix"],
  ["bermuda", "Bermuda / couch"],
  ["zoysia", "Zoysia"],
  ["st_augustine", "St. Augustine / buffalo"],
  ["kikuyu", "Kikuyu"],
  ["centipede", "Centipede"],
];
const EXPOSURES: [string, string][] = [
  ["full_sun", "Full sun"],
  ["part_shade", "Part shade"],
  ["shade", "Shade"],
];

class ZonesPage extends Page {
  private draft = new Draft<Zone>(this);
  private fresh = new Draft<{ name: string; preset: string }>(this);
  private adding = false;
  private days = new Draft<{ days: number }>(this);

  override get form() {
    return this.adding ? this.fresh : this.draft;
  }

  private async add(): Promise<void> {
    const { name: title, preset } = this.fresh.value;
    const turf = { preset, ...this.app.data.presets[preset] };
    let id = "";
    const saved = await this.fresh.save(async () => {
      const result = await this.app.call<{ id: string }>("zone/save", { changes: { name: title, turf } });
      id = result.id;
    });
    if (!saved) return;
    this.adding = false;
    await this.app.selectZone(id);
    this.app.notify(`${title} was added. Now set its start action.`);
  }

  private async save(zone: Zone): Promise<void> {
    const { changes } = this.draft;
    const saved = await this.draft.save(() => this.app.call("zone/save", { item_id: zone.id, changes }));
    if (saved) this.app.notify("Saved.");
  }

  private async deleteItem(zone: Zone): Promise<void> {
    const yes = await this.app.ask({
      title: `Delete ${zone.name}?`,
      text:
        "Its settings and mowing records are deleted, and so are occupancy rules and blockouts " +
        "that apply only to this zone.",
      confirm: "Delete",
    });
    if (yes) await this.run("zone/delete", { item_id: zone.id }, `${zone.name} was deleted.`);
  }

  private async move(zone: Zone, step: number): Promise<void> {
    const ids = this.config.zones.map((item) => item.id);
    const from = ids.indexOf(zone.id);
    ids.splice(from + step, 0, ...ids.splice(from, 1));
    await this.run("zone/reorder", { zone_ids: ids });
  }

  private addCard() {
    return html`<section class="card">
      <h2>Add a zone</h2>
      <div class="grid">
        ${textField(this.fresh, "name", "Name", { placeholder: "Front lawn" })}
        ${selectField(this.fresh, "preset", "Grass type", PRESETS)}
      </div>
      <div class="row">
        <button type="button" class="primary" ?disabled=${this.fresh.saving} @click=${() => this.add()}>Add zone</button>
        <button
          type="button"
          @click=${() => {
            this.adding = false;
            this.requestUpdate();
          }}
        >
          Cancel
        </button>
      </div>
      ${this.fresh.error && !["name", "preset"].includes(this.fresh.error.path)
        ? html`<p class="wrong" role="alert">${this.fresh.error.message}</p>`
        : nothing}
    </section>`;
  }

  private general(zone: Zone) {
    const status = this.app.overview.zones[zone.id];
    return html`<section class="card">
      <h2>General</h2>
      <div class="grid">
        ${textField(this.draft, "name", "Name")}
        ${numberField(this.draft, "typical_duration_min", "Typical duration", {
          unit: "min",
          help: "Time the mower needs for the whole zone. Set it accurately: a run below 70% of it counts as partial.",
        })}
      </div>
      ${status?.measured_duration
        ? html`<p class="muted">
            Measured from recent full mows: ${status.typical_duration_min} min, which is used instead. Entering a
            new value clears the measurements.
          </p>`
        : nothing}
      ${status && status.partial_runs >= 3
        ? html`<p class="note caution" data-hint="partial">
            The last ${status.partial_runs} runs were all partial. Check whether the typical duration is too long.
          </p>`
        : nothing}
    </section>`;
  }

  private turf() {
    const { units, data } = this.app;
    const { turf } = this.draft.value;
    const target = turf.growth_target_mm ?? turf.target_cut_height_mm * data.growth_target_ratio;
    const limit = turf.target_cut_height_mm * data.growth_warning_ratio;
    const length = { kind: "length", units } as const;
    const temperature = { kind: "temperature", units } as const;
    const pick = (preset: string | null) => {
      const values: TurfValues | undefined = data.presets[preset ?? ""];
      if (!values) return;
      this.draft.forget("turf.");
      this.draft.set("turf", { ...this.draft.value.turf, ...values });
    };
    return html`<section class="card">
      <h2>Turf</h2>
      <div class="grid">
        ${selectField(this.draft, "turf.preset", "Grass type", [...PRESETS, ["custom", "Custom"]], {
          onPick: pick,
          help: "Fills in starting estimates, which you can change.",
        })}
        ${numberField(this.draft, "turf.target_cut_height_mm", "Target cut height", {
          quantity: length,
        })}
        ${numberField(this.draft, "turf.growth_target_mm", "Growth target", {
          quantity: length,
          optional: true,
          placeholder: String(units.show(turf.target_cut_height_mm * data.growth_target_ratio, "length")),
          help: "Mow after this much growth. Leave empty for 30% of the cut height.",
        })}
        ${selectField(this.draft, "turf.exposure", "Sun", EXPOSURES)}
        ${toggleField(this.draft, "turf.irrigated", "Irrigated", "The soil never gets dry.")}
      </div>
      ${target > limit
        ? html`<p class="note caution" data-hint="growth-target">
            The growth target is more than half of the cut height. One cut would then remove more than a third of the
            leaf, which weakens the grass.
          </p>`
        : nothing}
      <details>
        <summary>Growth model</summary>
        <div class="grid">
          ${numberField(this.draft, "turf.peak_mm_per_day", "Peak growth per day", { quantity: length })}
          ${numberField(this.draft, "turf.t_base", "Growth starts at", { quantity: temperature })}
          ${numberField(this.draft, "turf.t_opt", "Grows best at", { quantity: temperature })}
          ${numberField(this.draft, "turf.t_max", "Growth stops at", { quantity: temperature })}
          ${numberField(this.draft, "growth_scale", "Growth scale", {
            help: "Above 1 if the zone grows faster than predicted.",
          })}
          ${numberField(this.draft, "drying_scale", "Drying scale", {
            help: "Above 1 if the zone dries faster than predicted.",
          })}
        </div>
      </details>
    </section>`;
  }

  private schedule() {
    return html`<section class="card">
      <h2>Schedule</h2>
      <div class="grid">
        ${numberField(this.draft, "min_interval_days", "Minimum interval", { unit: "days" })}
        ${numberField(this.draft, "max_interval_days", "Maximum interval", {
          unit: "days",
          help: "Mow after this time, whatever the growth. 0 turns it off. Dormant winter turf may need a longer interval, or 0.",
        })}
      </div>
      ${windowFields(this.draft)}
    </section>`;
  }

  private action(zone: Zone) {
    return html`<section class="card">
      <h2>Start action</h2>
      ${zone.start_action.length
        ? nothing
        : html`<p class="note caution">
            Without a start action this zone cannot be mowed. MowSense does not guess one, because
            <code>lawn_mower.start_mowing</code> cannot choose a zone.
          </p>`}
      ${actionField(
        this.draft,
        "start_action",
        "Home Assistant actions (YAML)",
        html`Must start the mower in this zone only. You can build it in an automation, choose “Edit in YAML” and
          copy the actions. Variables: <code>zone_id</code>, <code>zone_name</code>, <code>mower_entity_id</code>,
          <code>reason</code>.`,
      )}
    </section>`;
  }

  private records(zone: Zone) {
    const status = this.app.overview.zones[zone.id];
    const { units } = this.app;
    const run = status?.last_run;
    const act = (action: string, message: string, more = {}) =>
      this.run("zone/action", { zone_id: zone.id, action, ...more }, message);
    return html`<section class="card">
        <h2>Mowing record</h2>
        <dl>
          <dt>Last full mow</dt>
          <dd>${units.time(status?.last_mow ?? null, "Not recorded")}</dd>
          <dt>Latest run</dt>
          <dd>${run ? `${units.time(run.ended_at)}, ${run.minutes} min, ${run.full ? "full" : "partial"}` : "None"}</dd>
        </dl>
        <div class="row">
          <button type="button" ?disabled=${this.working} @click=${() => act("record_full_mow", "Recorded as a full mow.")}>
            Record as Full Mow
          </button>
          <button type="button" ?disabled=${this.working} @click=${() => act("reset_growth", "Growth was reset.")}>
            Reset growth
          </button>
        </div>
        <small>
          Record as Full Mow counts the latest run as full and uses its duration. Reset growth counts as a mow now and
          does not change the duration.
        </small>
      </section>
      <section class="card">
        <h2>Don't-mow countdown</h2>
        <p>
          ${status?.product_until
            ? `Not mowed until ${units.time(status.product_until)}.`
            : "Use this after you applied a product that needs time on the lawn."}
        </p>
        <div class="row">
          <div class="grow">${numberField(this.days, "days", "Duration", { unit: "days" })}</div>
          <button
            type="button"
            ?disabled=${this.working}
            @click=${() => {
              if (!this.days.problem("days")) {
                void act("log_product", "The countdown has started.", { days: this.days.value.days });
              }
            }}
          >
            Log product
          </button>
          <button
            type="button"
            ?disabled=${this.working || !status?.product_until}
            @click=${() => act("clear_product", "The countdown was cleared.")}
          >
            Clear
          </button>
        </div>
      </section>`;
  }

  private order(zone: Zone) {
    const { zones } = this.config;
    const at = zones.indexOf(zone);
    return html`<div class="row">
      ${zones.length > 1
        ? html`<button type="button" ?disabled=${at === 0 || this.working} @click=${() => this.move(zone, -1)}>Move up</button>
            <button type="button" ?disabled=${at === zones.length - 1 || this.working} @click=${() => this.move(zone, 1)}>
              Move down
            </button>
            <small class="grow">The order decides between zones that are equally due.</small>`
        : nothing}
      <button type="button" class="danger" ?disabled=${this.working} @click=${() => this.deleteItem(zone)}>Delete zone</button>
    </div>`;
  }

  protected override content() {
    const { zone, isAdmin } = this.app;
    this.fresh.load("new", { name: "", preset: "cool_season_mix" });
    this.days.load("days", { days: 3 });
    if (zone) this.draft.load(zone.id, zone);
    const passages = this.config.passages.map((item): [string, string] => [item.id, item.name]);
    return html`
      ${this.config.zones.length ? this.zonePicker() : nothing} ${this.viewOnly()}
      ${!isAdmin
        ? nothing
        : this.adding || !zone
          ? this.addCard()
          : html`<div class="row">
              <button
                type="button"
                @click=${async () => {
                  if (this.draft.dirty) return this.app.notify("Save or discard your changes first.", true);
                  this.fresh.discard();
                  this.adding = true;
                  this.requestUpdate();
                }}
              >
                Add a zone
              </button>
            </div>`}
      ${zone && !this.adding
        ? html`<fieldset class="stack" ?disabled=${!isAdmin}>
              ${this.general(zone)} ${this.action(zone)} ${this.turf()} ${this.schedule()}
              <section class="card">
                <h2>Route</h2>
                ${listField(this.draft, "passage_ids", "Passages between the dock and this zone", passages, {
                  ordered: true,
                  empty: "No other passages",
                  help: "Opened before departure, in this order. Add passages on the Passages page.",
                })}
              </section>
            </fieldset>
            ${isAdmin ? html`${this.records(zone)} ${this.order(zone)}` : nothing}
            ${saveBar(this.draft, () => this.save(zone))}`
        : nothing}
    `;
  }
}

define("mowsense-zones", ZonesPage);
