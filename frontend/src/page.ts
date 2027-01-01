import { LitElement, html, nothing, type PropertyValues, type TemplateResult } from "lit";
import type { Draft } from "./draft";
import { readError } from "./draft";
import { styles } from "./styles";
import type { ConfigResult, Hass, Overview, Zone } from "./types";
import type { Units } from "./units";

export const PAGES = [
  ["overview", "Overview"],
  ["zones", "Zones"],
  ["camera", "Camera"],
  ["passages", "Passages"],
  ["occupancy", "Occupancy"],
  ["schedule", "Schedule"],
  ["history", "History"],
  ["settings", "Settings"],
] as const;
export type PageName = (typeof PAGES)[number][0];

export interface Question {
  title: string;
  text: string;
  confirm: string;
}

/** What the panel gives to every page. A new object each time something changed. */
export interface App {
  hass: Hass;
  units: Units;
  data: ConfigResult;
  overview: Overview;
  /** The server checks this too. Here it only decides what to offer. */
  isAdmin: boolean;
  zone: Zone | undefined;
  /** Send a command below "mowsense/". */
  call<T = null>(command: string, fields?: Record<string, unknown>): Promise<T>;
  notify(text: string, bad?: boolean): void;
  ask(question: Question): Promise<boolean>;
  /** Show a page, and optionally go to the section with this ID. */
  open(page: PageName, section?: string): void;
  /** The section to go to, until ``arrived`` is called. */
  section: string;
  arrived(): void;
  selectZone(id: string): Promise<boolean>;
}

export abstract class Page extends LitElement {
  static override styles = [styles];
  static override properties = { app: { attribute: false } };

  app!: App;
  /** Commands that were sent and not answered yet. */
  private busy = 0;

  /** The form of the page, if it has one. */
  get form(): Draft<object> | null {
    return null;
  }

  protected abstract content(): TemplateResult;

  protected get config() {
    return this.app.data.config;
  }

  protected get working(): boolean {
    return this.busy > 0;
  }

  protected override shouldUpdate(_changed: PropertyValues): boolean {
    return Boolean(this.app);
  }

  /** Go to the section that was asked for: show it and put the cursor in it. */
  protected override updated(_changed: PropertyValues): void {
    const { section } = this.app;
    const found = section ? this.renderRoot.querySelector<HTMLElement>(`#${section}`) : null;
    if (!found) return;
    this.app.arrived();
    found.scrollIntoView({ block: "start" });
    found.querySelector<HTMLElement>("input, select, textarea, mowsense-entity-picker")?.focus({ preventScroll: true });
    found.animate([{ boxShadow: "0 0 0 4px var(--accent)" }, { boxShadow: "0 0 0 4px transparent" }], 2500);
  }

  protected override render() {
    return html`<div class="stack">${this.content()}</div>`;
  }

  /** Send a command and say what came of it. Returns undefined if it failed. */
  protected async run<T = null>(
    command: string,
    fields: Record<string, unknown>,
    message?: string | ((result: T) => string),
  ): Promise<T | undefined> {
    this.busy++;
    this.requestUpdate();
    try {
      const result = await this.app.call<T>(command, fields);
      if (message) this.app.notify(typeof message === "string" ? message : message(result));
      return result;
    } catch (error) {
      this.app.notify(readError(error).message, true);
      return undefined;
    } finally {
      this.busy--;
      this.requestUpdate();
    }
  }

  protected zoneName(id: string | null): string {
    return this.config.zones.find((zone) => zone.id === id)?.name ?? (id ? "Deleted zone" : "");
  }

  /** Buttons to choose a zone. */
  protected zonePicker(): TemplateResult {
    const { zones } = this.config;
    if (!zones.length) {
      return html`<div class="card">
        <p>There are no zones yet.</p>
        ${this.app.isAdmin
          ? html`<div class="row">
              <button type="button" class="primary" @click=${() => this.app.open("zones")}>Add a zone</button>
            </div>`
          : nothing}
      </div>`;
    }
    return html`<div class="row" role="group" aria-label="Zone">
      ${zones.map(
        (zone) =>
          html`<button
            type="button"
            aria-pressed=${zone.id === this.app.zone?.id ? "true" : "false"}
            @click=${() => this.app.selectZone(zone.id)}
          >
            ${zone.name}
          </button>`,
      )}
    </div>`;
  }

  protected viewOnly(): TemplateResult | typeof nothing {
    return this.app.isAdmin
      ? nothing
      : html`<p class="note">Only administrators can change this.</p>`;
  }
}

export function define(name: string, element: CustomElementConstructor): void {
  if (!customElements.get(name)) customElements.define(name, element);
}
