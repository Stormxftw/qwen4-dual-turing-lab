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

function issueAllowed(available, units) {
  return units <= available;
}

$('move').addEventListener('submit', event => {
  event.preventDefault();
  const code = $('sku').value;
  const raw = $('qty').value.trim();
  const units = Number(raw);
  if (!/^[0-9]+$/.test(raw) || !Number.isSafeInteger(units) || units < 1) {
    $('status').textContent = 'Enter a positive whole number.';
    return;
  }
  const outgoing = $('action').value === 'issue';
  const current = data.stock[code];
  if (outgoing && !issueAllowed(current, units)) {
    $('status').textContent = 'Insufficient stock.';
    return;
  }
  const delta = outgoing ? -units : units;
  if (!Number.isSafeInteger(current + delta)) {
    $('status').textContent = 'Quantity too large.';
    return;
  }
  data.stock[code] += delta;
  data.entries.push({ code, delta });
  $('qty').value = '';
  commit('Movement recorded.');
});

$('undo').addEventListener('click', () => {
  if (!data.entries.length) return;
  const last = data.entries.pop();
  data.stock[last.code] -= last.delta;
  commit('Last movement undone.');
});
render();

render();
