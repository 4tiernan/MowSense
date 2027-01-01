import { html, nothing } from "lit";
import { entityField, numberField, selectField, textField, toggleField } from "../form";
import { define } from "../page";
import { name } from "../text";
import type { Passage } from "../types";
import { ItemPage } from "./items";

const CHARGING: [string, string][] = [
  ["keep_open", "Keep open"],
  ["open_before_departure", "Close, and open before departure"],
  ["stay_closed", "Stay closed"],
];

class PassagesPage extends ItemPage<Passage> {
  protected readonly command = "passage";
  protected readonly noun = "passage";

  protected items() {
    return this.config.passages;
  }

  protected blank() {
    return {
      name: "",
      cover_entity_id: "",
      contact_entity_id: null,
      contact_inverted: false,
      mower_passed_entity_id: null,
      open_timeout_s: 60,
      transit_close_delay_s: 300,
      docked_close_delay_s: 120,
      charging: "keep_open",
      pre_open_battery: 80,
      open_when_unavailable: false,
    };
  }

  protected intro() {
    return html`<p class="muted">
      Gates and doors that MowSense opens for the mower. Choose the passages of each zone on the Zones page.
    </p>`;
  }

  private charging(passage: Passage) {
    const battery = this.config.mowers[0]?.battery_entity_id;
    switch (passage.charging) {
      case "keep_open":
        return html`<p class="note" data-hint="charging">The passage may stand open for up to 3 hours while the mower charges.</p>`;
      case "open_before_departure":
        return html`<div class="grid">
            ${numberField(this.draft, "pre_open_battery", "Open at battery level", { unit: "%" })}
          </div>
          <p class="note ${battery ? "" : "caution"}" data-hint="charging">
            The level must be below the one at which your mower continues by itself, or the mower may meet a closed
            passage. From then on the passage stands open until the mower has left.
            ${battery ? "While the battery sensor is unavailable, the passage stays open." : html`<strong>This needs a battery sensor, which is not set. Until then the passage stays open.</strong>`}
          </p>`;
      default:
        return html`<p class="note bad" data-hint="charging">
          <strong>The mower may hit this passage.</strong> Many mowers leave the dock by themselves after charging, and
          MowSense may notice too late to open it.
        </p>`;
    }
  }

  protected fields(passage: Passage) {
    const { hass } = this.app;
    return html`<section class="card">
        <h2>Passage</h2>
        <div class="grid">
          ${textField(this.draft, "name", "Name", { placeholder: "Side gate" })}
          ${entityField(this.draft, "cover_entity_id", "Cover", hass, ["cover"])}
          ${entityField(this.draft, "contact_entity_id", "Open contact", hass, ["binary_sensor"], {
            optional: "None: use the state of the cover",
            help: "A sensor that tells whether the passage is really open.",
          })}
          ${passage.contact_entity_id
            ? toggleField(this.draft, "contact_inverted", "Invert the contact", "Turn this on if the sensor is “on” while the passage is closed.")
            : nothing}
          ${entityField(this.draft, "mower_passed_entity_id", "Mower-passed sensor", hass, ["binary_sensor"], {
            optional: "None: close after a delay",
          })}
        </div>
      </section>
      <section class="card">
        <h2>Timing</h2>
        <div class="grid">
          ${numberField(this.draft, "open_timeout_s", "Must be open within", {
            unit: "s",
            help: "Otherwise the mow is cancelled and you get an alert.",
          })}
          ${passage.mower_passed_entity_id
            ? nothing
            : numberField(this.draft, "transit_close_delay_s", "Close after the mower left", { unit: "s" })}
          ${numberField(this.draft, "docked_close_delay_s", "Close after the mower docked", { unit: "s" })}
        </div>
      </section>
      <section class="card">
        <h2>While the mower charges</h2>
        ${selectField(this.draft, "charging", "Passage", CHARGING)} ${this.charging(passage)}
      </section>
      <section class="card">
        <h2>If the mower is unavailable</h2>
        ${toggleField(this.draft, "open_when_unavailable", "Open when the mower is unavailable")}
        <p class="note ${passage.open_when_unavailable ? "caution" : ""}" data-hint="unavailable">
          This suits enclosed mower tunnels. Do not use it for gates at the edge of your property or gates that keep pets
          in, because they could stand open unnoticed.
        </p>
      </section>`;
  }

  protected override extra(passage: Passage) {
    const test = (open: boolean) =>
      this.run<{ result: string }>("passage/test", { passage_id: passage.id, open }, ({ result }) => `${name(result)}.`);
    return html`<section class="card">
      <h2>Test</h2>
      <div class="row">
        <button type="button" ?disabled=${this.working} @click=${() => test(true)}>Open</button>
        <button type="button" ?disabled=${this.working} @click=${() => test(false)}>Close</button>
      </div>
      <small>
        ${this.app.overview.switches.dry_run
          ? "Dry run is on, so the test is only simulated."
          : "Moves the real passage, with its saved settings. Not possible during a mow."}
      </small>
    </section>`;
  }

  protected override deleteText(passage: Passage): string {
    const users = this.config.zones.filter((zone) => zone.passage_ids.includes(passage.id));
    return users.length
      ? `It is on the route of ${users.map((zone) => zone.name).join(", ")}. Remove it there first.`
      : "MowSense will no longer open or close it.";
  }
}

define("mowsense-passages", PassagesPage);
