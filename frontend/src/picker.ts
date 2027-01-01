import { LitElement, css, html, nothing, type PropertyValues } from "lit";
import { define } from "./page";
import { styles } from "./styles";
import type { Hass } from "./types";

/** Something whose ``hass`` is always the latest one. */
export interface HassSource {
  readonly hass: Hass;
}

/** More than this is not shown until the search narrows it down. */
const MAX_SHOWN = 100;

export function entityOptions(hass: Hass, ...domains: string[]): [string, string][] {
  return Object.values(hass.states)
    .filter((item) => !domains.length || domains.includes(item.entity_id.split(".")[0]!))
    .map((item): [string, string] => {
      const friendly = item.attributes["friendly_name"];
      const id = item.entity_id;
      return [id, typeof friendly === "string" ? `${friendly} (${id})` : id];
    })
    .sort((a, b) => a[1].localeCompare(b[1]));
}

/** Keep the options that contain every word, in any order. */
export function search(options: [string, string][], text: string): [string, string][] {
  const words = text.toLowerCase().split(/\s+/).filter(Boolean);
  return options.filter(([, label]) => words.every((word) => label.toLowerCase().includes(word)));
}

/**
 * A text box that searches the entities of Home Assistant by name or ID.
 *
 * It reads them each time the list is drawn, so a new entity needs no reload. Like a
 * select element, it has a ``value`` and sends ``change``.
 */
export class EntityPicker extends LitElement {
  static formAssociated = true;
  static override shadowRootOptions = { ...LitElement.shadowRootOptions, delegatesFocus: true };
  static override properties = {
    value: {},
    label: {},
    empty: {},
    source: { attribute: false },
    domains: { attribute: false },
    exclude: { attribute: false },
    invalid: { type: Boolean },
    off: { state: true },
    shown: { state: true },
    text: { state: true },
    active: { state: true },
  };
  static override styles = [
    styles,
    css`
      :host {
        position: relative;
      }
      [role="listbox"] {
        position: absolute;
        top: 100%;
        right: 0;
        left: 0;
        z-index: 4;
        max-height: 280px;
        margin-top: 2px;
        overflow-y: auto;
        background: var(--card-background-color, #fff);
        border: 1px solid var(--line);
        border-radius: 6px;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.35);
      }
      [role="option"],
      .hint {
        padding: 10px 8px;
        overflow-wrap: anywhere;
      }
      [role="option"] {
        cursor: pointer;
      }
      [role="option"]:hover,
      .active {
        background: var(--secondary-background-color, #f5f5f5);
      }
      .active {
        box-shadow: inset 3px 0 0 var(--accent);
      }
      [aria-selected="true"] {
        font-weight: 500;
      }
      .hint {
        color: var(--muted);
        font-size: 0.875rem;
      }
    `,
  ];

  value = "";
  label = "";
  /** The text of the choice "no entity". Without it, one has to be chosen. */
  empty: string | undefined = undefined;
  source!: HassSource;
  domains: string[] = [];
  /** Entities that are not offered. */
  exclude: string[] = [];
  invalid = false;
  private off = false;
  private shown = false;
  /** What was typed since the list opened, or null. */
  private text: string | null = null;
  private active = -1;

  formDisabledCallback(disabled: boolean): void {
    this.off = disabled;
    if (disabled) this.close();
  }

  private name(id: string): string {
    if (!id) return "";
    const state = this.source.hass.states[id];
    if (!state) return `${id} (not found)`;
    const friendly = state.attributes["friendly_name"];
    return typeof friendly === "string" ? `${friendly} (${id})` : id;
  }

  private choices(): [string, string][] {
    const all = entityOptions(this.source.hass, ...this.domains).filter(([id]) => !this.exclude.includes(id));
    const found = search(all, this.text ?? "");
    return this.empty !== undefined && !this.text ? [["", this.empty], ...found] : found;
  }

  private show(): void {
    if (this.shown || this.off) return;
    this.shown = true;
    this.active = -1;
  }

  private close(): void {
    this.shown = false;
    this.text = null;
    this.active = -1;
  }

  private pick(id: string): void {
    this.close();
    if (id === this.value) return;
    this.value = id;
    this.dispatchEvent(new Event("change", { bubbles: true }));
  }

  private press(event: KeyboardEvent): void {
    const choices = this.choices().slice(0, MAX_SHOWN);
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      const step = event.key === "ArrowDown" ? 1 : -1;
      if (!this.shown) this.show();
      else this.active = Math.min(Math.max(this.active + step, 0), choices.length - 1);
    } else if (event.key === "Enter" && this.shown) {
      event.preventDefault();
      const chosen = choices[this.active] ?? (this.text && choices.length === 1 ? choices[0] : undefined);
      if (chosen) this.pick(chosen[0]);
    } else if (event.key === "Escape" && this.shown) {
      event.preventDefault();
      this.close();
    }
  }

  protected override updated(changed: PropertyValues): void {
    if (changed.has("active")) this.renderRoot.querySelector(".active")?.scrollIntoView({ block: "nearest" });
  }

  private list() {
    const choices = this.choices();
    const left = choices.length - MAX_SHOWN;
    return html`<div id="list" role="listbox" aria-label=${this.label} @mousedown=${(event: Event) => event.preventDefault()}>
      ${choices.slice(0, MAX_SHOWN).map(
        ([id, label], i) =>
          html`<div
            id="option-${i}"
            role="option"
            class=${i === this.active ? "active" : ""}
            aria-selected=${id === this.value ? "true" : "false"}
            @click=${() => this.pick(id)}
          >
            ${label}
          </div>`,
      )}
      ${left > 0 ? html`<div class="hint">${left} more. Type to search.</div>` : nothing}
      ${choices.length ? nothing : html`<div class="hint">No matching entity.</div>`}
    </div>`;
  }

  protected override render() {
    return html`<input
        type="text"
        role="combobox"
        autocomplete="off"
        autocapitalize="off"
        spellcheck="false"
        aria-label=${this.label}
        aria-autocomplete="list"
        aria-expanded=${this.shown ? "true" : "false"}
        aria-controls="list"
        aria-activedescendant=${this.active >= 0 ? `option-${this.active}` : nothing}
        aria-invalid=${this.invalid ? "true" : "false"}
        placeholder=${this.empty ?? "Search by name or ID…"}
        ?disabled=${this.off}
        .value=${this.text ?? this.name(this.value)}
        @focus=${(event: Event) => {
          this.show();
          (event.target as HTMLInputElement).select();
        }}
        @click=${() => this.show()}
        @blur=${() => this.close()}
        @input=${(event: Event) => {
          this.show();
          this.text = (event.target as HTMLInputElement).value;
          this.active = -1;
        }}
        @keydown=${(event: KeyboardEvent) => this.press(event)}
      />${this.shown ? this.list() : nothing}`;
  }
}

define("mowsense-entity-picker", EntityPicker);
