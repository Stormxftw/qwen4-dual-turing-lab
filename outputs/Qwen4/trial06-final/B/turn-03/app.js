'use strict';
const $ = id => document.getElementById(id);
const items = { B12: 'Bolts', T04: 'Tape', P10: 'Pads' };
const storageKey = 'binwise-v1';
const initial = { stock: { B12: 12, T04: 4, P10: 10 }, entries: [] };
const data = JSON.parse(localStorage.getItem(storageKey)) || initial;

for (const [code, title] of Object.entries(items)) {
  $('sku').add(new Option(title, code));
}

function render() {
  $('bins').replaceChildren();
  for (const code of Object.keys(items)) {
    const card = document.createElement('article');
    card.append(items[code]);
    const count = document.createElement('b');
    count.id = 'stock-' + code;
    count.textContent = data.stock[code];
    card.append(count);
    $('bins').append(card);
  }

  $('log').replaceChildren();
  for (const entry of [...data.entries].reverse()) {
    const row = document.createElement('li');
    const amount = document.createElement('strong');
    amount.textContent = (entry.delta > 0 ? '+' : '') + entry.delta;
    row.append(items[entry.code], amount);
    $('log').append(row);
  }
  if (!data.entries.length) $('log').textContent = 'No movements recorded.';
  $('undo').disabled = data.entries.length === 0;
}

function commit(message) {
  localStorage.setItem(storageKey, JSON.stringify(data));
  render();
  $('status').textContent = message;
}

function issue(sku, qty) {
  const item = state.items.find(i => i.sku === sku);
  if (!item) return;
  if (qty > item.qty) {
    setStatus('Cannot issue ' + qty + ' – only ' + item.qty + ' in stock');
    return;
  }
  item.qty -= qty;
  state.log.unshift({ sku, action: 'issue', qty, ts: Date.now() });
  save();
  render();
  setStatus('Issued ' + qty + ' × ' + sku);
}

function receive(sku, qty) {
  const item = state.items.find(i => i.sku === sku);
  if (!item) return;
  item.qty += qty;
  state.log.unshift({ sku, action: 'receive', qty, ts: Date.now() });
  save();
  render();
  setStatus('Received ' + qty + ' × ' + sku);
}

function undo() {
  if (state.log.length === 0) { setStatus('Nothing to undo'); return; }
  const entry = state.log.shift();
  const item = state.items.find(i => i.sku === entry.sku);
  if (!item) { save(); render(); return; }
  if (entry.action === 'issue') {
    item.qty += entry.qty;
  } else {
    item.qty -= entry.qty;
  }
  save();
  render();
  setStatus('Undid ' + entry.action + ' of ' + entry.qty + ' × ' + entry.sku);
}
});

render();
