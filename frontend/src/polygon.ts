// Geometry for drawing. The server checks every polygon again before it is saved.
import type { Point } from "./types";

const DIGITS = 4;

/** Keep a point inside the picture, as shares of its width and height. */
export function clampPoint(x: number, y: number): Point {
  const fit = (value: number) => Number(Math.min(1, Math.max(0, value)).toFixed(DIGITS));
  return [fit(x), fit(y)];
}

function distanceToEdge(p: Point, a: Point, b: Point, aspect: number): number {
  // Compare real distances, because pictures are not square.
  const [px, py, ax, ay, bx, by] = [p[0] * aspect, p[1], a[0] * aspect, a[1], b[0] * aspect, b[1]];
  const [dx, dy] = [bx - ax, by - ay];
  const length = dx * dx + dy * dy;
  const t = length ? Math.min(1, Math.max(0, ((px - ax) * dx + (py - ay) * dy) / length)) : 0;
  return Math.hypot(px - ax - t * dx, py - ay - t * dy);
}

/** Add a point: at the end of a line, or in the nearest edge of an area. */
export function insertPoint(points: Point[], point: Point, aspect: number): Point[] {
  if (points.length < 3) return [...points, point];
  let best = 0;
  let nearest = Infinity;
  points.forEach((a, i) => {
    const distance = distanceToEdge(point, a, points[(i + 1) % points.length]!, aspect);
    if (distance < nearest) [best, nearest] = [i, distance];
  });
  return [...points.slice(0, best + 1), point, ...points.slice(best + 1)];
}

function side(a: Point, b: Point, c: Point): number {
  return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
}

/** Whether two edges that do not share a corner cross each other. */
export function crossesItself(points: Point[]): boolean {
  const count = points.length;
  for (let i = 0; i < count; i++) {
    for (let j = i + 2; j < count; j++) {
      if (i === 0 && j === count - 1) continue;
      const [a, b] = [points[i]!, points[i + 1]!];
      const [c, d] = [points[j]!, points[(j + 1) % count]!];
      if (side(a, b, c) * side(a, b, d) < 0 && side(c, d, a) * side(c, d, b) < 0) return true;
    }
  }
  return false;
}
