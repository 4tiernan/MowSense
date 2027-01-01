import { LitElement, css, html, nothing, type PropertyValues } from "lit";
import type { Hass } from "./types";
import { define } from "./page";

/** A picture from MowSense. Its URL is signed, because images send no login. */
export class MowSenseImage extends LitElement {
  static override properties = {
    path: {},
    alt: {},
    url: { state: true },
    failed: { state: true },
    large: { state: true },
  };
  static override styles = css`
    :host {
      display: block;
    }
    button {
      display: block;
      width: 100%;
      min-height: 80px;
      max-height: 80vh;
      padding: 0;
      overflow: auto;
      color: inherit;
      font: inherit;
      background: var(--secondary-background-color, #f5f5f5);
      border: 0;
      border-radius: 6px;
      cursor: zoom-in;
    }
    button.large {
      cursor: zoom-out;
    }
    img {
      display: block;
      width: 100%;
    }
    .large img {
      width: auto;
      max-width: none;
    }
  `;

  hass!: Hass;
  path = "";
  alt = "";
  private url = "";
  private failed = false;
  private large = false;

  protected override willUpdate(changed: PropertyValues): void {
    if (changed.has("path")) void this.sign(this.path);
  }

  private async sign(path: string): Promise<void> {
    [this.url, this.failed] = ["", false];
    try {
      const signed = await this.hass.callWS<{ path: string }>({
        type: "auth/sign_path",
        path: `/api/mowsense/${path}`,
        expires: 3600,
      });
      if (path === this.path) this.url = this.hass.hassUrl(signed.path);
    } catch {
      if (path === this.path) this.failed = true;
    }
  }

  protected override render() {
    if (this.failed) return html`<p>This picture is not available any more.</p>`;
    return html`<button
      type="button"
      class=${this.large ? "large" : ""}
      aria-label=${`${this.alt}. ${this.large ? "Show smaller" : "Show larger"}`}
      @click=${() => (this.large = !this.large)}
    >
      ${this.url
        ? html`<img src=${this.url} alt=${this.alt} loading="lazy" @error=${() => (this.failed = true)} />`
        : nothing}
    </button>`;
  }
}

define("mowsense-image", MowSenseImage);

export const picture = (hass: Hass, path: string, alt: string) =>
  html`<mowsense-image .hass=${hass} .path=${path} .alt=${alt}></mowsense-image>`;
