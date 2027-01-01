import { LitElement, css, html } from "lit";

/** Root element of the MowSense sidebar panel. */
export class MowSensePanel extends LitElement {
  static override styles = css`
    :host {
      display: block;
      padding: 16px;
      color: var(--primary-text-color);
      background: var(--primary-background-color);
    }
  `;

  protected override render() {
    return html`<h1>MowSense</h1>`;
  }
}

declare global {
  interface HTMLElementTagNameMap {
    "mowsense-panel": MowSensePanel;
  }
}

if (!customElements.get("mowsense-panel")) {
  customElements.define("mowsense-panel", MowSensePanel);
}
