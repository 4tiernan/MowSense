import { dump, load } from "js-yaml";
import type { ReactiveControllerHost } from "lit";
import type { Action } from "./types";

type Json = Record<string, unknown>;

const copy = <T>(value: T): T => structuredClone(value);
const same = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b);

export function toYaml(action: Action): string {
  return action.length ? dump(action).trimEnd() : "";
}

/** Read a Home Assistant action. Throws an Error with a message for people. */
export function fromYaml(text: string): Action {
  if (!text.trim()) return [];
  let value: unknown;
  try {
    value = load(text);
  } catch (error) {
    const message = error instanceof Error ? error.message.split("\n")[0] : "";
    throw new Error(`This is not valid YAML: ${message}`);
  }
  const actions = Array.isArray(value) ? value : [value];
  if (!actions.every((item) => typeof item === "object" && item !== null)) {
    throw new Error("Enter a list of Home Assistant actions.");
  }
  return actions as Action;
}

/** An action that presses a button entity. */
export function pressButton(entityId: string): Action {
  const domain = entityId.split(".")[0];
  return [{ action: `${domain}.press`, target: { entity_id: entityId } }];
}

/** The button that an action presses, or null if it does anything else. */
export function buttonOf(action: Action): string | null {
  const target = action[0]?.["target"] as { entity_id?: unknown } | undefined;
  const id = target?.entity_id;
  return typeof id === "string" && /^(input_)?button\./.test(id) && same(action, pressButton(id)) ? id : null;
}

/** What a server error says and which field it is about. */
export interface FieldError {
  path: string;
  message: string;
}

export function readError(error: unknown): FieldError {
  const message = (error as { message?: string } | null)?.message ?? "Something went wrong.";
  // "zones[0].turf.t_opt: must be above t_base"
  const match = /^([a-z_]+(?:\[\d+\]|\.[a-z_]+)*): (.*)$/s.exec(message);
  if (!match) return { path: "", message };
  const path = match[1]!
    .replace(/^(zones|passages|occupancy_rules)\[\d+\]\./, "")
    .replace(/\[(\d+)\]/g, ".$1");
  return { path, message: match[2]! };
}

/** Edited values of a form. Nothing is sent until they are saved. */
export class Draft<T extends object> {
  value!: T;
  error: FieldError | null = null;
  saving = false;
  private original!: T;
  private key: string | null = null;
  /** What was typed where it differs from the stored form, such as "1." */
  private typed = new Map<string, string>();
  private invalid = new Map<string, string>();

  constructor(private readonly host: ReactiveControllerHost) {}

  /** Show a source. Newer data does not replace values that are being edited. */
  load(key: string, source: T): void {
    if (this.key === key && (this.dirty || same(this.original, source))) return;
    this.reset(key, source);
  }

  /** Start from a source that is not saved yet. */
  reset(key: string, source: T): void {
    this.key = key;
    this.original = source;
    this.value = copy(source);
    this.error = null;
    this.typed.clear();
    this.invalid.clear();
  }

  discard(): void {
    this.reset(this.key ?? "", this.original);
    this.host.requestUpdate();
  }

  get dirty(): boolean {
    return this.key !== null && (this.invalid.size > 0 || !same(this.original, this.value));
  }

  /** The top-level fields that were edited. */
  get changes(): Partial<T> {
    const [before, after] = [this.original as Json, this.value as Json];
    const edited = Object.entries(after).filter(([key, value]) => !same(before[key], value));
    return Object.fromEntries(edited) as Partial<T>;
  }

  get(path: string): unknown {
    return path
      .split(".")
      .reduce<unknown>((value, key) => (value as Json | null | undefined)?.[key], this.value);
  }

  set(path: string, value: unknown): void {
    const keys = path.split(".");
    const last = keys.pop()!;
    const parent = keys.reduce<unknown>((item, key) => (item as Json)[key], this.value) as Json;
    parent[last] = value;
    this.touch(path);
  }

  /** Forget what was typed below a path, for when the items of a list move. */
  forget(path: string): void {
    for (const map of [this.typed, this.invalid]) {
      for (const key of map.keys()) if (key.startsWith(path)) map.delete(key);
    }
  }

  /** Take text that first has to be read. ``read`` throws if it cannot be. */
  type(path: string, text: string, read: (text: string) => unknown): void {
    this.typed.set(path, text);
    try {
      this.set(path, read(text));
      this.invalid.delete(path);
    } catch (error) {
      this.invalid.set(path, (error as Error).message);
      this.touch(path);
    }
    this.host.requestUpdate();
  }

  text(path: string, fallback: string): string {
    return this.typed.get(path) ?? fallback;
  }

  problem(path: string): string | null {
    const found = this.invalid.get(path);
    if (found) return found;
    return this.error?.path === path ? this.error.message : null;
  }

  /** Save, and return whether it worked. ``send`` stores the values. */
  async save(send: () => Promise<unknown>): Promise<boolean> {
    if (this.saving) return false;
    if (this.invalid.size) {
      this.error = { path: "", message: "Correct the marked fields first." };
      this.host.requestUpdate();
      return false;
    }
    const sent = copy(this.value); // edits made from here on are not in it
    this.saving = true;
    this.error = null;
    this.host.requestUpdate();
    try {
      await send();
      this.original = sent;
      if (!this.dirty) this.typed.clear();
      return true;
    } catch (error) {
      this.error = readError(error);
      return false;
    } finally {
      this.saving = false;
      this.host.requestUpdate();
    }
  }

  private touch(path: string): void {
    if (this.error?.path === path || this.error?.path === "") this.error = null;
    this.host.requestUpdate();
  }
}
