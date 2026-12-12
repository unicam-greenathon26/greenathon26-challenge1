import { clues } from './clues.js';
import { playSound } from './foley.js';

export function initSpy({ t, chapters, world, paintScene, setZoom }) {
  const view = document.querySelector('.focus-view');
  const stage = document.querySelector('.showcase');
  const poster = stage.querySelector('.poster');
  const canvas = stage.querySelector('#world');
  const label = view.querySelector('#riddle-title');
  const prompt = view.querySelector('.riddle');
  const count = view.querySelector('.riddle-count');
  const tip = view.querySelector('.riddle-tip');
  const actions = view.querySelector('.riddle-actions');
  const hint = view.querySelector('.hint');
  const words = view.querySelector('.word-mode');
  const options = view.querySelector('#riddle-choices');
  const next = view.querySelector('.riddle-next');
  const marker = document.createElement('i');
  marker.className = 'spy-marker';
  marker.hidden = true;
  marker.setAttribute('aria-hidden', 'true');
  stage.append(marker);
  let chapter, origin, step, round, generation = 0, oldLabel, solved;

  function wordMode(open) {
    options.hidden = !open;
    words.setAttribute('aria-expanded', String(open));
  }

  function showHint(open) {
    hint.setAttribute('aria-pressed', String(open));
    if (open) {
      world.faceFront();
      setZoom(1.02);
      tip.textContent = t({ en: 'Look inside the gold ring.', it: 'Guarda dentro il cerchio dorato.' });
    }
    world.picker.mark(open ? round.answer.parts[0] : null, marker);
  }

  const instruction = () => t({ en: 'Tap the model or pick a word.',
    it: 'Tocca il modello o scegli una parola.' });

  function pick(right) {
    if (solved || prompt.hidden) return;
    if (!right) {
      tip.textContent = t({ en: 'Look again! Try a hint.', it: 'Guarda ancora! Prova con un aiuto.' });
      return;
    }
    solved = true;
    const complete = step === chapters.length;
    playSound(complete ? 'cheer' : 'bell', complete ? .63 : .32);
    world.picker.clear();
    actions.hidden = true;
    wordMode(false);
    label.textContent = complete ? t({ en: 'You found all six!', it: 'Li hai trovati tutti!' })
      : t({ en: 'You found it!', it: 'Ci sei!' });
    tip.textContent = t(round.story);
    view.dataset.spy = 'found';
    next.querySelector('span').textContent = complete
      ? t({ en: 'Back to story', it: 'Torna alla storia' }) : t({ en: 'Next clue', it: 'Avanti' });
    next.hidden = false;
    next.focus({ preventScroll: true });
    if (complete) {
      const turn = generation;
      setZoom(1);
      world.showMedal().then(ready => {
        if (!ready || turn !== generation) return;
        canvas.setAttribute('aria-label', t({ en: 'Pip’s medal with six gold stars. Drag or use arrow keys to turn it.',
          it: 'La medaglia di Pip con sei stelle dorate. Trascina o usa le frecce per girarla.' }));
      });
    }
  }

  async function showRound() {
    const turn = ++generation;
    chapter = (origin + step - 1) % chapters.length;
    const { id } = chapters[chapter];
    round = clues[id];
    solved = false;
    view.dataset.spy = 'looking';
    actions.hidden = next.hidden = true;
    wordMode(false);
    showHint(false);
    count.textContent = t({ en: 'I spy', it: 'Cerca' }) + ' · ' + step + ' / ' + chapters.length;
    label.textContent = t(round.question);
    tip.textContent = t({ en: 'Opening the scene…', it: 'La scena si apre…' });
    document.body.dataset.section = id;
    paintScene(chapter);
    poster.src = 'assets/stage/' + id + '.webp';
    canvas.setAttribute('aria-label', t(chapters[chapter].label) + '. ' + instruction());
    label.focus({ preventScroll: true });
    setZoom(1.02);
    const root = await world.show(chapter);
    if (turn !== generation || !view.open) return;
    world.faceFront();
    const available = root && world.picker.listen(root, round.answer.parts, name => pick(!!name));
    if (!available) world.picker.clear();
    options.replaceChildren(...round.choices.map(choice => {
      const button = document.createElement('button');
      button.type = 'button';
      button.textContent = t(choice);
      button.addEventListener('click', () => pick(choice === round.answer));
      return button;
    }));
    actions.hidden = !available;
    tip.textContent = available ? instruction()
      : t({ en: 'The model didn’t load. Pick a word.', it: 'Modello non disponibile. Scegli una parola.' });
    wordMode(!available);
  }

  hint.addEventListener('click', () => {
    const on = hint.getAttribute('aria-pressed') !== 'true';
    showHint(on);
    if (!on) tip.textContent = instruction();
  });
  words.addEventListener('click', () => {
    wordMode(options.hidden);
    if (!options.hidden) options.firstChild.focus({ preventScroll: true });
  });
  next.addEventListener('click', () => {
    if (step === chapters.length) view.close();
    else {
      step++;
      showRound();
    }
  });

  return {
    open(i) {
      oldLabel = canvas.getAttribute('aria-label');
      origin = i;
      step = 1;
      hint.querySelector('span').textContent = t({ en: 'Hint', it: 'Aiuto' });
      words.querySelector('span').textContent = t({ en: 'Words', it: 'Parole' });
      view.setAttribute('aria-labelledby', 'riddle-title');
      prompt.hidden = false;
      showRound();
    },
    close(i) {
      if (prompt.hidden) return;
      ++generation;
      world.picker.clear();
      prompt.hidden = true;
      delete view.dataset.spy;
      view.setAttribute('aria-labelledby', 'focus-title');
      canvas.setAttribute('aria-label', oldLabel);
      poster.src = 'assets/stage/' + chapters[i].id + '.webp';
      document.body.dataset.section = chapters[i].id;
      paintScene(i);
      world.show(i);
    },
  };
}
