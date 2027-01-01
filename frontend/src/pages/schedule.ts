import { css, html, nothing } from "lit";
import { Draft } from "../draft";
import { saveBar, textField, timeField, toggle, zonesField } from "../form";
import { Page, define } from "../page";
import { styles } from "../styles";
import type { Blockout, Config, Zone } from "../types";
import { DAYS, weekBars } from "../week";
import { windowFields } from "./windows";

interface ScheduleSettings {
  windows: Zone["windows"];
  quiet_hours: Config["quiet_hours"];
  blockouts: Blockout[];
}

const HOURS = [0, 6, 12, 18, 24];

class SchedulePage extends Page {
  static override styles = [
    styles,
    css`
      .week {
        display: grid;
        grid-template-columns: 3em minmax(0, 1fr);
        gap: 6px 8px;
        align-items: center;
      }
      .track {
        position: relative;
        height: 30px;
        overflow: hidden;
        background: var(--secondary-background-color, #f5f5f5);
        border-radius: 4px;
      }
      .bar,
      .key {
        background: var(--good);
      }
      .bar {
        position: absolute;
        top: 0;
        bottom: 0;
        min-width: 3px;
      }
      .quiet {
        background: var(--disabled-text-color, #9e9e9e);
      }
      .blockout {
        background: repeating-linear-gradient(45deg, var(--bad) 0 5px, transparent 5px 9px);
      }
      .bar.quiet,
      .bar.blockout {
        top: 50%;
      }
      .hours {
        display: flex;
        justify-content: space-between;
        color: var(--muted);
        font-size: 0.75rem;
      }
      .key {
        display: inline-block;
        width: 22px;
        height: 12px;
        border-radius: 2px;
      }
      .hidden {
        position: absolute;
        width: 1px;
        height: 1px;
        overflow: hidden;
        clip-path: inset(50%);
      }
    `,
  ];

  private draft = new Draft<ScheduleSettings>(this);

  override get form() {
    return this.draft;
  }

  private async save(zone: Zone | undefined): Promise<void> {
    const { windows, ...general } = this.draft.changes;
    const saved = await this.draft.save(async () => {
      if (windows && zone) await this.app.call("zone/save", { item_id: zone.id, changes: { windows } });
      if (Object.keys(general).length) await this.app.call("config/update", { changes: general });
    });
    if (saved) this.app.notify("Saved.");
  }

  private week(zone: Zone) {
    // Shows what is being edited, before it is saved.
    const { windows, quiet_hours, blockouts } = this.draft.value;
    const week = weekBars({ ...this.config, quiet_hours, blockouts }, { ...zone, windows });
    return html`<section class="card">
      <h2>Week of ${zone.name}</h2>
      <div class="week">
        ${DAYS.map(
          (day, i) =>
            html`<span aria-hidden="true">${day.slice(0, 3)}</span>
              <div class="track">
                ${week[i]!.map(
                  (bar) =>
                    html`<div
                      class="bar ${bar.kind}"
                      title=${bar.label}
                      style="left: ${(bar.from / 1440) * 100}%; width: ${((bar.to - bar.from) / 1440) * 100}%"
                    ></div>`,
                )}
                <span class="hidden">${day}: ${week[i]!.map((bar) => bar.label).join(", ") || "no mowing"}</span>
              </div>`,
        )}
        <span></span>
        <div class="hours" aria-hidden="true">${HOURS.map((hour) => html`<span>${hour}</span>`)}</div>
      </div>
      <div class="row muted">
        <span class="key"></span> May start <span class="key quiet"></span> Quiet hours
        <span class="key blockout"></span> Blockout
      </div>
      <small>A mow also waits if it would still be running when quiet hours or a blockout begin.</small>
    </section>`;
  }

  private blockout(item: Blockout, i: number) {
    const at = `blockouts.${i}`;
    const problem = this.draft.problem(`${at}.weekdays`);
    const pick = (day: number, on: boolean) =>
      this.draft.set(
        `${at}.weekdays`,
        (on ? [...item.weekdays, day] : item.weekdays.filter((other) => other !== day)).sort(),
      );
    return html`<div class="card" data-blockout>
      <div class="grid">
        ${textField(this.draft, `${at}.name`, "Name", { placeholder: "Garden party" })}
        ${timeField(this.draft, `${at}.start`, "From")} ${timeField(this.draft, `${at}.end`, "To")}
      </div>
      <fieldset class="field">
        <legend>Starts on</legend>
        <div class="row">
          ${DAYS.map((day, d) => toggle(day.slice(0, 3), item.weekdays.includes(d), (on) => pick(d, on)))}
        </div>
        ${problem ? html`<span class="wrong" role="alert">${problem}</span>` : nothing}
      </fieldset>
      ${zonesField(this.draft, `${at}.zone_ids`, this.config.zones)}
      <div class="row">
        <button
          type="button"
          class="danger"
          @click=${() =>
            this.draft.set(
              "blockouts",
              this.draft.value.blockouts.filter((_, other) => other !== i),
            )}
        >
          Remove
        </button>
      </div>
    </div>`;
  }

  protected override content() {
    const { zone, isAdmin } = this.app;
    const { quiet_hours, blockouts } = this.config;
    this.draft.load(zone?.id ?? "none", { windows: zone?.windows ?? [], quiet_hours, blockouts });
    const draft = this.draft.value;
    return html`
      ${this.zonePicker()} ${this.viewOnly()} ${zone ? this.week(zone) : nothing}
      <fieldset class="stack" ?disabled=${!isAdmin}>
        ${zone
          ? html`<section class="card">
              <h2>Mowing windows of ${zone.name}</h2>
              ${windowFields(this.draft)}
            </section>`
          : nothing}
        <section class="card">
          <h2>Quiet hours</h2>
          ${toggle("Never mow during these hours, on any day", draft.quiet_hours !== null, (on) =>
            this.draft.set("quiet_hours", on ? { start: "18:00:00", end: "08:00:00" } : null),
          )}
          ${draft.quiet_hours
            ? html`<div class="grid">
                ${timeField(this.draft, "quiet_hours.start", "From")} ${timeField(this.draft, "quiet_hours.end", "To")}
              </div>`
            : nothing}
        </section>
        <section class="card">
          <h2>Blockouts</h2>
          <p class="muted">Other times without mowing. One that ends before it starts ends on the next day.</p>
          ${draft.blockouts.map((item, i) => this.blockout(item, i))}
          <div class="row">
            <button
              type="button"
              @click=${() =>
                this.draft.set("blockouts", [
                  ...draft.blockouts,
                  { name: "", weekdays: [], start: "12:00:00", end: "14:00:00", zone_ids: null },
                ])}
            >
              Add a blockout
            </button>
          </div>
        </section>
      </fieldset>
      ${saveBar(this.draft, () => this.save(zone))}
    `;
  }
}

define("mowsense-schedule", SchedulePage);
