import { css, html, nothing, svg, type PropertyValues } from "lit";
import { Draft } from "../draft";
import { entityField, numberField, saveBar, selectField } from "../form";
import { picture } from "../image";
import { Page, define } from "../page";
import { clampPoint, crossesItself, insertPoint } from "../polygon";
import { styles } from "../styles";
import { name, percent } from "../text";
import type { Frame, Point, Reference, VisionEvent, Zone } from "../types";

type CameraSettings = Pick<Zone, "camera_entity_id" | "polygon" | "vision">;

const MAX_REFERENCES = 4;
const NUDGE = 0.005;
const ARROWS: Record<string, Point> = {
  ArrowLeft: [-NUDGE, 0],
  ArrowRight: [NUDGE, 0],
  ArrowUp: [0, -NUDGE],
  ArrowDown: [0, NUDGE],
};

class CameraPage extends Page {
  static override styles = [
    styles,
    css`
      .drawing {
        position: relative;
        line-height: 0;
      }
      .drawing img,
      .preview {
        display: block;
        width: 100%;
        border-radius: 6px;
      }
      .drawing svg {
        position: absolute;
        inset: 0;
        width: 100%;
        height: 100%;
        cursor: crosshair;
      }
      polygon {
        fill: rgba(255, 214, 0, 0.25);
        stroke: #ffd600;
        stroke-width: 2px;
        vector-effect: non-scaling-stroke;
      }
      .crossing polygon {
        fill: rgba(219, 68, 55, 0.3);
        stroke: #db4437;
      }
      .handle {
        position: absolute;
        width: 36px;
        height: 36px;
        min-height: 0;
        padding: 0;
        transform: translate(-50%, -50%);
        border: 0;
        background: transparent;
        cursor: grab;
        touch-action: none;
      }
      .handle::after {
        content: "";
        position: absolute;
        inset: 10px;
        border: 2px solid #fff;
        border-radius: 50%;
        background: #212121;
      }
      .handle[aria-pressed="true"] {
        box-shadow: none;
      }
      .handle[aria-pressed="true"]::after {
        inset: 7px;
        background: #03a9f4;
      }
    `,
  ];

  private draft = new Draft<CameraSettings>(this);
  private frame: Frame | null = null;
  private mask = "";
  private loading = false;
  /** Counts requests for pictures, so that an old answer is not shown. */
  private loads = 0;
  /** The camera that the picture is from. */
  private shownCamera: string | null = null;
  private selected = -1;
  private dragging = -1;
  private undo: Point[][] = [];
  private references: Reference[] | null = null;
  private shownZone = "";
  private referencesAt = -1;
  private test: VisionEvent | null = null;
  private stopTest: (() => void) | null = null;

  override get form() {
    return this.draft;
  }

  override disconnectedCallback(): void {
    super.disconnectedCallback();
    this.stopTest?.();
  }

  protected override willUpdate(_changed: PropertyValues): void {
    const { zone, overview } = this.app;
    if (!zone) return;
    if (zone.id !== this.shownZone) {
      this.shownZone = zone.id;
      this.stopTest?.();
      [this.shownCamera, this.frame, this.mask, this.references, this.test] = [null, null, "", null, null];
      [this.selected, this.undo, this.referencesAt] = [-1, [], -1];
    }
    const { camera_entity_id, polygon, vision } = zone;
    this.draft.load(zone.id, { camera_entity_id, polygon, vision });
    // Show the picture at once, also after another camera was chosen.
    const camera = this.draft.value.camera_entity_id;
    if (this.app.isAdmin && camera !== this.shownCamera) {
      [this.shownCamera, this.frame, this.mask, this.loading] = [camera, null, "", false];
      this.loads++;
      if (camera) void this.loadFrame();
    }
    // Also when one was added with the button entity.
    const count = overview.zones[zone.id]?.references ?? 0;
    if (count !== this.referencesAt) {
      this.referencesAt = count;
      void this.loadReferences();
    }
  }

  private async loadReferences(): Promise<void> {
    const id = this.shownZone;
    const size = this.frame ? { frame_size: [this.frame.width, this.frame.height] } : {};
    const found = await this.run<Reference[]>("references/list", { zone_id: id, ...size });
    if (found && id === this.shownZone) this.references = found;
    this.requestUpdate();
  }

  private async loadFrame(polygon: Point[] = []): Promise<void> {
    const { camera_entity_id: camera } = this.draft.value;
    if (!camera) return;
    const load = ++this.loads;
    this.loading = true;
    const frame = await this.run<Frame>("polygon/preview", { camera_entity_id: camera, polygon });
    if (load !== this.loads) return;
    this.loading = false;
    this.requestUpdate();
    if (!frame) return;
    if (polygon.length) {
      this.mask = frame.image;
    } else {
      this.frame = frame;
      void this.loadReferences();
    }
  }

  private async save(zone: Zone): Promise<void> {
    const { changes } = this.draft;
    const saved = await this.draft.save(() => this.app.call("zone/save", { item_id: zone.id, changes }));
    if (saved) this.app.notify("Saved.");
  }

  // --- Drawing ---

  private change(points: Point[], remember = true): void {
    if (remember) this.undo.push(this.draft.value.polygon);
    this.mask = "";
    this.draft.set("polygon", points);
  }

  private pointAt(event: MouseEvent): Point {
    const box = this.renderRoot.querySelector(".drawing")!.getBoundingClientRect();
    return clampPoint((event.clientX - box.left) / box.width, (event.clientY - box.top) / box.height);
  }

  private addPoint(event: MouseEvent): void {
    const point = this.pointAt(event);
    const points = insertPoint(this.draft.value.polygon, point, this.frame!.width / this.frame!.height);
    this.change(points);
    this.selected = points.indexOf(point);
  }

  private moveTo(index: number, point: Point): void {
    this.change(
      this.draft.value.polygon.map((item, i) => (i === index ? point : item)),
      false,
    );
  }

  private grab(event: PointerEvent, index: number): void {
    (event.target as Element).setPointerCapture(event.pointerId);
    this.undo.push(this.draft.value.polygon);
    this.dragging = this.selected = index;
    this.requestUpdate();
  }

  private nudge(event: KeyboardEvent, index: number): void {
    if (event.key === "Delete") return this.removePoint(index);
    const step = ARROWS[event.key];
    const point = this.draft.value.polygon[index];
    if (!step || !point) return;
    event.preventDefault();
    this.undo.push(this.draft.value.polygon);
    this.moveTo(index, clampPoint(point[0] + step[0], point[1] + step[1]));
  }

  private removePoint(index: number): void {
    this.selected = -1;
    this.change(this.draft.value.polygon.filter((_, i) => i !== index));
  }

  private drawing(frame: Frame) {
    const { polygon } = this.draft.value;
    const points = polygon.map(([x, y]) => `${x * frame.width},${y * frame.height}`).join(" ");
    const crossing = crossesItself(polygon);
    return html`
      <div class="drawing ${crossing ? "crossing" : ""}">
        <img src=${frame.image} alt="Current camera picture" />
        <svg
          viewBox="0 0 ${frame.width} ${frame.height}"
          preserveAspectRatio="none"
          role="presentation"
          @click=${(event: MouseEvent) => this.addPoint(event)}
        >
          ${svg`<polygon points=${points}></polygon>`}
        </svg>
        ${polygon.map(
          ([x, y], i) =>
            html`<button
              type="button"
              class="handle"
              style="left: ${x * 100}%; top: ${y * 100}%"
              aria-label="Point ${i + 1}"
              aria-pressed=${i === this.selected ? "true" : "false"}
              @focus=${() => {
                this.selected = i;
                this.requestUpdate();
              }}
              @pointerdown=${(event: PointerEvent) => this.grab(event, i)}
              @pointermove=${(event: PointerEvent) => {
                if (this.dragging === i) this.moveTo(i, this.pointAt(event));
              }}
              @pointerup=${() => (this.dragging = -1)}
              @pointercancel=${() => (this.dragging = -1)}
              @keydown=${(event: KeyboardEvent) => this.nudge(event, i)}
            ></button>`,
        )}
      </div>
      <small>
        Tap the picture to add a point, and drag points to move them. With the keyboard, use the arrow keys and Delete.
      </small>
      ${crossing ? html`<p class="wrong" role="alert">The outline crosses itself. Move a point to fix it.</p>` : nothing}
      <div class="row">
        <button
          type="button"
          ?disabled=${!this.undo.length}
          @click=${() => {
            this.selected = -1;
            this.change(this.undo.pop()!, false);
          }}
        >
          Undo
        </button>
        <button type="button" ?disabled=${this.selected < 0} @click=${() => this.removePoint(this.selected)}>
          Remove point
        </button>
        <button type="button" ?disabled=${!polygon.length} @click=${() => this.change([])}>Clear</button>
        <button type="button" ?disabled=${polygon.length < 3 || crossing || this.loading} @click=${() => this.loadFrame(polygon)}>
          Preview mask
        </button>
      </div>
      ${this.mask
        ? html`<img class="preview" src=${this.mask} alt="Mask preview: everything outside the area is dark" />
            <small>This is what the model sees of the current picture.</small>`
        : nothing}
    `;
  }

  private area() {
    const { camera_entity_id: camera, polygon } = this.draft.value;
    const problem = this.draft.problem("polygon");
    return html`<section class="card">
      <h2>Camera and area</h2>
      ${entityField(this.draft, "camera_entity_id", "Camera", this.app, ["camera"], {
        optional: "No camera",
        help: "Zones without a camera and an area are mowed without an obstacle check.",
      })}
      ${!this.app.isAdmin
        ? html`<p>${polygon.length ? `An area with ${polygon.length} points is set.` : "No area is set."}</p>`
        : camera
          ? html`<div class="row">
                <button type="button" ?disabled=${this.loading} @click=${() => this.loadFrame()}>
                  ${this.loading ? "Loading…" : this.frame ? "New picture" : "Show picture"}
                </button>
                <span class="muted">${polygon.length ? `${polygon.length} points` : "No area is set yet"}</span>
              </div>
              ${this.frame ? this.drawing(this.frame) : nothing}`
          : nothing}
      ${problem ? html`<p class="wrong" role="alert">${problem}</p>` : nothing}
    </section>`;
  }

  private settings() {
    return html`<section class="card">
      <h2>Obstacle check</h2>
      <div class="grid">
        ${selectField(
          this.draft,
          "vision.failure_policy",
          "If a check fails",
          [
            ["fail_closed", "Do not mow today"],
            ["fail_open", "Mow anyway"],
          ],
          { help: "For example if the camera or the Ollama server does not answer." },
        )}
        ${numberField(this.draft, "vision.confidence_threshold", "Confidence needed", {
          unit: "%",
          factor: 0.01,
          help: "A less certain “clear” counts as an obstacle.",
        })}
        ${numberField(this.draft, "vision.min_sun_elevation", "Lowest sun", { unit: "° above the horizon" })}
        ${numberField(this.draft, "vision.min_brightness", "Darkest picture", {
          unit: "of 255",
          help: "Mean brightness inside the area.",
        })}
      </div>
    </section>`;
  }

  // --- References ---

  private async changeReferences(command: string, fields: object, message: string): Promise<void> {
    await this.run(`references/${command}`, { ...fields }, message);
    await this.loadReferences();
  }

  private referenceCard(zone: Zone) {
    const { isAdmin, units, hass } = this.app;
    const items = this.references;
    const ready = zone.camera_entity_id !== null && zone.polygon.length > 0;
    const remove = async (item: Reference) => {
      const text = "Checks will no longer compare the lawn with this picture.";
      if (await this.app.ask({ title: "Delete this reference?", text, confirm: "Delete" })) {
        await this.changeReferences("delete", { reference_id: item.id }, "The reference was deleted.");
      }
    };
    return html`<section class="card">
      <h2>Clean references</h2>
      <p class="muted">
        Pictures of the lawn without obstacles, which the model compares with the current one. Use 2 to
        ${MAX_REFERENCES}, in different light. Look at them closely: a picture with an obstacle can hide a real one.
      </p>
      ${items && items.length < 2
        ? html`<p class="note caution" data-hint="references">
            ${items.length ? "There is only 1 reference." : "There are no references."} Add at least 2 for reliable checks.
          </p>`
        : nothing}
      <div class="cards">
        ${(items ?? []).map(
          (item) =>
            html`<div class="stack" data-reference=${item.id}>
              ${picture(hass, `reference/${item.id}`, `Clean reference of ${units.time(item.at)}`)}
              <small>${units.time(item.at)}, ${item.width} × ${item.height}${item.pinned ? ", pinned" : ""}</small>
              ${item.mismatched
                ? html`<p class="note bad" data-hint="mismatched">
                    Not used: its shape differs from the current camera picture. Delete it and add a new one.
                  </p>`
                : nothing}
              ${isAdmin
                ? html`<div class="row">
                    <button
                      type="button"
                      ?disabled=${this.working}
                      @click=${() =>
                        this.changeReferences(
                          "pin",
                          { reference_id: item.id, pinned: !item.pinned },
                          item.pinned ? "Unpinned." : "Pinned. New references will not replace it.",
                        )}
                    >
                      ${item.pinned ? "Unpin" : "Pin"}
                    </button>
                    <button type="button" class="danger" ?disabled=${this.working} @click=${() => remove(item)}>Delete</button>
                  </div>`
                : nothing}
            </div>`,
        )}
      </div>
      ${isAdmin
        ? html`<div class="row">
              <button
                type="button"
                ?disabled=${!ready || this.working}
                @click=${() => this.changeReferences("capture", { zone_id: zone.id }, "The reference was saved.")}
              >
                Mark the lawn as clean now
              </button>
            </div>
            <small>
              ${ready
                ? `Takes a new picture and never starts a mow. With ${MAX_REFERENCES} references, it replaces the most similar one that is not pinned.`
                : "Save a camera and an area first."}
            </small>`
        : nothing}
    </section>`;
  }

  // --- Test Vision Now ---

  private async runTest(zone: Zone): Promise<void> {
    this.stopTest?.();
    let current = true;
    let unsubscribe: (() => Promise<void> | void) | null = null;
    const stop = () => {
      current = false;
      this.stopTest = null;
      void unsubscribe?.();
    };
    this.stopTest = stop;
    this.test = { state: "running" };
    this.requestUpdate();
    try {
      unsubscribe = await this.app.hass.connection.subscribeMessage<VisionEvent>(
        (event) => {
          if (!current) return;
          this.test = event;
          this.requestUpdate();
          if (event.state === "done" || event.state === "error") stop();
        },
        { type: "mowsense/vision/test", zone_id: zone.id },
      );
      if (!current) void unsubscribe();
    } catch (error) {
      if (!current) return;
      const text = (error as { message?: string }).message ?? "The test could not be started.";
      this.test = { state: "error", error: null, text };
      stop();
      this.requestUpdate();
    }
  }

  private testCard(zone: Zone) {
    const { test } = this;
    const { ollama } = this.config;
    const ready = zone.camera_entity_id !== null && zone.polygon.length > 0;
    const waiting = test?.state === "queued" || test?.state === "running";
    return html`<section class="card">
      <h2>Test</h2>
      ${ollama.url && ollama.model
        ? nothing
        : html`<div class="note caution" data-hint="ollama">
            <p>Obstacle checks need an Ollama server and a model. ${ollama.url ? "No model is chosen yet." : "No server is set up yet."}</p>
            <div class="row">
              <button type="button" @click=${() => this.app.open("settings", "ollama")}>Open the Ollama settings</button>
            </div>
          </div>`}
      <div class="row">
        <button type="button" class="primary" ?disabled=${!ready || waiting} @click=${() => this.runTest(zone)}>
          Test Vision Now
        </button>
        ${waiting
          ? html`<button
              type="button"
              @click=${() => {
                this.stopTest?.();
                this.test = null;
                this.requestUpdate();
              }}
            >
              Cancel
            </button>`
          : nothing}
      </div>
      <small>
        ${ready
          ? "Checks the lawn with the saved settings. It never starts a mow and does not change the obstacle state."
          : "Save a camera and an area first."}
      </small>
      <div role="status" data-test=${test?.state ?? ""}>
        ${!test
          ? nothing
          : test.state === "queued"
            ? "Queued: another check is running."
            : test.state === "running"
              ? "Running…"
              : test.state === "error"
                ? html`<p class="note bad">${test.text}</p>`
                : html`<div class="stack">
                    <p class="note ${test.status === "clear" ? "good" : "caution"}">
                      <strong>${test.status === "obstacle" ? "Not clear" : name(test.status)}</strong>${test.confidence === null ? "" : ` (${percent(test.confidence)})`}${test.objects.length
                        ? `: ${test.objects.join(", ")}`
                        : ""}.
                      ${test.reasoning} ${test.error ? `${name(test.error)}.` : ""}
                    </p>
                    ${test.model
                      ? html`<small>${test.model}, ${((test.latency_ms ?? 0) / 1000).toFixed(1)} s</small>`
                      : nothing}
                    ${test.image ? html`<img class="preview" src=${test.image} alt="The picture that was checked" />` : nothing}
                  </div>`}
      </div>
    </section>`;
  }

  protected override content() {
    const { zone, isAdmin } = this.app;
    if (!zone) return this.zonePicker();
    return html`
      ${this.zonePicker()} ${this.viewOnly()}
      <p class="note caution">
        Obstacle detection is a convenience, not a safety device. Never rely on it to protect people, pets or property.
      </p>
      <fieldset class="stack" ?disabled=${!isAdmin}>${this.area()} ${this.settings()}</fieldset>
      ${this.referenceCard(zone)} ${isAdmin ? this.testCard(zone) : nothing}
      ${saveBar(this.draft, () => this.save(zone))}
    `;
  }
}

define("mowsense-camera", CameraPage);
