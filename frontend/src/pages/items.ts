import { html, nothing, type TemplateResult } from "lit";
import { Draft } from "../draft";
import { saveBar } from "../form";
import { Page } from "../page";

interface Item {
  id: string;
  name: string;
}

/** A page with a list of items and a form for the chosen one. */
export abstract class ItemPage<T extends Item> extends Page {
  protected draft = new Draft<T>(this);
  /** The ID of the chosen item, "" for a new one. */
  private chosen: string | null = null;

  protected abstract readonly command: string;
  protected abstract readonly noun: string;
  protected abstract items(): T[];
  protected abstract blank(): Omit<T, "id">;
  protected abstract fields(item: T): TemplateResult;
  protected abstract intro(): TemplateResult;

  override get form() {
    return this.draft;
  }

  private async choose(id: string): Promise<void> {
    if (this.draft.dirty) {
      const question = { title: "Discard changes?", text: "They are not saved.", confirm: "Discard" };
      if (!(await this.app.ask(question))) return;
    }
    this.chosen = id;
    this.draft.reset(id, this.source(id));
    this.requestUpdate();
  }

  private source(id: string): T {
    return this.items().find((item) => item.id === id) ?? ({ id: "", ...this.blank() } as T);
  }

  private async save(): Promise<void> {
    const isNew = this.chosen === "";
    const { id: _, ...everything } = this.draft.value;
    const fields = isNew ? { changes: everything } : { item_id: this.chosen, changes: this.draft.changes };
    let id = "";
    const saved = await this.draft.save(async () => {
      id = (await this.app.call<{ id: string }>(`${this.command}/save`, fields)).id;
    });
    if (!saved) return;
    if (isNew) {
      this.chosen = id;
      this.draft.reset(id, { ...this.draft.value, id });
    }
    this.app.notify("Saved.");
    this.requestUpdate();
  }

  private async deleteItem(item: T): Promise<void> {
    const question = { title: `Delete ${item.name}?`, text: this.deleteText(item), confirm: "Delete" };
    if (!(await this.app.ask(question))) return;
    const fields = { item_id: item.id };
    const done = await this.run(`${this.command}/delete`, fields, `${item.name} was deleted.`);
    if (done !== undefined) this.chosen = null;
    this.requestUpdate();
  }

  protected deleteText(_item: T): string {
    return "This cannot be undone.";
  }

  protected extra(_item: T): TemplateResult | typeof nothing {
    return nothing;
  }

  protected override content() {
    const items = this.items();
    // Right after adding one, the list does not have it yet.
    const found = items.find((item) => item.id === this.chosen);
    if (this.chosen === null && items[0]) this.chosen = items[0].id;
    const id = this.chosen;
    const item = found ?? items.find((entry) => entry.id === id);
    if (id !== null && item) this.draft.load(id, item);
    const shown = id !== null && (item || id === this.draft.value?.id);
    return html`
      ${this.intro()} ${this.viewOnly()}
      <div class="row" role="group" aria-label=${this.noun}>
        ${items.map(
          (entry) =>
            html`<button
              type="button"
              aria-pressed=${entry.id === id ? "true" : "false"}
              @click=${() => this.choose(entry.id)}
            >
              ${entry.name}
            </button>`,
        )}
        ${this.app.isAdmin
          ? html`<button type="button" aria-pressed=${id === "" ? "true" : "false"} @click=${() => this.choose("")}>
              + Add ${this.noun}
            </button>`
          : items.length
            ? nothing
            : html`<span class="muted">There are none.</span>`}
      </div>
      ${shown
        ? html`<fieldset class="stack" ?disabled=${!this.app.isAdmin}>${this.fields(this.draft.value)}</fieldset>
            ${item && this.app.isAdmin
              ? html`${this.extra(item)}
                  <div class="row">
                    <button type="button" class="danger" ?disabled=${this.working} @click=${() => this.deleteItem(item)}>
                      Delete ${this.noun}
                    </button>
                  </div>`
              : nothing}
            ${saveBar(this.draft, () => this.save())}`
        : nothing}
    `;
  }
}
