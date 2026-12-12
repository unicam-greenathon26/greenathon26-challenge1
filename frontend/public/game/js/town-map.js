// Plan view of the same OpenStreetMap snapshot as the walkable town.
// Marker positions describe stops on the trail, not building entrances.
export function townMap(data, line, here, stops) {
  const x = line.map((p) => p[0]), z = line.map((p) => p[1]);
  const left = Math.min(...x) - 74, top = Math.min(...z) - 74;
  const w = Math.max(...x) - left + 74, h = Math.max(...z) - top + 74;
  const path = (pts) => 'M' + pts.map(([a, b]) => Math.round(a) + ' ' + Math.round(b)).join(' ');
  const shapes = data.buildings.map((b) => path(b.p) + 'Z').join(' ');
  const streets = data.roads.map((road) => path(road.p)).join(' ');
  const track = path(line.filter((_, i) => i % 4 === 0 || i === line.length - 1));
  return `<svg class="walk-map" aria-hidden="true" viewBox="${left} ${top} ${w} ${h}" preserveAspectRatio="xMidYMid meet">
    <path d="${streets}" stroke="#fff9ec" stroke-width="9"/>
    <path d="${shapes}" fill="#b3c3b9" stroke="#cfdbd3" stroke-width="3"/>
    <path d="${track}" stroke="#fffbf0" stroke-width="23"/>
    <path d="${track}" stroke="#da482e" stroke-width="12" pathLength="1" class="walk-line"/>
    ${stops.map((p) => `<circle cx="${p.x}" cy="${p.z}" r="15" fill="#162e49" stroke="#fff" stroke-width="5"/>`).join('')}
    <circle cx="${here.x}" cy="${here.z}" r="50" fill="#ffb82e" opacity=".48" stroke="none"/>
    <circle cx="${here.x}" cy="${here.z}" r="26" fill="#ffb82e" stroke="#162e49" stroke-width="8"/>
  </svg>`;
}
