// Values are stored in metric and shown in the units of Home Assistant.
import type { Hass } from "./types";

export type Quantity = "length" | "temperature";

const MM_PER_INCH = 25.4;

function round(value: number, digits: number): number {
  return Number(value.toFixed(digits));
}

export class Units {
  constructor(private readonly hass: Hass) {}

  private get inches(): boolean {
    return this.hass.config.unit_system.accumulated_precipitation === "in";
  }

  private get fahrenheit(): boolean {
    return this.hass.config.unit_system.temperature === "°F";
  }

  label(quantity: Quantity): string {
    if (quantity === "length") return this.inches ? "in" : "mm";
    return this.fahrenheit ? "°F" : "°C";
  }

  /** Convert a stored value for display. */
  show(value: number, quantity: Quantity): number {
    if (quantity === "length") {
      return this.inches ? round(value / MM_PER_INCH, 2) : round(value, 1);
    }
    return round(this.fahrenheit ? value * 1.8 + 32 : value, 1);
  }

  /** Convert an entered value for storage. */
  store(value: number, quantity: Quantity): number {
    if (quantity === "length") {
      return this.inches ? round(value * MM_PER_INCH, 3) : value;
    }
    return this.fahrenheit ? round((value - 32) / 1.8, 3) : value;
  }

  text(value: number, quantity: Quantity): string {
    return `${this.show(value, quantity)} ${this.label(quantity)}`;
  }

  /** A date and time in the time zone of Home Assistant, which schedules use. */
  time(iso: string | null, empty = "–"): string {
    if (!iso) return empty;
    const clock = this.hass.locale?.time_format;
    const options: Intl.DateTimeFormatOptions = {
      weekday: "short",
      day: "numeric",
      month: "short",
      hour: "2-digit",
      minute: "2-digit",
      timeZone: this.hass.config.time_zone,
    };
    if (clock === "12" || clock === "24") options.hour12 = clock === "12";
    return new Intl.DateTimeFormat(this.hass.locale?.language, options).format(new Date(iso));
  }
}
