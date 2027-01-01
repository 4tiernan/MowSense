import { html, nothing } from "lit";
import { toggle } from "../form";
import { picture } from "../image";
import { Page, define } from "../page";
import { name, percent, reason, startMessage } from "../text";
import type { Overview, StartResult, Switches, Zone, ZoneStatus } from "../types";

const SWITCHES: [keyof Switches, string, string][] = [
  ["dry_run", "Dry run", "Everything is checked and logged, but the mower and passages get no commands."],
  ["master_enable", "Master enable", "Off stops every mow except Just Mow."],
  ["vacation_pause", "Vacation pause", "Nothing is mowed until you turn this off, except with Just Mow."],
];

const JUST_MOW =
  "This sends only the start action. MowSense checks nothing, and does not open a gate for the " +
  "way out or the way home. Make sure that the lawn is clear and every passage stays open.";
const BYPASS_ALL =
  "This skips the weather, growth and obstacle checks. Only the global switches, occupancy, the " +
  "mower and the passages are checked. Look at the lawn first.";

class OverviewPage extends Page {
  private async start(zone: Zone, action: string): Promise<void> {
    const question =
      action === "just_mow"
        ? { title: `Just Mow ${zone.name}?`, text: JUST_MOW, confirm: "Just Mow" }
        : action === "force_mow_bypass_all"
          ? { title: `Mow ${zone.name} without checks?`, text: BYPASS_ALL, confirm: "Mow" }
          : null;
    if (question && !(await this.app.ask(question))) return;
    await this.run<StartResult>("zone/action", { zone_id: zone.id, action }, startMessage);
  }

  private async useAlert(alert: Overview["alerts"][number], action: string): Promise<void> {
    if (action === "mow_anyway") {
      const title = `Mow ${this.zoneName(alert.zone_id)} anyway?`;
      if (!(await this.app.ask({ title, text: BYPASS_ALL, confirm: "Mow Anyway" }))) return;
    }
    await this.run<{ reply: string }>("alert/action", { alert_id: alert.id, action }, (result) =>
      name(result.reply),
    );
  }

  private alertCard(alert: Overview["alerts"][number]) {
    const { snapshot } = alert;
    const found = snapshot && snapshot.clear !== null;
    const button = (action: string, label: string) =>
      html`<button type="button" ?disabled=${this.working} @click=${() => this.useAlert(alert, action)}>${label}</button>`;
    return html`<section class="card" data-alert=${alert.id}>
      <h2>${alert.simulated ? "Simulated: " : ""}${this.zoneName(alert.zone_id)}: mow blocked</h2>
      <p>
        ${found
          ? html`Possible obstacle: ${snapshot.objects.join(", ") || "not named"}
              (${percent(snapshot.confidence)}). ${snapshot.reasoning}`
          : "The obstacle check failed."}
      </p>
      <small>${this.app.units.time(alert.created_at)}</small>
      ${snapshot ? picture(this.app.hass, `snapshot/${snapshot.id}`, "The picture that was checked") : nothing}
      ${this.app.isAdmin
        ? html`<div class="row">
              ${alert.can_start ? button("mow_anyway", "Mow Anyway") : nothing}
              ${button("skip_today", "Skip Today")}
              ${snapshot ? button("mark_clean", "Mark as Clean") : nothing}
            </div>
            <small
              >${alert.can_start
                ? "Mark as Clean saves the picture and mows if every other check passes."
                : "This alert is too old to start a mow. Mark as Clean only saves the picture."}</small
            >`
        : nothing}
    </section>`;
  }

  private sessionCard() {
    const { session, mower_state: mower } = this.app.overview;
    if (!session) {
      return html`<section class="card">
        <h2>Mower</h2>
        <p>${mower ? name(mower) : "Unavailable"}. No mow is active.</p>
      </section>`;
    }
    const manual = session.start_type === null;
    return html`<section class="card">
      <h2>
        ${session.simulated ? "Simulated mow" : manual ? "Manual mow" : "Mow"}${session.zone_id
          ? `: ${this.zoneName(session.zone_id)}`
          : ""}
      </h2>
      <dl>
        <dt>Phase</dt>
        <dd>${name(session.phase)}</dd>
        <dt>Mower</dt>
        <dd>${mower ? name(mower) : "Unavailable"}</dd>
        <dt>Started</dt>
        <dd>${this.app.units.time(session.started_at)}${manual ? "" : `, ${name(session.start_type)}`}</dd>
      </dl>
      ${session.on_hold
        ? html`<p class="note caution">Interrupted because the lawn was occupied.</p>
            ${this.app.isAdmin
              ? html`<div class="row">
                  <button
                    type="button"
                    class="primary"
                    ?disabled=${this.working}
                    @click=${() =>
                      this.run<{ blocker: string | null }>("session/resume", {}, ({ blocker }) =>
                        blocker ? `Not resumed: ${reason(blocker)}.` : "The mow resumes.",
                      )}
                  >
                    Resume
                  </button>
                </div>`
              : nothing}`
        : nothing}
      ${manual && !session.zone_id ? this.assign(session.id, "Which zone is being mowed?") : nothing}
    </section>`;
  }

  private assign(runId: string, question: string) {
    return html`<p>${question}</p>
      ${this.app.isAdmin
        ? html`<div class="row">
            ${this.config.zones.map(
              (zone) =>
                html`<button
                  type="button"
                  ?disabled=${this.working}
                  @click=${() =>
                    this.run(
                      "zone/action",
                      { zone_id: zone.id, action: "assign_manual_mow", run_id: runId },
                      `Credited to ${zone.name}.`,
                    )}
                >
                  ${zone.name}
                </button>`,
            )}
          </div>`
        : nothing}`;
  }

  private zoneCard(zone: Zone, status: ZoneStatus | null | undefined) {
    const { units, isAdmin } = this.app;
    const first = status?.blockers[0];
    const others = status?.blockers.slice(1) ?? [];
    const growth = status ? (status.simulated_growth_mm ?? status.growth_mm) : 0;
    const check = status?.obstacle_check;
    return html`<section class="card" data-zone=${zone.id}>
      <h2>${zone.name}</h2>
      ${status
        ? html`<p class="note ${first ? "caution" : "good"}">
              <strong>${first ? reason(first) : "Ready to mow"}</strong>
              ${others.length ? html`<br /><small>Also: ${others.map(reason).join(", ")}</small>` : nothing}
            </p>
            <dl>
              <dt>Next mow</dt>
              <dd>${units.time(status.next_mow, "Not planned")}${status.next_mow ? " (estimate)" : ""}</dd>
              <dt>Growth</dt>
              <dd>
                ${units.show(growth, "length")} of ${units.text(status.growth_target_mm, "length")}
                <meter
                  aria-label="Growth compared with the target"
                  min="0"
                  max=${status.growth_target_mm}
                  .value=${Math.min(growth, status.growth_target_mm)}
                ></meter>
                ${status.simulated_growth_mm === null ? nothing : html`<small>after simulated mows</small>`}
              </dd>
              <dt>Wetness</dt>
              <dd>${status.wetness} of 100</dd>
              <dt>Last mow</dt>
              <dd>${units.time(status.last_mow, "Not recorded")}</dd>
              <dt>Obstacles</dt>
              <dd>
                ${!status.obstacle_check_enabled
                  ? "Not checked: no camera and area"
                  : !check
                    ? "Not checked yet"
                    : `${check.obstacle === null ? "Check failed" : check.obstacle ? check.objects.join(", ") || "Found" : "Clear"}, ${units.time(check.checked_at)}`}
              </dd>
              ${status.product_until
                ? html`<dt>Don't mow until</dt>
                    <dd>${units.time(status.product_until)}</dd>`
                : nothing}
            </dl>
            ${Object.keys(status.weather_fallbacks).length
              ? html`<small
                  >Local sensors without a value: ${Object.keys(status.weather_fallbacks).map(name).join(", ")}.
                  Weather data is used instead.</small
                >`
              : nothing}`
        : html`<p class="muted">Not evaluated yet.</p>`}
      ${isAdmin ? this.controls(zone, Boolean(status?.skipped_today)) : nothing}
    </section>`;
  }

  private controls(zone: Zone, skipped: boolean) {
    const ready = zone.start_action.length > 0;
    const start = (action: string, label: string) =>
      html`<button type="button" ?disabled=${!ready || this.working} @click=${() => this.start(zone, action)}>
        ${label}
      </button>`;
    return html`${toggle(
        "Automatic mowing",
        zone.auto_mow,
        (on) => this.setSwitch("auto_mow", on, zone.id),
        ready ? undefined : "Mowing is not possible without a start action.",
      )}
      ${ready
        ? nothing
        : html`<div class="row">
            <button type="button" class="primary" @click=${() => this.setUpStart(zone)}>Set the start action</button>
          </div>`}
      <div class="row">
        ${start("force_mow_bypass_weather", "Force mow: bypass weather and growth")}
        ${start("force_mow_bypass_all", "Force mow: bypass all checks")} ${start("just_mow", "Just Mow")}
        <button
          type="button"
          ?disabled=${skipped || this.working}
          @click=${() =>
            this.run("zone/action", { zone_id: zone.id, action: "skip_today" }, `${zone.name} is skipped today.`)}
        >
          ${skipped ? "Skipped today" : "Skip today"}
        </button>
      </div>
      <small>Just Mow does not open a gate, not even for the way home.</small>`;
  }

  private async setSwitch(key: string, on: boolean, zoneId?: string): Promise<void> {
    const fields = { switch: key, on, ...(zoneId ? { zone_id: zoneId } : {}) };
    await this.run("switch/set", fields);
  }

  private async setUpStart(zone: Zone): Promise<void> {
    if (await this.app.selectZone(zone.id)) this.app.open("zones", "start_action");
  }

  /** When the values of the zones were calculated. All of them are at the same time. */
  private calculated() {
    const { overview, units, isAdmin } = this.app;
    if (!this.config.zones.length) return nothing;
    const times = Object.values(overview.zones).flatMap((status) => (status ? [status.evaluated_at] : []));
    return html`<div class="row" data-calculated>
      <span class="grow">
        Growth, wetness and next mow calculated: ${units.time(times.sort().at(-1) ?? null, "Not yet")}
        <br /><small>Updated every 5 minutes and after changes. Growth is added once an hour.</small>
      </span>
      ${isAdmin
        ? html`<button
            type="button"
            ?disabled=${this.working}
            @click=${() => this.run("evaluate", {}, "Every zone was updated.")}
          >
            Update all zones now
          </button>`
        : nothing}
    </div>`;
  }

  protected override content() {
    const { overview, units, isAdmin } = this.app;
    return html`
      ${overview.switches.dry_run
        ? html`<p class="note caution" role="status">
            <strong>Dry run is on.</strong> MowSense simulates every mow. Your mower and passages get no
            commands.
          </p>`
        : nothing}
      ${overview.alerts.map((alert) => this.alertCard(alert))} ${this.calculated()}
      <div class="cards">
        ${this.sessionCard()}
        <section class="card">
          <h2>Switches</h2>
          <fieldset class="stack" ?disabled=${!isAdmin}>
            ${SWITCHES.map(([key, label, help]) =>
              toggle(label, overview.switches[key], (on) => this.setSwitch(key, on), help),
            )}
          </fieldset>
          ${this.viewOnly()}
        </section>
        ${overview.unassigned_runs.map(
          (run) =>
            html`<section class="card">
              <h2>Which zone was mowed?</h2>
              ${this.assign(
                run.id,
                `The mower was started by hand and mowed for ${run.minutes} min, until ${units.time(run.ended_at)}.`,
              )}
            </section>`,
        )}
        ${this.config.zones.map((zone) => this.zoneCard(zone, overview.zones[zone.id]))}
      </div>
      ${this.config.zones.length ? nothing : this.zonePicker()}
      <small>Obstacle detection is a convenience, not a safety device. Never rely on it to protect people, pets or property.</small>
    `;
  }
}

define("mowsense-overview", OverviewPage);
