import { html, nothing } from "lit";
import { listField, numberField, selectField, textField, zonesField } from "../form";
import { define } from "../page";
import { entityOptions } from "../picker";
import type { OccupancyRule } from "../types";
import { ItemPage } from "./items";

class OccupancyPage extends ItemPage<OccupancyRule> {
  protected readonly command = "occupancy";
  protected readonly noun = "rule";

  protected items() {
    return this.config.occupancy_rules;
  }

  protected blank() {
    return {
      name: "",
      sensor_entity_ids: [],
      zone_ids: null,
      action: "pause",
      go_to_action_id: null,
      on_clear: "auto_resume",
      clear_delay_min: 10,
      max_pause_min: 30,
    };
  }

  protected intro() {
    return html`<p class="muted">
      A rule keeps the mower from starting while a sensor reports people, and interrupts a mow. A sensor that is
      unavailable counts as occupied. This is not a safety device.
    </p>`;
  }

  protected fields(rule: OccupancyRule) {
    const goTo = (this.config.mowers[0]?.go_to_actions ?? []).map((item): [string, string] => [item.id ?? "", item.name]);
    return html`<section class="card">
        <h2>Rule</h2>
        ${textField(this.draft, "name", "Name", { placeholder: "People on the lawn" })}
        ${listField(this.draft, "sensor_entity_ids", "Sensors", entityOptions(this.app.hass, "binary_sensor"), {
          entities: { source: this.app, domains: ["binary_sensor"] },
          help: "The rule is active while any of them is on.",
        })}
        ${zonesField(this.draft, "zone_ids", this.config.zones)}
      </section>
      <section class="card">
        <h2>During a mow</h2>
        <div class="grid">
          ${selectField(
            this.draft,
            "action",
            "The mower should",
            [
              ["pause", "Pause"],
              ["dock", "Go to the dock"],
              ["go_to", "Go somewhere else"],
            ],
            {
              onPick: (action) => {
                this.draft.set("go_to_action_id", action === "go_to" ? (goTo[0]?.[0] ?? null) : null);
              },
            },
          )}
          ${rule.action === "go_to"
            ? selectField(this.draft, "go_to_action_id", "Where", goTo, {
                help: goTo.length ? undefined : "Add a go-to action on the Settings page first.",
              })
            : nothing}
          ${selectField(
            this.draft,
            "on_clear",
            "When the lawn is clear again",
            [
              ["auto_resume", "Resume by itself"],
              ["notify", "Ask me with a notification"],
            ],
            { help: "Resuming does not check for obstacles again." },
          )}
          ${numberField(this.draft, "clear_delay_min", "Must be clear for", { unit: "min" })}
          ${numberField(this.draft, "max_pause_min", "Wait at most", {
            unit: "min",
            help: "Then the mower goes home and the zone is scheduled again.",
          })}
        </div>
      </section>`;
  }
}

define("mowsense-occupancy", OccupancyPage);
