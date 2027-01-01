// Form fields bound to a draft. A field shows the server's message about its path.
import { html, nothing, type TemplateResult } from "lit";
import { live } from "lit/directives/live.js";
import { buttonOf, fromYaml, pressButton, toYaml, type Draft } from "./draft";
import { type HassSource } from "./picker";
import type { Action } from "./types";
import type { Quantity, Units } from "./units";

type AnyDraft = Draft<any>;
type Help = string | TemplateResult | undefined;
export type Options = readonly (readonly [value: string, label: string])[];

const fieldId = (path: string) => `f-${path.replaceAll(".", "-")}`;

function wrap(
  draft: AnyDraft,
  path: string,
  label: string,
  help: Help,
  control: TemplateResult,
): TemplateResult {
  const problem = draft.problem(path);
  return html`<div class="field">
    <label for=${fieldId(path)}>${label}</label>
    ${control} ${help ? html`<small>${help}</small>` : nothing}
    ${problem ? html`<span class="wrong" role="alert">${problem}</span>` : nothing}
  </div>`;
}

const invalid = (draft: AnyDraft, path: string) => (draft.problem(path) ? "true" : "false");
const textOf = (event: Event) => (event.target as HTMLInputElement).value;

export function textField(
  draft: AnyDraft,
  path: string,
  label: string,
  options: { help?: Help; optional?: boolean; type?: string; placeholder?: string } = {},
): TemplateResult {
  const value = (draft.get(path) as string | null) ?? "";
  return wrap(
    draft,
    path,
    label,
    options.help,
    html`<input
      id=${fieldId(path)}
      type=${options.type ?? "text"}
      placeholder=${options.placeholder ?? ""}
      aria-invalid=${invalid(draft, path)}
      .value=${value}
      @input=${(event: Event) => draft.set(path, textOf(event) || (options.optional ? null : ""))}
    />`,
  );
}

export function timeField(draft: AnyDraft, path: string, label: string): TemplateResult {
  return wrap(
    draft,
    path,
    label,
    undefined,
    html`<input
      id=${fieldId(path)}
      type="time"
      aria-label=${label}
      aria-invalid=${invalid(draft, path)}
      .value=${((draft.get(path) as string) ?? "").slice(0, 5)}
      @change=${(event: Event) => {
        if (textOf(event)) draft.set(path, `${textOf(event)}:00`);
      }}
    />`,
  );
}

export function numberField(
  draft: AnyDraft,
  path: string,
  label: string,
  options: {
    help?: Help;
    unit?: string;
    /** Store this many times the entered value, for example 0.01 for a percentage. */
    factor?: number;
    quantity?: { kind: Quantity; units: Units };
    optional?: boolean;
    placeholder?: string;
  } = {},
): TemplateResult {
  const { quantity, factor = 1 } = options;
  const stored = draft.get(path) as number | null;
  const tidy = (value: number) => Number(value.toFixed(6));
  const show = (value: number) =>
    quantity ? quantity.units.show(value, quantity.kind) : tidy(value / factor);
  const unit = quantity ? quantity.units.label(quantity.kind) : options.unit;
  const read = (text: string) => {
    if (!text.trim() && options.optional) return null;
    const value = Number(text.replace(",", "."));
    if (!text.trim() || !Number.isFinite(value)) throw new Error("Enter a number.");
    return quantity ? quantity.units.store(value, quantity.kind) : tidy(value * factor);
  };
  return wrap(
    draft,
    path,
    label,
    options.help,
    html`<div class="suffix">
      <input
        id=${fieldId(path)}
        type="text"
        inputmode="decimal"
        placeholder=${options.placeholder ?? ""}
        aria-invalid=${invalid(draft, path)}
        .value=${draft.text(path, stored === null || stored === undefined ? "" : String(show(stored)))}
        @input=${(event: Event) => draft.type(path, textOf(event), read)}
      />${unit ? html`<span>${unit}</span>` : nothing}
    </div>`,
  );
}

export function selectField(
  draft: AnyDraft,
  path: string,
  label: string,
  choices: Options,
  options: { help?: Help; optional?: string; onPick?: (value: string | null) => void } = {},
): TemplateResult {
  const value = (draft.get(path) as string | null) ?? "";
  const known = choices.some(([key]) => key === value);
  const pick = (event: Event) => {
    const picked = textOf(event) || null;
    draft.set(path, picked);
    options.onPick?.(picked);
  };
  return wrap(
    draft,
    path,
    label,
    options.help,
    html`<select id=${fieldId(path)} aria-invalid=${invalid(draft, path)} @change=${pick}>
      ${options.optional !== undefined || !value
        ? html`<option value="" .selected=${!value}>${options.optional ?? "Choose…"}</option>`
        : nothing}
      ${value && !known ? html`<option value=${value} .selected=${true}>${value} (not found)</option>` : nothing}
      ${choices.map(
        ([key, text]) => html`<option value=${key} .selected=${key === value}>${text}</option>`,
      )}
    </select>`,
  );
}

/** What an entity picker looks up, and where. */
interface Entities {
  source: HassSource;
  domains: string[];
}

function picker(
  path: string,
  label: string,
  value: string,
  { source, domains }: Entities,
  options: { invalid: boolean; empty?: string; exclude?: string[]; onPick: (value: string) => void },
): TemplateResult {
  return html`<mowsense-entity-picker
    id=${fieldId(path)}
    .label=${label}
    .value=${value}
    .empty=${options.empty}
    .source=${source}
    .domains=${domains}
    .exclude=${options.exclude ?? []}
    .invalid=${options.invalid}
    @change=${(event: Event) => {
      const chosen = textOf(event);
      if (options.exclude) (event.target as HTMLInputElement).value = "";
      options.onPick(chosen);
    }}
  ></mowsense-entity-picker>`;
}

export function entityField(
  draft: AnyDraft,
  path: string,
  label: string,
  source: HassSource,
  domains: string[],
  options: { help?: Help; optional?: string } = {},
): TemplateResult {
  const control = picker(path, label, (draft.get(path) as string | null) ?? "", { source, domains }, {
    invalid: Boolean(draft.problem(path)),
    empty: options.optional,
    onPick: (value) => draft.set(path, value || null),
  });
  return wrap(draft, path, label, options.help, control);
}

/** Chooses the button that an action presses. Other actions stay until one is chosen. */
export function buttonField(
  draft: AnyDraft,
  path: string,
  label: string,
  source: HassSource,
  help?: Help,
): TemplateResult {
  const control = picker(
    path,
    label,
    buttonOf((draft.get(path) as Action | undefined) ?? []) ?? "",
    { source, domains: ["button", "input_button"] },
    {
      invalid: Boolean(draft.problem(path)),
      onPick: (value) => {
        draft.forget(path);
        draft.set(path, pressButton(value));
      },
    },
  );
  return wrap(draft, path, label, help, control);
}

export function toggle(
  label: string,
  checked: boolean,
  onChange: (on: boolean) => void,
  help?: Help,
): TemplateResult {
  return html`<div class="field">
    <label class="check"
      ><input
        type="checkbox"
        .checked=${live(checked)}
        @change=${(event: Event) => onChange((event.target as HTMLInputElement).checked)}
      /><span>${label}</span></label
    >
    ${help ? html`<small>${help}</small>` : nothing}
  </div>`;
}

export function toggleField(
  draft: AnyDraft,
  path: string,
  label: string,
  help?: Help,
): TemplateResult {
  return toggle(label, Boolean(draft.get(path)), (on) => draft.set(path, on), help);
}

/** Several choices out of a list, in the order in which they are picked. */
export function listField(
  draft: AnyDraft,
  path: string,
  label: string,
  choices: Options,
  options: { help?: Help; empty?: string; ordered?: boolean; entities?: Entities } = {},
): TemplateResult {
  const values = (draft.get(path) as string[] | null) ?? [];
  const names = new Map(choices);
  const left = choices.filter(([key]) => !values.includes(key));
  const move = (from: number, to: number) => {
    const next = [...values];
    next.splice(to, 0, ...next.splice(from, 1));
    draft.set(path, next);
  };
  const problem = draft.problem(path);
  return html`<div class="field">
    <label for=${fieldId(path)}>${label}</label>
    ${values.map(
      (value, i) => html`<div class="row">
        <span class="grow">${options.ordered ? `${i + 1}. ` : ""}${names.get(value) ?? `${value} (not found)`}</span>
        ${options.ordered
          ? html`<button type="button" aria-label="Move up" ?disabled=${i === 0} @click=${() => move(i, i - 1)}>↑</button>`
          : nothing}
        <button
          type="button"
          aria-label=${`Remove ${names.get(value) ?? value}`}
          @click=${() => draft.set(path, values.filter((item) => item !== value))}
        >
          Remove
        </button>
      </div>`,
    )}
    ${options.entities
      ? picker(path, label, "", options.entities, {
          invalid: Boolean(problem),
          exclude: values,
          onPick: (value) => draft.set(path, [...values, value]),
        })
      : html`<select
      id=${fieldId(path)}
      aria-invalid=${problem ? "true" : "false"}
      ?disabled=${!left.length}
      @change=${(event: Event) => {
        const select = event.target as HTMLSelectElement;
        if (select.value) draft.set(path, [...values, select.value]);
        select.value = "";
      }}
    >
      <option value="">${left.length ? "Add…" : (options.empty ?? "Nothing to add")}</option>
      ${left.map(([key, text]) => html`<option value=${key}>${text}</option>`)}
    </select>`}
    ${options.help ? html`<small>${options.help}</small>` : nothing}
    ${problem ? html`<span class="wrong" role="alert">${problem}</span>` : nothing}
  </div>`;
}

/** Which zones something is about. None chosen is not the same as every zone. */
export function zonesField(
  draft: AnyDraft,
  path: string,
  zones: readonly { id: string; name: string }[],
): TemplateResult {
  const chosen = draft.get(path) as string[] | null;
  const problem = draft.problem(path);
  const pick = (id: string, on: boolean) =>
    draft.set(path, on ? [...(chosen ?? []), id] : (chosen ?? []).filter((item) => item !== id));
  return html`<fieldset class="field">
    <legend>Applies to</legend>
    ${toggle("Every zone", chosen === null, (on) => draft.set(path, on ? null : []))}
    ${chosen === null
      ? nothing
      : zones.map((zone) => toggle(zone.name, chosen.includes(zone.id), (on) => pick(zone.id, on)))}
    ${problem ? html`<span class="wrong" role="alert">${problem}</span>` : nothing}
  </fieldset>`;
}

export function actionField(
  draft: AnyDraft,
  path: string,
  label: string,
  help?: Help,
): TemplateResult {
  return wrap(
    draft,
    path,
    label,
    help,
    html`<textarea
      id=${fieldId(path)}
      spellcheck="false"
      autocapitalize="off"
      aria-invalid=${invalid(draft, path)}
      .value=${draft.text(path, toYaml((draft.get(path) as Action | undefined) ?? []))}
      @input=${(event: Event) => draft.type(path, textOf(event), fromYaml)}
    ></textarea>`,
  );
}

/** Shown while there is something to save. */
export function saveBar(draft: AnyDraft, save: () => void): TemplateResult | typeof nothing {
  if (!draft.dirty && !draft.error) return nothing;
  const error = draft.error;
  const where = error?.path ? `${error.path.replaceAll(".", " › ").replaceAll("_", " ")}: ` : "";
  return html`<div class="savebar">
    <span role="status" class=${error ? "wrong" : ""}
      >${error ? `Not saved. ${where}${error.message}` : "Unsaved changes"}</span
    >
    <button type="button" ?disabled=${draft.saving} @click=${() => draft.discard()}>Discard</button>
    <button type="button" class="primary" ?disabled=${draft.saving} @click=${save}>
      ${draft.saving ? "Saving…" : "Save"}
    </button>
  </div>`;
}
