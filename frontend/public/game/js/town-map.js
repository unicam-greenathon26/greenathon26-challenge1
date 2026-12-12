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
    ${stops.map((p,i) => `<circle data-point="${i}" cx="${p.x}" cy="${p.z}" r="15" fill="#162e49" stroke="#fff" stroke-width="5"/>`).join('')}
    <circle cx="${here.x}" cy="${here.z}" r="50" fill="#ffb82e" opacity=".48" stroke="none"/>
    <circle cx="${here.x}" cy="${here.z}" r="26" fill="#ffb82e" stroke="#162e49" stroke-width="8"/>
    <g class="walk-focus" opacity="0" style="transform:translate(${here.x}px,${here.z}px)">
      <circle r="56" fill="#b73326" stroke="#fff9ec" stroke-width="10"/>
      <text y="25" text-anchor="middle" fill="#fff9ec" stroke="none"></text>
    </g>
  </svg>`;
}

// The first two and last two stops sit almost on top of each other at
// phone scale. Use the big buttons as targets, and the map as a preview.
export function mapPreview(dialog) {
  const marker = dialog.querySelector('.walk-focus');
  const label = marker.querySelector('text');
  let preview;
  function show(button) {
    if (button === preview) return;
    preview = button;
    if (!button || button.matches('[aria-current="location"]')) {
      marker.setAttribute('opacity','0');
      return;
    }
    const index = button.dataset.jump;
    const point = dialog.querySelector('[data-point="'+index+'"]');
    label.textContent = Number(index)+1;
    marker.style.transform = 'translate('+point.getAttribute('cx')+'px,'+point.getAttribute('cy')+'px)';
    marker.setAttribute('opacity','1');
  }
  for (const button of dialog.querySelectorAll('[data-jump]')) {
    button.addEventListener('focus', () => show(button));
    button.addEventListener('blur', () => show(null));
    // Tabbing scrolls the list under a stationary mouse. Only real
    // pointer movement should override that keyboard preview.
    button.addEventListener('pointermove', e => {
      if (e.pointerType !== 'touch') show(button);
    });
    button.addEventListener('pointerleave', () => {
      if (preview === button) show(dialog.querySelector('[data-jump]:focus-visible'));
    });
  }
}
