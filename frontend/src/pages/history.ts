import { html, nothing, type PropertyValues } from "lit";
import { picture } from "../image";
import { Page, define } from "../page";
import { describeEntry, name, percent } from "../text";
import type { DatasetItem, HistoryItem, Listing, LogEntry } from "../types";

const TABS = [
  ["snapshots", "Obstacle checks"],
  ["log", "Decision log"],
  ["dataset", "Dataset"],
] as const;
type Tab = (typeof TABS)[number][0];
type Entry = HistoryItem | LogEntry | DatasetItem;

class HistoryPage extends Page {
  private tab: Tab = "snapshots";
  private filter = "";
  private items: Entry[] | null = null;
  private more = false;
  private totalBytes = 0;
  /** Tells the answer to an older request from the latest one. */
  private request = 0;

  protected override firstUpdated(_changed: PropertyValues): void {
    void this.load();
  }

  private async load(append = false): Promise<void> {
    const request = ++this.request;
    const last = append ? this.items?.at(-1)?.id : undefined;
    const { tab, filter } = this;
    const fields = { ...(filter ? { zone_id: filter } : {}), ...(last ? { before: last } : {}) };
    if (!append) this.items = null;
    const found: (Listing<Entry> & { total_bytes?: number }) | undefined = await (tab === "dataset"
      ? this.run<Listing<DatasetItem> & { total_bytes: number }>("dataset/list", { ...fields, limit: 12 })
      : this.run<Listing<Entry>>("history/list", { ...fields, kind: tab, limit: tab === "log" ? 50 : 12 }));
    if (request !== this.request) return;
    this.items = [...(append ? (this.items ?? []) : []), ...(found?.items ?? [])];
    this.more = found?.more ?? false;
    this.totalBytes = found?.total_bytes ?? 0;
    this.requestUpdate();
  }

  private show(tab: Tab): void {
    this.tab = tab;
    void this.load();
  }

  private async confirm(item: HistoryItem): Promise<void> {
    const result = await this.run<{ category: string }>(
      "history/feedback",
      { snapshot_id: item.id },
      ({ category }) => `Saved to the dataset: ${name(category).toLowerCase()}.`,
    );
    if (result) item.feedback = result.category;
    this.requestUpdate();
  }

  private async useAlert(item: HistoryItem, action: string): Promise<void> {
    const alert = item.alert;
    if (!alert) return;
    const zone = this.zoneName(item.zone_id);
    if (action === "mow_anyway") {
      const text =
        "This skips the weather, growth and obstacle checks. Only the global switches, occupancy, the mower and the passages are checked.";
      if (!(await this.app.ask({ title: `Mow ${zone} anyway?`, text, confirm: "Mow Anyway" }))) return;
    }
    const result = await this.run<{ reply: string }>("alert/action", { alert_id: alert.id, action }, ({ reply }) =>
      name(reply),
    );
    if (result) void this.load();
  }

  private snapshot(item: HistoryItem) {
    const { units, hass, isAdmin } = this.app;
    const result = item.clear === null ? "Check failed" : item.clear ? "Clear" : "Possible obstacle";
    const button = (label: string, act: () => void) =>
      html`<button type="button" ?disabled=${this.working} @click=${act}>${label}</button>`;
    return html`<section class="card" data-snapshot=${item.id}>
      <h3>${this.zoneName(item.zone_id)}: ${result}</h3>
      ${picture(hass, `snapshot/${item.id}`, `Obstacle check of ${units.time(item.at)}`)}
      <p>
        ${item.objects.length ? `${item.objects.join(", ")}. ` : ""}${item.reasoning}
        ${item.confidence === null ? "" : `(${percent(item.confidence)})`}
      </p>
      <small>${units.time(item.at)}${item.model ? `, ${item.model}` : ""}</small>
      ${item.feedback ? html`<small>Saved to the dataset as: ${name(item.feedback).toLowerCase()}</small>` : nothing}
      ${isAdmin
        ? html`<div class="row">
            ${item.clear !== null && !item.feedback
              ? button(item.clear ? "Correct, clear" : "Correct, obstacle", () => this.confirm(item))
              : nothing}
            ${item.alert
              ? html`${item.feedback ? nothing : button("Mark as Clean", () => this.useAlert(item, "mark_clean"))}
                ${item.alert.can_start ? button("Mow Anyway", () => this.useAlert(item, "mow_anyway")) : nothing}`
              : nothing}
          </div>`
        : nothing}
    </section>`;
  }

  private entry(item: LogEntry) {
    const { title, detail } = describeEntry(item);
    return html`<div>
      <strong>${title}</strong> ${item.simulated ? html`<small>(simulated)</small>` : nothing}
      <div>${detail}</div>
      <small>${this.app.units.time(item.at)}${item.zone_id ? ` · ${this.zoneName(item.zone_id)}` : ""}</small>
    </div>`;
  }

  private datasetCard(item: DatasetItem) {
    const { units, hass, isAdmin } = this.app;
    const remove = async () => {
      const text = "Both pictures and their record are deleted.";
      if (!(await this.app.ask({ title: "Delete this item?", text, confirm: "Delete" }))) return;
      await this.run("dataset/delete", { item_id: item.id }, "The item was deleted.");
      await this.load();
    };
    return html`<section class="card" data-item=${item.id}>
      <h3>${this.zoneName(item.zone_id)}: ${name(item.category).toLowerCase()}</h3>
      ${picture(hass, `dataset/${item.id}`, `Dataset item of ${units.time(item.at)}`)}
      <small>${units.time(item.at)}</small>
      ${isAdmin
        ? html`<div class="row">
            <button type="button" class="danger" ?disabled=${this.working} @click=${remove}>Delete</button>
          </div>`
        : nothing}
    </section>`;
  }

  private list() {
    const { items, tab } = this;
    if (!items) return html`<p class="muted" role="status">Loading…</p>`;
    if (!items.length) return html`<p class="muted">Nothing here yet.</p>`;
    if (tab === "log") {
      return html`<section class="card">${(items as LogEntry[]).map((item) => this.entry(item))}</section>`;
    }
    return html`<div class="cards">
      ${tab === "snapshots"
        ? (items as HistoryItem[]).map((item) => this.snapshot(item))
        : (items as DatasetItem[]).map((item) => this.datasetCard(item))}
    </div>`;
  }

  protected override content() {
    const { retention, zones } = this.config;
    return html`
      <div class="row" role="tablist">
        ${TABS.map(
          ([key, title]) =>
            html`<button type="button" role="tab" aria-selected=${key === this.tab ? "true" : "false"} @click=${() => this.show(key)}>
              ${title}
            </button>`,
        )}
      </div>
      <div class="row">
        <div class="grow">
          <select
            aria-label="Zone"
            @change=${(event: Event) => {
              this.filter = (event.target as HTMLSelectElement).value;
              void this.load();
            }}
          >
            <option value="">Every zone</option>
            ${zones.map((zone) => html`<option value=${zone.id}>${zone.name}</option>`)}
          </select>
        </div>
        <button type="button" ?disabled=${this.working} @click=${() => this.load()}>Refresh</button>
      </div>
      <small>
        ${this.tab === "dataset"
          ? `Pictures that you judged, for training later. ${Math.round(this.totalBytes / 1024 ** 2)} of ${retention.dataset_max_mb} MB used.`
          : `Kept for ${retention.history_days} days.`}
      </small>
      ${this.list()}
      ${this.more && this.items
        ? html`<div class="row">
            <button type="button" ?disabled=${this.working} @click=${() => this.load(true)}>Show more</button>
          </div>`
        : nothing}
    `;
  }
}

define("mowsense-history", HistoryPage);
