// Turns windows, quiet hours and blockouts into bars of a week.
import type { Config, Zone } from "./types";

export const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
const DAY_MINUTES = 24 * 60;

export interface Bar {
  kind: "window" | "quiet" | "blockout";
  label: string;
  /** Minutes since midnight. */
  from: number;
  to: number;
}

export function minutes(time: string): number {
  const [hours = 0, mins = 0] = time.split(":").map(Number);
  return hours * 60 + mins;
}

export const shortTime = (time: string): string => time.slice(0, 5);

/** The bars of each day from Monday. Whatever passes midnight continues the next day. */
export function weekBars(config: Config, zone: Zone): Bar[][] {
  const week: Bar[][] = DAYS.map(() => []);
  const block = (day: number, kind: Bar["kind"], label: string, start: string, end: string) => {
    const [from, to] = [minutes(start), minutes(end)];
    if (to > from) {
      week[day]!.push({ kind, label, from, to });
      return;
    }
    week[day]!.push({ kind, label, from, to: DAY_MINUTES });
    if (to > 0) week[(day + 1) % 7]!.push({ kind, label, from: 0, to });
  };
  DAYS.forEach((_, day) => {
    const window = zone.windows[day];
    if (window) {
      const { start, latest_start: latest } = window;
      const label = `May start ${shortTime(start)}–${shortTime(latest)}`;
      week[day]!.push({ kind: "window", label, from: minutes(start), to: minutes(latest) });
    }
    const quiet = config.quiet_hours;
    if (quiet) {
      const label = `Quiet hours ${shortTime(quiet.start)}–${shortTime(quiet.end)}`;
      block(day, "quiet", label, quiet.start, quiet.end);
    }
  });
  for (const item of config.blockouts) {
    if (item.zone_ids && !item.zone_ids.includes(zone.id)) continue;
    const label = `${item.name} ${shortTime(item.start)}–${shortTime(item.end)}`;
    for (const day of item.weekdays) block(day, "blockout", label, item.start, item.end);
  }
  return week;
}
