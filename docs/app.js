// The page itself: input, the picture on the stage, the strip of all pictures, language.

import { Checker, browserCanRunIt } from './checker.js';
import { LANGUAGES, STRINGS } from './strings.js';

const $ = (id) => document.getElementById(id);
const checker = new Checker();
const rows = new Set();
let language = pickLanguage();
let numbers = {};
let current = null; // the picture on the stage
let stopper = new AbortController();

// -- language ---------------------------------------------------------------

function pickLanguage() {
  const saved = localStorage.getItem('language');
  if (LANGUAGES[saved]) return saved;
  for (const tag of navigator.languages) {
    if (/^zh\b/i.test(tag)) return /hans|cn|sg/i.test(tag) ? 'zh-Hans' : 'zh-Hant';
    if (/^en\b/i.test(tag)) return 'en';
  }
  return 'en';
}

function text(key, values = numbers) {
  return STRINGS[language][key].replace(/\{(\w+)\}/g, (_, name) => values[name] ?? '…');
}

function translate() {
  document.documentElement.lang = language;
  document.title = text('name');
  const isTouch = matchMedia('(pointer: coarse)').matches;
  for (const element of document.querySelectorAll('[data-text]')) {
    const { text: key, touch } = element.dataset;
    element.textContent = text((isTouch && touch) || key);
  }
  for (const element of document.querySelectorAll('[data-label]')) {
    element.title = text(element.dataset.label);
    element.setAttribute('aria-label', element.title);
  }
  $('wrongPhotos').textContent = text('ratio', { n: numbers.realWrong, all: numbers.realAll });
  $('wrongOther').textContent = text('ratio', { n: numbers.otherWrong, all: numbers.otherAll });
  $('wrongSlow').textContent = text('ratio', { n: numbers.slowWrong, all: numbers.slowAll });
  for (const row of rows) draw(row);
}

for (const [value, label] of Object.entries(LANGUAGES)) $('language').add(new Option(label, value));
$('language').value = language;
$('language').addEventListener('change', () => {
  language = $('language').value;
  localStorage.setItem('language', language);
  translate();
});

// -- measured numbers -------------------------------------------------------

async function showNumbers() {
  const response = await fetch('results.json');
  if (!response.ok) return;
  const results = await response.json();
  numbers = results.page;
  for (const [key, ...rates] of results.table) addRate(`row.${key}`, ...rates);
  $('accuracyOpen').hidden = false;
  translate();
}

function addRate(key, ...values) {
  const row = $('rates').insertRow();
  const head = document.createElement('th');
  head.scope = 'row';
  head.dataset.text = key;
  row.append(head);
  for (const value of values) row.insertCell().textContent = value;
}

$('accuracyOpen').addEventListener('click', () => $('accuracy').showModal());
$('accuracy').addEventListener('click', (event) => {
  if (event.target === $('accuracy') || event.target.closest('.close')) $('accuracy').close();
});

// -- pictures ---------------------------------------------------------------

function addRow(file) {
  const element = $('row').content.firstElementChild.cloneNode(true);
  const row = { file, element, url: URL.createObjectURL(file), state: { stage: 'waiting' } };
  rows.add(row);
  $('results').prepend(element);
  element.addEventListener('click', () => show(row));
  return row;
}

/** Puts a picture on the stage. */
function show(row) {
  current = row;
  for (const { element } of rows) element.removeAttribute('aria-current');
  row?.element.setAttribute('aria-current', 'true');
  document.body.classList.toggle('empty', !rows.size);
  document.body.classList.toggle('many', rows.size > 1);
  if (!row) {
    document.body.dataset.state = 'idle';
    return;
  }
  draw(row);
  const strip = $('results').getBoundingClientRect();
  const own = row.element.getBoundingClientRect();
  $('results').scrollLeft += own.left + own.width / 2 - strip.left - strip.width / 2;
}

function describe(state) {
  if (state.stage === 'wide') {
    const percent = Math.floor(state.progress * 100);
    return { kind: 'busy', verdict: text('wide', { percent }), short: `${percent}%`, progress: state.progress };
  }
  if (state.stage) return { kind: 'busy', verdict: text(state.stage) };
  if (state.unreadable) {
    return { kind: 'failed', verdict: text('failed'), short: text('failed.short') };
  }
  if (state.broken) {
    return {
      kind: 'failed',
      verdict: text('broken'),
      short: text('broken.short'),
      main: text('brokenNote'),
    };
  }
  if (state.tooSmall) return { kind: 'failed', verdict: text('small'), main: text('smallNote') };
  if (state.name) {
    return {
      kind: 'found',
      verdict: text(`found.${state.name}`),
      short: state.name.startsWith('openai') ? 'OpenAI' : 'Google',
      main: text(`models.${state.name}`),
      more: state.how === 'whole' ? '' : text(`how.${state.how}`),
    };
  }
  const more = [];
  if (state.skipped) more.push(text('skipped'));
  if (state.stopped) more.push(text('stopped'));
  return {
    kind: 'missed',
    verdict: text('missed'),
    short: text('missed.short'),
    main: text('missedNote'),
    more: more.join('\n'),
  };
}

function draw(row) {
  paint(row.element, row);
  if (row !== current) return;
  document.body.dataset.state = row.element.dataset.state;
  document.body.dataset.pattern = row.element.dataset.pattern;
  paint($('view'), row);
}

/** Fills the stage or a thumbnail; a thumbnail has fewer lines. */
function paint(element, { file, url, state }) {
  const { kind, verdict, short = verdict, main = '', more = '', progress } = describe(state);
  element.dataset.state = kind;
  element.dataset.pattern = (kind === 'found' && state.name) || '';
  const picture = element.querySelector('.picture');
  if (picture.src !== url) {
    picture.classList.remove('broken');
    picture.onerror = () => picture.classList.add('broken');
    picture.src = url;
  }
  const facts = state.width ? `${state.width} × ${state.height}` : '';
  write(element, { verdict, short, main, more, file: file.name, facts });
  element.querySelector('.verdict').title = state.z === undefined
    ? ''
    : text('strength', { z: state.z.toFixed(1), limit: state.limit.toFixed(1) });
  const bar = element.querySelector('progress');
  if (bar) {
    bar.hidden = kind !== 'busy';
    if (progress === undefined) bar.removeAttribute('value');
    else bar.value = progress;
  }
}

function write(element, lines) {
  for (const [name, value] of Object.entries(lines)) {
    const line = element.querySelector(`.${name}`);
    if (!line) continue;
    line.hidden = !value;
    if (line.textContent !== value) line.textContent = value;
  }
}

function showStop() {
  $('stop').hidden = ![...rows].some((r) => ['queued', 'wide'].includes(r.state.stage));
}

async function check(row) {
  const { file } = row;
  const { signal } = stopper;
  const update = (state) => {
    if (!rows.has(row)) return;
    row.state = state;
    draw(row);
    showStop();
  };
  try {
    const wide = $('deep').checked;
    const result = await checker.check(file, {
      wide, signal, report: update, unwanted: () => !rows.has(row),
    });
    if (result) update(result);
  } catch (error) {
    console.error(file.name, error);
    update({ broken: true });
  }
}

function add(files) {
  const pictures = [...files].filter((f) => f.type.startsWith('image/'));
  if (['noPictures', 'pasteEmpty', 'pasteBlocked'].includes($('notice').dataset.text)) {
    $('notice').hidden = true;
  }
  if (!pictures.length) notify('noPictures');
  // the newest row goes on top, so start from the end to keep the order of the files
  const added = pictures.reverse().map(addRow);
  if (added.length) show(added[added.length - 1]);
  for (const row of added) draw(row);
  for (const row of added.reverse()) check(row);
}

function notify(key) {
  const notice = $('notice');
  notice.dataset.text = key;
  notice.textContent = text(key);
  notice.hidden = false;
}

$('stop').addEventListener('click', () => {
  stopper.abort();
  stopper = new AbortController();
});
$('clear').addEventListener('click', () => {
  stopper.abort();
  stopper = new AbortController();
  for (const row of rows) URL.revokeObjectURL(row.url);
  rows.clear();
  $('results').replaceChildren();
  show(null);
});

// -- input ------------------------------------------------------------------

for (const button of document.querySelectorAll('.choose')) {
  button.addEventListener('click', () => $('files').click());
}
$('folder').addEventListener('click', () => $('folderFiles').click());
for (const input of [$('files'), $('folderFiles')]) {
  input.addEventListener('change', () => {
    add(input.files);
    input.value = '';
  });
}

// the whole page accepts drops, so a picture dropped beside the box does not replace the page
document.addEventListener('dragover', (event) => {
  event.preventDefault();
  document.body.classList.add('over');
});
document.addEventListener('dragleave', (event) => {
  if (!event.relatedTarget) document.body.classList.remove('over');
});
document.addEventListener('drop', async (event) => {
  event.preventDefault();
  document.body.classList.remove('over');
  const plain = [...event.dataTransfer.files]; // gone after the first await
  const entries = [...event.dataTransfer.items].map((i) => i.webkitGetAsEntry?.()).filter(Boolean);
  try {
    add(entries.length ? await filesIn(entries) : plain);
  } catch (error) {
    console.error(error);
    add(plain);
  }
});

async function filesIn(entries) {
  const files = [];
  for (const entry of entries) {
    if (entry.isFile) {
      files.push(await new Promise((resolve, reject) => entry.file(resolve, reject)));
      continue;
    }
    const reader = entry.createReader();
    for (;;) { // a reader hands out at most 100 entries at a time
      const part = await new Promise((resolve, reject) => reader.readEntries(resolve, reject));
      if (!part.length) break;
      files.push(...await filesIn(part));
    }
  }
  return files;
}

$('paste').addEventListener('click', async () => {
  try {
    const files = [];
    for (const item of await navigator.clipboard.read()) {
      const type = item.types.find((t) => t.startsWith('image/'));
      if (type) files.push(new File([await item.getType(type)], 'clipboard.png', { type }));
    }
    if (files.length) add(files);
    else notify('pasteEmpty');
  } catch {
    notify('pasteBlocked');
  }
});
document.addEventListener('paste', (event) => {
  const files = [...event.clipboardData.files].filter((f) => f.type.startsWith('image/'));
  if (files.length) add(files);
});

document.addEventListener('keydown', (event) => {
  const step = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
  if (!step || !current || event.ctrlKey || event.metaKey || event.altKey) return;
  if (event.target.closest('select, dialog')) return;
  const next = step < 0 ? current.element.previousElementSibling : current.element.nextElementSibling;
  const row = [...rows].find((r) => r.element === next);
  if (row) show(row);
});

// -- start ------------------------------------------------------------------

/** Some privacy settings return altered pixels; the patterns are too faint for that. */
function canvasIsExact() {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 32;
  const context = canvas.getContext('2d', { willReadFrequently: true });
  const image = context.createImageData(32, 32);
  image.data.forEach((_, i) => { image.data[i] = i % 4 === 3 ? 255 : (i * 7) % 251; });
  context.putImageData(image, 0, 0);
  const back = context.getImageData(0, 0, 32, 32).data;
  return image.data.every((v, i) => Math.abs(v - back[i]) <= 1);
}

translate();
show(null);
showNumbers();
if (!browserCanRunIt()) notify('tooOld');
else if (!canvasIsExact()) notify('canvasNoise');
checker.ready.then(
  () => { $('version').textContent = checker.info.version; },
  (error) => {
    console.error(error);
    if (browserCanRunIt()) notify('loadFailed');
  },
);
