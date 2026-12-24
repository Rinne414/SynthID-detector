// The page itself: input, list of results, language.

import { Checker, browserCanRunIt } from './checker.js';
import { LANGUAGES, STRINGS } from './strings.js';

const $ = (id) => document.getElementById(id);
const checker = new Checker();
const rows = new Set();
let language = pickLanguage();
let numbers = {};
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
  document.title = text('title');
  const isTouch = matchMedia('(pointer: coarse)').matches;
  for (const element of document.querySelectorAll('[data-text]')) {
    const { text: key, touch } = element.dataset;
    element.textContent = text((isTouch && touch) || key);
  }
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
  for (const [key, google, openai] of results.table) {
    const row = $('rates').insertRow();
    const head = document.createElement('th');
    head.scope = 'row';
    head.dataset.text = `row.${key}`;
    row.append(head);
    row.insertCell().textContent = google;
    row.insertCell().textContent = openai;
  }
  $('numbers').hidden = false;
  translate();
}

// -- rows -------------------------------------------------------------------

function addRow(file) {
  const element = $('row').content.firstElementChild.cloneNode(true);
  const row = { file, element, state: { stage: 'waiting' } };
  const thumb = element.querySelector('.thumb');
  thumb.onerror = () => thumb.classList.add('broken');
  row.url = URL.createObjectURL(file);
  thumb.src = row.url;
  rows.add(row);
  $('results').prepend(element);
  $('resultsBox').hidden = false;
  draw(row);
  return row;
}

function describe(state) {
  if (state.stage === 'wide') {
    const percent = Math.floor(state.progress * 100);
    return { kind: 'busy', verdict: text('wide', { percent }), progress: state.progress };
  }
  if (state.stage) return { kind: 'busy', verdict: text(state.stage) };
  if (state.unreadable) {
    return { kind: 'failed', verdict: text('failed'), detail: [text('failedNote')] };
  }
  if (state.broken) return { kind: 'failed', verdict: text('failed'), detail: [text('brokenNote')] };
  if (state.tooSmall) return { kind: 'failed', verdict: text('small'), detail: [text('smallNote')] };
  if (state.name) {
    return {
      kind: 'found',
      verdict: text(`found.${state.name}`),
      detail: [text(`models.${state.name}`), text(`how.${state.how}`)],
    };
  }
  const detail = [text('missedNote')];
  if (state.skipped) detail.push(text('skipped'));
  if (state.stopped) detail.push(text('stopped'));
  return { kind: 'missed', verdict: text('missed'), detail };
}

function draw({ element, file, state }) {
  const { kind, verdict, detail = [], progress } = describe(state);
  element.className = `row ${kind}`;
  element.querySelector('.verdict').textContent = verdict;
  const line = element.querySelector('.detail');
  line.textContent = detail.join(language === 'en' ? ' ' : '');
  if (progress !== undefined) {
    const bar = document.createElement('progress');
    bar.value = progress;
    line.replaceChildren(bar);
  }
  const facts = [file.name];
  if (state.width) facts.push(`${state.width} × ${state.height}`);
  facts.push(file.size < 1e6 ? `${Math.ceil(file.size / 1e3)} KB` : `${(file.size / 1e6).toFixed(1)} MB`);
  element.querySelector('.file').textContent = facts.join('   ');
  drawMatch(element.querySelector('.match'), state);
}

/** The comparison around the best position; one pixel per offset, brighter is a better match. */
function drawMatch(canvas, { patch, z, limit }) {
  canvas.classList.toggle('empty', !patch);
  if (!patch) return;
  const label = text('matchPicture');
  canvas.title = z === undefined
    ? label
    : `${label}\n${text('strength', { z: z.toFixed(1), limit: limit.toFixed(1) })}`;
  canvas.setAttribute('aria-label', canvas.title);
  const context = canvas.getContext('2d');
  const image = context.createImageData(canvas.width, canvas.height);
  const from = [21, 27, 24], to = [223, 230, 200];
  patch.forEach((value, i) => {
    const t = Math.min(1, Math.max(0, value / 9)) ** 1.3;
    for (let c = 0; c < 3; c++) image.data[i * 4 + c] = from[c] + (to[c] - from[c]) * t;
    image.data[i * 4 + 3] = 255;
  });
  context.putImageData(image, 0, 0);
}

function showStop() {
  $('stop').hidden = ![...rows].some((r) => ['queued', 'wide'].includes(r.state.stage));
}

async function check(file) {
  const row = addRow(file);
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
  for (const file of pictures.reverse()) check(file);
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
  $('resultsBox').hidden = true;
});

// -- input ------------------------------------------------------------------

const drop = $('drop');
drop.addEventListener('click', () => $('files').click());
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
  drop.classList.add('over');
});
document.addEventListener('dragleave', (event) => {
  if (!event.relatedTarget) drop.classList.remove('over');
});
document.addEventListener('drop', async (event) => {
  event.preventDefault();
  drop.classList.remove('over');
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
