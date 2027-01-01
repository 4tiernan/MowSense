// Names for the stable codes of MowSense. Status texts come from its translations.
import { entity } from "../../custom_components/mowsense/strings.json";
import type { LogEntry, StartResult } from "./types";

const STATUS: Record<string, string> = entity.sensor.status.state;

const NAMES: Record<string, string> = {
  // Session phases
  checking: "Checking for obstacles",
  opening: "Opening passages",
  starting: "Starting",
  mowing: "Mowing",
  returning: "Returning",
  closing: "Closing passages",
  paused: "Paused",
  recharging: "Recharging",
  waiting_docked: "Waiting in the dock",
  draining: "Going home",
  // Types of starts
  scheduled: "Scheduled",
  force_bypass_weather: "Forced, bypassing weather and growth",
  force_bypass_all: "Forced, bypassing all checks",
  just_mow: "Just Mow",
  // Answers to alert buttons
  alert_mow_started: "The mow is starting.",
  alert_start_rejected: "The mow was not started. See the status of the zone.",
  alert_expired: "This alert is too old for that.",
  alert_skipped: "Skipped for today.",
  alert_not_saved: "The picture could not be saved, so nothing was changed.",
  alert_clean_saved: "Saved as clean. This alert is too old to start a mow.",
  alert_clean_started: "Saved as clean. The mow is starting.",
  alert_clean_waiting: "Saved as clean. The mow waits for the other checks.",
  alert_used: "This alert was already used.",
  alert_unknown: "This alert no longer exists.",
  // Results of commands
  sent: "Sent",
  simulated: "Simulated, because dry run is on",
  refused: "Refused: a mow is active, or the mower may be in the passage",
  failed: "Failed",
  // Why an obstacle check failed
  camera_failed: "The camera gave no picture",
  connection_failed: "The Ollama server could not be reached",
  image_unreadable: "The camera picture could not be read",
  invalid_answer: "The model gave no valid answer",
  not_configured: "No Ollama server and model are set up. Enter them under Settings > Ollama",
  timeout: "It took too long",
  // Dataset folders
  clean: "Clean",
  obstacle: "Obstacle",
  false_positive: "False positive",
};

export function name(code: string | null | undefined): string {
  if (!code) return "";
  const words = code.replaceAll("_", " ");
  return NAMES[code] ?? STATUS[code] ?? words.charAt(0).toUpperCase() + words.slice(1);
}

/** The text of a status or blocker reason. */
export const reason = (code: string): string => STATUS[code] ?? name(code);

export const reasons = (codes: string[]): string => codes.map(reason).join(", ");

export const percent = (share: number | null): string =>
  share === null ? "" : `${Math.round(share * 100)}%`;

export function startMessage(result: StartResult): string {
  if (!result.accepted) return `Not started: ${reasons(result.blockers)}.`;
  const warnings = result.warnings.length ? ` Note: ${reasons(result.warnings)}.` : "";
  return `The mow is starting.${warnings}`;
}

const list = (value: unknown): string[] =>
  Array.isArray(value) ? value.filter((item) => typeof item === "string") : [];

/** One line about a decision log entry. */
export function describeEntry(entry: LogEntry): { title: string; detail: string } {
  const { code, data, kind } = entry;
  const text = (key: string) => (typeof data[key] === "string" ? (data[key] as string) : "");
  const join = (...parts: string[]) => parts.filter(Boolean).join(" · ");
  if (kind === "evaluation" && "start_type" in data) {
    const why = reasons(list(data["blockers"]));
    const title = code === "start_accepted" ? "Start accepted" : "Start rejected";
    return { title, detail: join(name(text("start_type")), why, `by ${text("origin")}`) };
  }
  if (kind === "evaluation") {
    const all = list(data["all"]);
    return all.length
      ? { title: "Not ready", detail: reasons(all) }
      : { title: "Ready to mow", detail: "" };
  }
  if (kind === "command") {
    const result = { title: `Command: ${name(code).toLowerCase()}` };
    return { ...result, detail: join(name(text("result")).split(",")[0]!.split(":")[0]!, name(text("detail"))) };
  }
  if (kind === "session") return { title: `Session: ${name(code).toLowerCase()}`, detail: name(text("reason")) };
  const confidence = typeof data["confidence"] === "number" ? percent(data["confidence"]) : "";
  const switched = text("switch") && `${name(text("switch"))} ${data["on"] ? "on" : "off"}`;
  const why = text("reason") || text("error");
  return {
    title: name(code),
    detail: join(
      switched,
      list(data["objects"]).join(", "),
      confidence,
      why && name(why),
      reasons(list(data["reasons"])),
    ),
  };
}
