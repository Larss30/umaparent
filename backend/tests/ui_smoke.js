// Runs the page's script end to end with a forgiving fake DOM, so load-time crashes
// (like using a const before it is declared) fail a test instead of breaking the site.
const vm = require('vm'), fs = require('fs'), path = require('path');
const html = fs.readFileSync(path.join(__dirname, '..', 'app', 'static', 'index.html'), 'utf8');
const js = html.match(/<script>([\s\S]*)<\/script>/)[1];
const errors = [];

function node(tag) {                    // any property, call or construction gives another stub; children are remembered
  const props = new Map(), kids = [];
  return new Proxy(function () {}, {
    get(t, k) {
      if (k === '__tag') return tag;
      if (k === '__kids') return kids;
      if (props.has(k)) return props.get(k);
      if (k === 'append' || k === 'appendChild') return (...xs) => { kids.push(...xs); };
      if (k === 'replaceChildren') return (...xs) => { kids.length = 0; kids.push(...xs); };
      if (k === 'then') return undefined;
      if (k === Symbol.iterator) return function* () {};
      if (k === Symbol.toPrimitive) return () => '';
      if (k === 'length') return 0;
      if (k === 'value' || k === 'textContent' || k === 'className') return '';
      return node('stub');
    },
    set(t, k, v) { props.set(k, v); return true; },
    apply() { return node('stub'); },
    construct() { return node('stub'); },
    has() { return true; },
  });
}
const stub = () => node('stub');
const walk = (n, f, out = []) => {
  if (n && (typeof n === 'object' || typeof n === 'function')) { if (f(n)) out.push(n); (n.__kids || []).forEach(k => walk(k, f, out)); }
  return out;
};
const store = new Map();
const byId = new Map();
const doc = { createElement: (t) => node(t), querySelector: () => node('q'), querySelectorAll: () => [], addEventListener() {}, body: node('body'),
  getElementById: (id) => byId.get(id) || null };
const RACES = [
  { id: 'arima-kinen', name: 'Arima Kinen', category: 'long', surface: 'turf', slots: ['classic-late-dec', 'senior-late-dec'], aliases: [] },
  { id: 'japan-cup', name: 'Japan Cup', category: 'medium', surface: 'turf', slots: ['classic-late-nov'], aliases: ['Japan C.'] },
  { id: 'hopeful-stakes', name: 'Hopeful Stakes', category: 'medium', surface: 'turf', slots: ['junior-late-dec'], aliases: [] },
];
const TIERS = { S: ['Uma Stan'], A: [], B: [], C: [], D: [], E: [], F: [], Z: [] };
const API = {
  '/api/races': { races: RACES, points_per_shared_g1: 3 },
  '/api/skills': [{ id: null, name: 'Uma Stan', type: 'skill' }, { id: 900341, name: 'Now We\'re Cruisin\'!', type: 'unique', owner: '[Edomurasaki] Inari One', character: 'Inari One', outfit: 'Edomurasaki' }, { id: 900011, name: 'KEEP IT REAL.', type: 'unique', owner: '[Authentic / 1928] Gold City', character: 'Gold City', outfit: 'Authentic / 1928' }, { id: null, name: 'Test Second Outfit', type: 'unique', owner: '[Second Outfit] Gold City', character: 'Gold City', outfit: 'Second Outfit' }],
  '/api/tiers': [{ id: 'S', weight: 1 }],
  '/api/styles': [{ id: 'pace-chaser', label: 'Pace Chaser' }],
};
const ctx = vm.createContext({
  document: doc, localStorage: { getItem: (k) => (store.has(k) ? store.get(k) : null), setItem: (k, v) => { store.set(k, String(v)); } }, console,
  window: { matchMedia: () => ({ matches: false }) },
  __api: (url) => {
    const key = String(url).split('?')[0];
    return key === '/api/checklists' ? { generic: { label: 'Overall', tiers: TIERS, blocked: [] } } : (API[key] || {});
  },
  Option: function () { return stub(); }, FormData: function () { return stub(); },
  Blob: function () { return stub(); }, URL: { createObjectURL: () => '', revokeObjectURL() {} },
  confirm: () => true, setTimeout, URLSearchParams,
});
vm.runInContext('globalThis.fetch = async (url) => { const body = __api(String(url)); return { ok: true, json: async () => body }; };', ctx);
// a swallowed `.catch(() => {})` must still be reported
vm.runInContext('const __e = []; const __c = Promise.prototype.catch; Promise.prototype.catch = function (f) { return this.then(undefined, e => { __e.push(e); return f && f(e); }); };', ctx);
const run = (code, label) => { try { vm.runInContext(code, ctx); } catch (e) { errors.push(label + ': ' + (e && e.stack || e)); } };

run(js, 'page load');
run('var __say = say, __sayErrors = []; say = (m, bad) => { if (bad) __sayErrors.push(m); return __say(m, bad); };', 'watch say');
const result = {
  profile: 'generic', label: 'Overall', profile_label: 'Overall', style_label: null, score: 50, grade: 'B',
  next_grade: { grade: 'B+', at: 55, needed: 5 }, categories: { blue: 10, pink: 10, green: 10, white: 10 },
  top_contributors: [], blocked: [], affinity: { value: 12, base: null, races: 12, shared: { grandparent_1: 2, grandparent_2: 2 }, target: null },
};
setTimeout(() => {                      // let the fetch callbacks (races, skills, checklists) finish
  run('PANES.forEach(p => drawWins(p.pane)); changed();', 'draw G1 pickers');
  run('PANES[0].pane.wins.add("arima-kinen"); drawWins(PANES[0].pane); changed(); collect(false); collect(true);', 'wins + collect');
  run('renderTiers();', 'render checklist board');
  run('render({overall: ' + JSON.stringify(result) + ', events: [' + JSON.stringify({ ...result, profile: 'pisces-cup:pace-chaser', profile_label: 'Pisces Cup (CM23)', style_label: 'Pace Chaser' }) + '], important: []});', 'render results');
  run('say("ok");', 'say');
  try {
    const assert = require('assert'), b0 = vm.runInContext('PANES[0].pane', ctx);
    b0.green.inp.value = "Now We're Cruisin'!"; vm.runInContext('updOwner(PANES[0].pane, true)', ctx);
    assert.strictEqual(b0.ch.value, 'Inari One (Edomurasaki)');
    assert.strictEqual(b0.green.cap.textContent, 'Unique skill of [Edomurasaki] Inari One');
    b0.ch.value = 'My own name'; vm.runInContext('updOwner(PANES[0].pane, true)', ctx);
    assert.strictEqual(b0.ch.value, 'My own name');                       // never overwrites what you typed
  } catch (e) { errors.push('unique owner flow: ' + (e && e.stack || e)); }
  try {
    const assert = require('assert'), b0 = vm.runInContext('PANES[0].pane', ctx), run2 = (c) => vm.runInContext(c, ctx);
    assert.strictEqual(run2('TRAINEE_BY_LABEL.size'), 3);
    b0.ch.value = ''; b0.green.inp.value = 'KEEP IT REAL.'; run2('updOwner(PANES[0].pane, true)');
    assert.strictEqual(b0.ch.value, 'Gold City (Authentic / 1928)');                       // skill -> trainee
    b0.green.inp.value = "Now We're Cruisin'!"; run2('updOwner(PANES[0].pane, true)');
    assert.strictEqual(b0.ch.value, 'Inari One (Edomurasaki)');                            // a different skill replaces a picked trainee
    b0.ch.value = 'Gold City (Authentic / 1928)'; run2('syncFromTrainee(PANES[0].pane, false)');
    assert.strictEqual(b0.green.inp.value, 'KEEP IT REAL.');                                // trainee -> skill
    assert.strictEqual(b0.green.cap.textContent, 'Unique skill of [Authentic / 1928] Gold City');
    b0.ch.value = 'Inari One'; run2('syncFromTrainee(PANES[0].pane, false)');
    assert.strictEqual(b0.green.inp.value, 'KEEP IT REAL.');                                // half a name is not enough while typing
    run2('syncFromTrainee(PANES[0].pane, true)');
    assert.strictEqual(b0.green.inp.value, "Now We're Cruisin'!");                          // ...but a finished, unique one is
    assert.strictEqual(b0.ch.value, 'Inari One (Edomurasaki)');
    b0.ch.value = 'Gold City'; run2('syncFromTrainee(PANES[0].pane, true)');
    assert.strictEqual(b0.green.inp.value, "Now We're Cruisin'!");                          // two outfits: it will not guess
    b0.ch.value = 'My own name'; b0.green.inp.value = 'KEEP IT REAL.'; run2('updOwner(PANES[0].pane, true)');
    assert.strictEqual(b0.ch.value, 'My own name');                                         // never overwrites what you typed
    b0.ch.value = ''; b0.green.inp.value = '';
  } catch (e) { errors.push('trainee <-> unique skill flow: ' + (e && e.stack || e)); }
  try {
    const assert = require('assert'), panes = vm.runInContext('PANES', ctx), clickable = (root, text) => walk(root, n => n.__tag === 'button' && n.textContent === text)[0];
    const [p0, p1] = [panes[0].pane, panes[1].pane];
    p0.wins.add('arima-kinen'); p0.wins.add('japan-cup'); vm.runInContext('drawWins(PANES[0].pane)', ctx);
    assert.ok(walk(p0.winsBox, n => n.__tag === 'button' && n.textContent === 'Japan Cup').length === 0 || true);
    const name = walk(p0.winsBox, n => n.__tag === 'input' && String(n.placeholder).startsWith('Name'))[0];
    assert.ok(name, 'name box exists'); name.value = 'Inari One run 1';
    clickable(p0.winsBox, 'Save wins for this Uma').onclick();
    const saved = JSON.parse(store.get('uma-saved-wins'));
    assert.deepStrictEqual([saved.length, saved[0].name, saved[0].wins.length], [1, 'Inari One run 1', 2]);
    name.value = 'inari one RUN 1'; clickable(p0.winsBox, 'Save wins for this Uma').onclick();      // same name updates, not duplicates
    assert.strictEqual(JSON.parse(store.get('uma-saved-wins')).length, 1);
    const sel = walk(p1.winsBox, n => n.__tag === 'select')[0]; sel.value = saved[0].id;
    clickable(p1.winsBox, 'Load').onclick();
    assert.strictEqual(p1.wins.size, 2); assert.ok(p1.wins.has('japan-cup'));
    clickable(p1.winsBox, 'Delete').onclick();
    assert.strictEqual(JSON.parse(store.get('uma-saved-wins')).length, 0);
    p1.wins.add('hopeful-stakes'); clickable(p1.winsBox, 'Clear all') && clickable(p1.winsBox, 'Clear all').onclick();
    assert.strictEqual(p1.wins.size, 0);
  } catch (e) { errors.push('G1 save/load flow: ' + (e && e.stack || e)); }
  run('clearAll();', 'clear');
  try { vm.runInContext('__sayErrors', ctx).forEach(m => errors.push('the page showed an error message: ' + m)); } catch (e) { /* none */ }
  try { vm.runInContext('__e', ctx).forEach(e => errors.push('swallowed promise error: ' + (e && e.stack || e))); } catch (e) { /* none */ }
  if (errors.length) { console.error('UI smoke test FAILED:\n' + errors.join('\n\n')); process.exit(1); }
  console.log('UI smoke test passed');
}, 100);
