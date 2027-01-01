import { css } from "lit";

/** Shared look. Colours come from the Home Assistant theme, light or dark. */
export const styles = css`
  :host {
    display: block;
    color: var(--primary-text-color, #212121);
    --line: var(--divider-color, rgba(0, 0, 0, 0.12));
    --muted: var(--secondary-text-color, #727272);
    --accent: var(--primary-color, #03a9f4);
    --bad: var(--error-color, #db4437);
    --good: var(--success-color, #43a047);
    --caution: var(--warning-color, #ffa600);
  }
  * {
    box-sizing: border-box;
  }
  h2,
  h3,
  p {
    margin: 0;
  }
  h2 {
    font-size: 1.15rem;
    font-weight: 500;
  }
  h3 {
    font-size: 1rem;
    font-weight: 500;
  }
  .stack {
    display: flex;
    flex-direction: column;
    gap: 16px;
  }
  .card {
    display: flex;
    flex-direction: column;
    gap: 12px;
    min-width: 0;
    padding: 16px;
    background: var(--ha-card-background, var(--card-background-color, #fff));
    border: 1px solid var(--ha-card-border-color, var(--line));
    border-radius: var(--ha-card-border-radius, 12px);
  }
  /* Below the header when a link goes to it. */
  .card[id] {
    scroll-margin-top: calc(var(--header-height, 56px) + 60px);
  }
  pre {
    margin: 0;
    padding: 10px 12px;
    overflow-x: auto;
    font-size: 0.8125rem;
    background: var(--secondary-background-color, #f5f5f5);
    border-radius: 6px;
  }
  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 220px), 1fr));
    gap: 12px 16px;
    align-items: start;
  }
  .cards {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(min(100%, 340px), 1fr));
    gap: 16px;
  }
  .row {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
  }
  .row > .grow {
    flex: 1 1 160px;
    min-width: 0;
  }
  .muted,
  small {
    color: var(--muted);
    font-size: 0.875rem;
  }
  .field {
    display: flex;
    flex-direction: column;
    gap: 4px;
    min-width: 0;
  }
  .field > label,
  legend {
    font-size: 0.875rem;
    font-weight: 500;
  }
  .wrong {
    color: var(--bad);
    font-size: 0.875rem;
  }
  fieldset {
    min-width: 0;
    margin: 0;
    padding: 0;
    border: 0;
  }
  fieldset:disabled {
    opacity: 0.75;
  }
  input,
  select,
  textarea,
  button {
    font: inherit;
    color: inherit;
  }
  input:not([type="checkbox"]),
  select,
  textarea {
    width: 100%;
    min-width: 0;
    min-height: 40px;
    padding: 8px;
    background: var(--input-fill-color, var(--secondary-background-color, #f5f5f5));
    border: 1px solid var(--line);
    border-radius: 6px;
  }
  option {
    color: var(--primary-text-color, #212121);
    background: var(--card-background-color, #fff);
  }
  textarea {
    min-height: 130px;
    font-family: ui-monospace, Consolas, monospace;
    font-size: 0.875rem;
    resize: vertical;
  }
  [aria-invalid="true"] {
    border-color: var(--bad) !important;
  }
  .suffix {
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .suffix span {
    color: var(--muted);
    white-space: nowrap;
  }
  .check {
    display: flex;
    align-items: center;
    gap: 10px;
    min-height: 40px;
    cursor: pointer;
  }
  input[type="checkbox"] {
    flex: none;
    width: 20px;
    height: 20px;
    margin: 0;
    accent-color: var(--accent);
  }
  button {
    min-height: 40px;
    padding: 8px 14px;
    background: transparent;
    border: 1px solid var(--line);
    border-radius: 20px;
    cursor: pointer;
  }
  button:hover:not(:disabled) {
    background: var(--secondary-background-color, #f5f5f5);
  }
  button:disabled {
    opacity: 0.5;
    cursor: default;
  }
  button.primary {
    color: var(--text-primary-color, #fff);
    background: var(--accent);
    border-color: var(--accent);
  }
  button.danger {
    color: var(--bad);
    border-color: var(--bad);
  }
  button[aria-pressed="true"],
  button[aria-selected="true"] {
    border-color: var(--accent);
    box-shadow: inset 0 0 0 1px var(--accent);
  }
  :focus-visible {
    outline: 2px solid var(--accent);
    outline-offset: 2px;
  }
  .note {
    padding: 10px 12px;
    border-left: 4px solid var(--accent);
    border-radius: 4px;
    background: var(--secondary-background-color, #f5f5f5);
    font-size: 0.9rem;
    overflow-wrap: anywhere;
  }
  .note.caution {
    border-left-color: var(--caution);
  }
  .note.bad {
    border-left-color: var(--bad);
  }
  .note.good {
    border-left-color: var(--good);
  }
  .savebar {
    position: sticky;
    bottom: 8px;
    z-index: 2;
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
    padding: 12px 16px;
    background: var(--card-background-color, #fff);
    border: 1px solid var(--accent);
    border-radius: 12px;
    box-shadow: 0 2px 12px rgba(0, 0, 0, 0.25);
  }
  .savebar > :first-child {
    flex: 1 1 180px;
    min-width: 0;
    overflow-wrap: anywhere;
  }
  dl {
    display: grid;
    grid-template-columns: auto minmax(0, 1fr);
    gap: 6px 16px;
    margin: 0;
  }
  dt {
    color: var(--muted);
  }
  dd {
    margin: 0;
    overflow-wrap: anywhere;
  }
`;
