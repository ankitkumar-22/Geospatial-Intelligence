const LOW = [255, 255, 178];
const HIGH = [189, 0, 38];

export function getColor(value, max) {
  if (!max || max <= 0) return `rgb(${LOW.join(",")})`;
  const t = Math.max(0, Math.min(1, value / max));
  const rgb = LOW.map((c, i) => Math.round(c + (HIGH[i] - c) * t));
  return `rgb(${rgb.join(",")})`;
}
