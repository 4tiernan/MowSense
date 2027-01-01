// The data of the WebSocket API (custom_components/mowsense/websocket_api.py).
// Settings mirror models.py. Values are metric and times are "HH:MM:SS".

export type Action = Record<string, unknown>[];
export type Point = [number, number];

export interface HassEntity {
  entity_id: string;
  state: string;
  attributes: Record<string, unknown>;
}

/** The parts of Home Assistant's frontend object that the panel uses. */
export interface Hass {
  states: Record<string, HassEntity>;
  services: Record<string, Record<string, unknown>>;
  user?: { is_admin: boolean };
  config: {
    time_zone: string;
    unit_system: { temperature: string; accumulated_precipitation: string };
  };
  locale?: { language: string; time_format?: string };
  themes?: { darkMode?: boolean };
  callWS<T>(message: Record<string, unknown>): Promise<T>;
  hassUrl(path: string): string;
  connection: {
    subscribeMessage<T>(
      callback: (event: T) => void,
      message: Record<string, unknown>,
    ): Promise<() => Promise<void> | void>;
  };
}

export interface GoToAction {
  id?: string;
  name: string;
  action: Action;
}

export interface Mower {
  id: string;
  entity_id: string;
  battery_entity_id: string | null;
  recharge_threshold: number;
  start_confirm_timeout_s: number;
  current_zone_entity_id: string | null;
  current_zone_template: string | null;
  dock_action: Action;
  pause_action: Action;
  resume_action: Action;
  go_to_actions: GoToAction[];
}

export interface TurfValues {
  t_base: number;
  t_opt: number;
  t_max: number;
  peak_mm_per_day: number;
  target_cut_height_mm: number;
}

export interface Turf extends TurfValues {
  preset: string;
  growth_target_mm: number | null;
  exposure: string;
  irrigated: boolean;
}

export interface MowWindow {
  start: string;
  latest_start: string;
}

export interface Zone {
  id: string;
  name: string;
  mower_id: string;
  created_at: string;
  order: number;
  auto_mow: boolean;
  turf: Turf;
  windows: (MowWindow | null)[];
  min_interval_days: number;
  max_interval_days: number;
  growth_scale: number;
  drying_scale: number;
  typical_duration_min: number;
  start_action: Action;
  camera_entity_id: string | null;
  polygon: Point[];
  vision: {
    failure_policy: string;
    confidence_threshold: number;
    min_sun_elevation: number;
    min_brightness: number;
  };
  passage_ids: string[];
}

export interface Passage {
  id: string;
  name: string;
  cover_entity_id: string;
  contact_entity_id: string | null;
  contact_inverted: boolean;
  mower_passed_entity_id: string | null;
  open_timeout_s: number;
  transit_close_delay_s: number;
  docked_close_delay_s: number;
  charging: string;
  pre_open_battery: number;
  open_when_unavailable: boolean;
}

export interface OccupancyRule {
  id: string;
  name: string;
  sensor_entity_ids: string[];
  zone_ids: string[] | null;
  action: string;
  go_to_action_id: string | null;
  on_clear: string;
  clear_delay_min: number;
  max_pause_min: number;
}

export interface Blockout {
  id?: string;
  name: string;
  weekdays: number[];
  start: string;
  end: string;
  zone_ids: string[] | null;
}

export interface Route {
  persistent: boolean;
  mobile_services: string[];
}

export interface Config {
  switches: Switches;
  mowers: Mower[];
  zones: Zone[];
  passages: Passage[];
  occupancy_rules: OccupancyRule[];
  quiet_hours: { start: string; end: string } | null;
  blockouts: Blockout[];
  weather: {
    source: string;
    entity_id: string | null;
    overrides: Record<string, string | null>;
    wetness_limit: number;
    rain_probability_limit: number;
    rain_amount_limit_mm: number;
    frost_limit_c: number;
  };
  ollama: { url: string | null; model: string | null };
  notifications: Record<string, Route>;
  retention: { history_days: number; dataset_max_mb: number };
}

export interface ConfigResult {
  config: Config;
  presets: Record<string, TurfValues>;
  growth_target_ratio: number;
  growth_warning_ratio: number;
}

export interface Switches {
  dry_run: boolean;
  master_enable: boolean;
  vacation_pause: boolean;
}

export interface ObstacleCheck {
  checked_at: string;
  obstacle: boolean | null;
  confidence: number | null;
  objects: string[];
  reasoning: string;
  model: string | null;
}

export interface ZoneStatus {
  evaluated_at: string;
  blockers: string[];
  next_mow: string | null;
  growth_mm: number;
  simulated_growth_mm: number | null;
  growth_target_mm: number;
  wetness: number;
  weather_fallbacks: Record<string, string>;
  last_mow: string | null;
  last_run: { ended_at: string; minutes: number; full: boolean } | null;
  partial_runs: number;
  typical_duration_min: number;
  measured_duration: boolean;
  product_until: string | null;
  skipped_today: boolean;
  obstacle_check_enabled: boolean;
  obstacle_check: ObstacleCheck | null;
  references: number;
}

export interface Session {
  id: string;
  zone_id: string | null;
  start_type: string | null;
  phase: string;
  simulated: boolean;
  started_at: string;
  on_hold: boolean;
}

export interface Snapshot {
  id: string;
  zone_id: string;
  at: string;
  clear: boolean | null;
  confidence: number | null;
  objects: string[];
  reasoning: string;
  model: string | null;
  feedback: string | null;
}

export interface Alert {
  id: string;
  zone_id: string;
  created_at: string;
  simulated: boolean;
  can_start: boolean;
}

export interface Overview {
  switches: Switches;
  mower_state: string | null;
  session: Session | null;
  unassigned_runs: { id: string; ended_at: string; minutes: number }[];
  alerts: (Alert & { snapshot: Snapshot | null })[];
  /** A zone is null until it was evaluated. */
  zones: Record<string, ZoneStatus | null>;
}

export interface LogEntry {
  id: string;
  at: string;
  kind: string;
  code: string;
  zone_id: string | null;
  session_id: string | null;
  simulated: boolean;
  data: Record<string, unknown>;
}

export interface Listing<T> {
  items: T[];
  more: boolean;
}

export type HistoryItem = Snapshot & { alert: Alert | null };

export interface DatasetItem {
  id: string;
  zone_id: string;
  at: string;
  category: string;
  size_bytes: number;
}

export interface Reference {
  id: string;
  at: string;
  width: number;
  height: number;
  pinned: boolean;
  mismatched: boolean | null;
}

export interface Frame {
  image: string;
  width: number;
  height: number;
}

export interface StartResult {
  accepted: boolean;
  blockers: string[];
  warnings: string[];
}

export type VisionEvent =
  | { state: "queued" }
  | { state: "running" }
  | { state: "error"; error: string | null; text: string }
  | {
      state: "done";
      status: string;
      error: string | null;
      confidence: number | null;
      objects: string[];
      reasoning: string;
      model: string | null;
      latency_ms: number | null;
      image: string | null;
    };
