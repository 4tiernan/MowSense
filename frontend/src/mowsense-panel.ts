import { LitElement, css, html, nothing, type PropertyValues } from "lit";
import { PAGES, define, type App, type Page, type PageName, type Question } from "./page";
import { readError } from "./draft";
import { styles } from "./styles";
import type { ConfigResult, Hass, Overview } from "./types";
import { Units } from "./units";
import "./pages/overview";
import "./pages/zones";
import "./pages/camera";
import "./pages/passages";
import "./pages/occupancy";
import "./pages/schedule";
import "./pages/history";
import "./pages/settings";

const NOTICE_MS = 7000;

function page(name: PageName, app: App) {
  switch (name) {
    case "overview":
      return html`<mowsense-overview .app=${app}></mowsense-overview>`;
    case "zones":
      return html`<mowsense-zones .app=${app}></mowsense-zones>`;
    case "camera":
      return html`<mowsense-camera .app=${app}></mowsense-camera>`;
    case "passages":
      return html`<mowsense-passages .app=${app}></mowsense-passages>`;
    case "occupancy":
      return html`<mowsense-occupancy .app=${app}></mowsense-occupancy>`;
    case "schedule":
      return html`<mowsense-schedule .app=${app}></mowsense-schedule>`;
    case "history":
      return html`<mowsense-history .app=${app}></mowsense-history>`;
    case "settings":
      return html`<mowsense-settings .app=${app}></mowsense-settings>`;
  }
}

/** Root element of the sidebar panel. Home Assistant sets its properties. */
export class MowSensePanel extends LitElement {
  static override properties = {
    hass: { attribute: false, hasChanged: () => false },
    narrow: { type: Boolean },
    route: { attribute: false },
    data: { state: true },
    overview: { state: true },
    current: { state: true },
    zoneId: { state: true },
    section: { state: true },
    notice: { state: true },
    question: { state: true },
    problem: { state: true },
  };
  static override styles = [
    styles,
    css`
      :host {
        min-height: 100vh;
        background: var(--primary-background-color, #fafafa);
        color-scheme: light;
      }
      :host([dark]) {
        color-scheme: dark;
      }
      header {
        position: sticky;
        top: 0;
        z-index: 3;
        color: var(--app-header-text-color, #fff);
        background: var(--app-header-background-color, var(--primary-color, #03a9f4));
      }
      .bar {
        display: flex;
        align-items: center;
        gap: 8px;
        height: var(--header-height, 56px);
        padding: 0 12px;
      }
      h1 {
        margin: 0;
        font-size: 1.25rem;
        font-weight: 400;
      }
      .menu {
        min-width: 44px;
        padding: 8px;
        font-size: 1.3rem;
        line-height: 1;
        border: 0;
      }
      header button:hover:not(:disabled) {
        background: rgba(127, 127, 127, 0.25);
      }
      header :focus-visible {
        outline-color: currentColor;
        outline-offset: -3px;
      }
      nav {
        display: flex;
        overflow-x: auto;
        padding: 0 8px;
      }
      nav button {
        flex: none;
        min-height: 44px;
        border: 0;
        border-bottom: 3px solid transparent;
        border-radius: 0;
      }
      nav button[aria-current="page"] {
        border-bottom-color: currentColor;
        font-weight: 500;
      }
      main {
        max-width: 1100px;
        margin: 0 auto;
        padding: 16px;
      }
      .toast {
        position: fixed;
        right: 16px;
        bottom: 88px;
        left: 16px;
        z-index: 5;
        display: flex;
        gap: 12px;
        align-items: center;
        max-width: 520px;
        margin: 0 auto;
        padding: 8px 8px 8px 16px;
        background: var(--card-background-color, #fff);
        border: 1px solid var(--good);
        border-radius: 12px;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.35);
      }
      .toast.bad {
        border-color: var(--bad);
      }
      .toast span {
        flex: 1;
        min-width: 0;
        overflow-wrap: anywhere;
      }
      dialog {
        width: min(440px, calc(100vw - 32px));
        padding: 20px;
        color: var(--primary-text-color, #212121);
        background: var(--card-background-color, #fff);
        border: 1px solid var(--line);
        border-radius: 12px;
      }
      dialog::backdrop {
        background: rgba(0, 0, 0, 0.5);
      }
      dialog .row {
        justify-content: flex-end;
      }
    `,
  ];

  narrow = false;
  route?: { prefix: string; path: string };
  private connected?: Hass;
  private data?: ConfigResult;
  private overview?: Overview;
  /** False while MowSense is not running. */
  private running = true;
  private current: PageName = "overview";
  private zoneId = "";
  /** The section that the page should go to. */
  private section = "";
  private notice: { text: string; bad: boolean } | null = null;
  private question: (Question & { answer: (yes: boolean) => void }) | null = null;
  private problem = "";
  private noticeTimer = 0;
  private subscription: Promise<() => Promise<void> | void> | null = null;
  private look = "";

  /** Home Assistant sets this at every change of any state, so few sets matter. */
  get hass(): Hass | undefined {
    return this.connected;
  }

  set hass(hass: Hass) {
    const first = !this.connected;
    this.connected = hass;
    const look = JSON.stringify([
      hass.themes?.darkMode,
      hass.locale,
      hass.config.unit_system,
      hass.config.time_zone,
      hass.user?.is_admin,
    ]);
    if (look !== this.look) {
      this.look = look;
      this.toggleAttribute("dark", Boolean(hass.themes?.darkMode));
      this.requestUpdate();
    }
    if (first && this.isConnected) this.connect();
  }

  override connectedCallback(): void {
    super.connectedCallback();
    if (this.connected) this.connect();
  }

  override disconnectedCallback(): void {
    super.disconnectedCallback();
    const subscription = this.subscription;
    this.subscription = null;
    void subscription?.then((stop) => stop()).catch(() => undefined);
  }

  private connect(): void {
    if (this.subscription) return;
    void this.refresh();
    this.subscription = this.connected!.connection.subscribeMessage<{
      config_changed?: boolean;
      overview?: Overview | null;
    }>(
      (event) => {
        if (event.config_changed) void this.refresh();
        if (event.overview !== undefined) {
          this.running = event.overview !== null;
          if (event.overview) this.overview = event.overview;
          this.requestUpdate();
        }
      },
      { type: "mowsense/subscribe" },
    );
    this.subscription.catch((error: unknown) => (this.problem = readError(error).message));
  }

  private async refresh(): Promise<void> {
    try {
      this.data = await this.call<ConfigResult>("config/get");
      this.problem = "";
    } catch (error) {
      this.problem = readError(error).message;
    }
  }

  private call<T>(command: string, fields: Record<string, unknown> = {}): Promise<T> {
    return this.connected!.callWS<T>({ type: `mowsense/${command}`, ...fields });
  }

  private notify(text: string, bad = false): void {
    window.clearTimeout(this.noticeTimer);
    this.notice = { text, bad };
    this.noticeTimer = window.setTimeout(() => (this.notice = null), NOTICE_MS);
  }

  private ask(question: Question): Promise<boolean> {
    this.question?.answer(false);
    return new Promise((answer) => (this.question = { ...question, answer }));
  }

  private answer(yes: boolean): void {
    this.question?.answer(yes);
    this.question = null;
  }

  /** Ask before edits are lost. */
  private async mayLeave(): Promise<boolean> {
    const shown = this.renderRoot.querySelector("main > *") as Page | null;
    if (!shown?.form?.dirty) return true;
    const leave = await this.ask({
      title: "Discard changes?",
      text: "This page has changes that are not saved.",
      confirm: "Discard",
    });
    if (leave) shown.form.discard();
    return leave;
  }

  private async open(name: PageName, section = ""): Promise<void> {
    if (name !== this.current && !(await this.mayLeave())) return;
    this.section = section;
    if (name === this.current) return;
    this.current = name;
    const path = `${this.route?.prefix ?? "/mowsense"}/${name}`;
    window.history.pushState(null, "", path);
    window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
    window.scrollTo(0, 0);
  }

  private async selectZone(id: string): Promise<boolean> {
    if (id !== this.zoneId && !(await this.mayLeave())) return false;
    this.zoneId = id;
    return true;
  }

  protected override willUpdate(changed: PropertyValues): void {
    if (changed.has("route")) {
      const wanted = this.route?.path.split("/")[1] || "overview";
      this.current = PAGES.find(([name]) => name === wanted)?.[0] ?? "overview";
    }
  }

  protected override updated(changed: PropertyValues): void {
    const dialog = this.renderRoot.querySelector("dialog");
    if (this.question && dialog && !dialog.open) dialog.showModal();
    if (changed.has("current")) {
      this.renderRoot
        .querySelector('nav [aria-current="page"]')
        ?.scrollIntoView({ block: "nearest", inline: "nearest" });
    }
  }

  private body() {
    const { connected: hass, data, overview } = this;
    if (this.problem && !data) return html`<p class="note bad" role="alert">${this.problem}</p>`;
    if (!hass || !data || !overview) return html`<p class="muted" role="status">Loading…</p>`;
    const zones = data.config.zones;
    const panel = this;
    // A zone that was just added is not in the settings until they arrive.
    const waits = this.current === "zones" && this.zoneId && !zones.some((zone) => zone.id === this.zoneId);
    const app: App = {
      get hass() {
        return panel.connected ?? hass;
      },
      section: waits ? "" : this.section,
      arrived: () => (this.section = ""),
      units: new Units(hass),
      data,
      overview,
      isAdmin: hass.user?.is_admin ?? false,
      zone: zones.find((zone) => zone.id === this.zoneId) ?? zones[0],
      call: (command, fields) => this.call(command, fields),
      notify: (text, bad) => this.notify(text, bad),
      ask: (question) => this.ask(question),
      open: (name, section) => void this.open(name, section),
      selectZone: (id) => this.selectZone(id),
    };
    return page(this.current, app);
  }

  protected override render() {
    const { question, notice } = this;
    return html`
      <header>
        <div class="bar">
          ${this.narrow
            ? html`<button
                type="button"
                class="menu"
                aria-label="Open the sidebar"
                @click=${() =>
                  this.dispatchEvent(
                    new CustomEvent("hass-toggle-menu", { bubbles: true, composed: true }),
                  )}
              >
                ☰
              </button>`
            : nothing}
          <h1>MowSense</h1>
        </div>
        <nav aria-label="Pages">
          ${PAGES.map(
            ([name, title]) =>
              html`<button
                type="button"
                aria-current=${name === this.current ? "page" : "false"}
                @click=${() => this.open(name)}
              >
                ${title}
              </button>`,
          )}
        </nav>
      </header>
      ${this.running
        ? nothing
        : html`<p class="note bad" role="alert">MowSense is not running. What you see may be old.</p>`}
      <main>${this.body()}</main>
      ${notice
        ? html`<div class="toast ${notice.bad ? "bad" : ""}" role=${notice.bad ? "alert" : "status"}>
            <span>${notice.text}</span>
            <button type="button" aria-label="Close" @click=${() => (this.notice = null)}>✕</button>
          </div>`
        : nothing}
      ${question
        ? html`<dialog aria-labelledby="question" @cancel=${() => this.answer(false)}>
            <div class="stack">
              <h2 id="question">${question.title}</h2>
              <p>${question.text}</p>
              <div class="row">
                <button type="button" @click=${() => this.answer(false)}>Cancel</button>
                <button type="button" class="primary" @click=${() => this.answer(true)}>
                  ${question.confirm}
                </button>
              </div>
            </div>
          </dialog>`
        : nothing}
    `;
  }
}

declare global {
  interface HTMLElementTagNameMap {
    "mowsense-panel": MowSensePanel;
  }
}

define("mowsense-panel", MowSensePanel);
