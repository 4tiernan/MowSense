// The mowing windows of a zone, which two pages edit.
import { html, nothing } from "lit";
import type { Draft } from "../draft";
import { timeField, toggle } from "../form";
import type { Zone } from "../types";
import { DAYS } from "../week";

export function windowFields(draft: Draft<Pick<Zone, "windows">>) {
  const { windows } = draft.value;
  const copyToAll = () =>
    draft.set(
      "windows",
      windows.map((window) => window && { ...(windows.find(Boolean) ?? window) }),
    );
  return html`<div class="stack" data-windows>
    ${DAYS.map((day, i) => {
      const path = `windows.${i}`;
      const on = windows[i] !== null;
      return html`<div class="row">
        <div class="grow">
          ${toggle(day, on, (checked) =>
            draft.set(path, checked ? { start: "10:00:00", latest_start: "15:00:00" } : null),
          )}
        </div>
        ${on
          ? html`<div class="grow">${timeField(draft, `${path}.start`, "Preferred start")}</div>
              <div class="grow">${timeField(draft, `${path}.latest_start`, "Latest start")}</div>`
          : html`<span class="grow muted">No mowing</span>`}
      </div>`;
    })}
    ${windows.filter(Boolean).length > 1
      ? html`<div class="row">
          <button type="button" @click=${copyToAll}>Use the first day's times for all days</button>
        </div>`
      : nothing}
  </div>`;
}
