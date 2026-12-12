// Position 0, 1 or 2 is a settled spread. Fractional positions follow
// Blender's authored curl, so there is no second easing on the page itself.
const bound = x => Math.max(0, Math.min(2, x));

export function turns(onSelect, rustle) {
  let selected = 0, position = 0, touch = null;
  let cue = null;
  function select(index) {
    touch = null;
    const next = bound(index);
    if (selected === next) return;
    selected = next;
    onSelect(selected);
  }
  function advance(value) {
    // Fire once on entering a fold. A finger lingering over the spine
    // should not trigger the same sound over and over.
    for (let i = 0; i < 2; i++) {
      if (value >= i + .19 && position < i + .19 && cue !== i) {
        rustle();
        cue = i;
      } else if (value <= i + .81 && position > i + .81 && cue !== i) {
        rustle();
        cue = i;
      }
    }
    position = value;
    if (cue !== null && (value <= cue + .04 || value >= cue + .96)) cue = null;
  }

  return {
    select,
    move(by) { select(selected + by); },
    start(id, x) {
      if (touch) return;
      touch = { id, x, from: position, to: position };
    },
    drag(id, x, width) {
      if (id !== touch?.id) return;
      const dx = (touch.x - x) / width;
      // Give a sweep the length of one page, even on a narrow phone.
      touch.to = bound(touch.from + Math.max(-1, Math.min(1, dx * 2.24)));
    },
    release(id, x, left, width) {
      if (id !== touch?.id) return;
      const dx = touch.x - x;
      if (Math.abs(dx) < 7) select(selected + (x < left + width/2 ? -1 : 1));
      else if (Math.abs(dx) > width * .127) select(Math.round(touch.from) + Math.sign(dx));
      else touch = null;
    },
    cancel(id) { if (touch?.id === id) touch = null; },
    tick(dt, still) {
      if (still) {
        cue = null;
        position = selected;
      } else if (touch) {
        advance(touch.to);
      } else if (position !== selected) {
        const step = dt / .96;
        const remaining = selected - position;
        advance(Math.abs(remaining) <= step ? selected : position + Math.sign(remaining)*step);
      }
      return position;
    },
  };
}
