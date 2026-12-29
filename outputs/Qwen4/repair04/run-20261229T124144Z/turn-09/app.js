(function() {
  const STORAGE_KEY = 'wayfare-trip';

  function load() {
    try {
      const d = JSON.parse(localStorage.getItem(STORAGE_KEY));
      if (d && Array.isArray(d.names) && Array.isArray(d.expenses)) return d;
    } catch(e) {}
    return null;
  }

  function save(data) {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
  }

  function parseNames(raw) {
    var parts = raw.split(',');
    var seen = {};
    var names = [];
    for (var i = 0; i < parts.length; i++) {
      var trimmed = parts[i].trim();
      if (trimmed === '') continue;
      var key = trimmed.toLowerCase();
      if (seen[key]) continue;
      seen[key] = true;
      names.push(trimmed);
    }
    return names;
  }

  function formatMoney(cents) {
    var sign = cents < 0 ? '-' : '';
    var abs = Math.abs(cents);
    var dollars = Math.floor(abs / 100);
    var rem = abs % 100;
    return sign + '$' + dollars + '.' + (rem < 10 ? '0' : '') + rem;
  }

  var state = null;

  function startTrip(names) {
    state = { names: names, expenses: [] };
    save(state);
    document.getElementById('setup-section').style.display = 'none';
    document.getElementById('trip-section').style.display = '';
    populatePayer();
    render();
  }

  function populatePayer() {
    var sel = document.getElementById('payer');
    sel.innerHTML = '';
    for (var i = 0; i < state.names.length; i++) {
      var opt = document.createElement('option');
      opt.value = state.names[i];
      opt.textContent = state.names[i];
      sel.appendChild(opt);
    }
  }

  function addExpense(desc, payer, amountStr) {
    var match = amountStr.match(/^(\d+)(?:\.(\d{1,2}))?$/);
    if (!match) return false;
    var dollars = parseInt(match[1], 10);
    var cents = 0;
    if (match[2]) {
      if (match[2].length === 1) cents = parseInt(match[2], 10) * 10;
      else cents = parseInt(match[2], 10);
    }
    var totalCents = dollars * 100 + cents;
    if (totalCents <= 0) return false;
    state.expenses.push({ description: desc, payer: payer, cents: totalCents });
    save(state);
    render();
    return true;
  }

  function deleteExpense(idx) {
    state.expenses.splice(idx, 1);
    save(state);
    render();
  }

  function resetTrip() {
    state = null;
    localStorage.removeItem(STORAGE_KEY);
    document.getElementById('setup-section').style.display = '';
    document.getElementById('trip-section').style.display = 'none';
    document.getElementById('expense-list').innerHTML = '';
    document.getElementById('balances').innerHTML = '';
    document.getElementById('transfers').innerHTML = '';
    document.getElementById('total').textContent = '$0.00';
    document.getElementById('names').value = '';
    document.getElementById('description').value = '';
    document.getElementById('amount').value = '';
  }

  function computeBalances() {
    var n = state.names.length;
    var balances = [];
    for (var i = 0; i < n; i++) balances.push(0);
    var totalCents = 0;
    for (var e = 0; e < state.expenses.length; e++) {
      var exp = state.expenses[e];
      totalCents += exp.cents;
      var payerIdx = state.names.indexOf(exp.payer);
      if (payerIdx === -1) continue;
      balances[payerIdx] += exp.cents;
      var base = Math.floor(exp.cents / n);
      var remainder = exp.cents % n;
      for (var j = 0; j < n; j++) {
        var share = base + (j < remainder ? 1 : 0);
        if (j !== payerIdx) balances[j] -= share;
      }
    }
    return { balances: balances, totalCents: totalCents };
  }

  function computeTransfers(balances) {
    var n = balances.length;
    var debtors = [];
    var creditors = [];
    for (var i = 0; i < n; i++) {
      if (balances[i] < 0) debtors.push({ idx: i, amt: -balances[i] });
      else if (balances[i] > 0) creditors.push({ idx: i, amt: balances[i] });
    }
    var transfers = [];
    var di = 0, ci = 0;
    while (di < debtors.length && ci < creditors.length) {
      var pay = Math.min(debtors[di].amt, creditors[ci].amt);
      transfers.push({ from: state.names[debtors[di].idx], to: state.names[creditors[ci].idx], cents: pay });
      debtors[di].amt -= pay;
      creditors[ci].amt -= pay;
      if (debtors[di].amt === 0) di++;
      if (creditors[ci].amt === 0) ci++;
    }
    return transfers;
  }

  function render() {
    var list = document.getElementById('expense-list');
    list.innerHTML = '';
    for (var i = 0; i < state.expenses.length; i++) {
      var exp = state.expenses[i];
      var div = document.createElement('div');
      div.className = 'expense-item';
      var span = document.createElement('span');
      span.textContent = exp.description + ' — paid by ' + exp.payer + ' — ' + formatMoney(exp.cents);
      var btn = document.createElement('button');
      btn.className = 'delete-btn';
      btn.textContent = 'Delete';
      btn.setAttribute('data-idx', i);
      btn.addEventListener('click', function() {
        deleteExpense(parseInt(this.getAttribute('data-idx'), 10));
      });
      div.appendChild(span);
      div.appendChild(btn);
      list.appendChild(div);
    }

    var result = computeBalances();
    document.getElementById('total').textContent = formatMoney(result.totalCents);

    var balDiv = document.getElementById('balances');
    balDiv.innerHTML = '';
    for (var i = 0; i < state.names.length; i++) {
      var p = document.createElement('p');
      p.textContent = state.names[i] + ': ' + formatMoney(result.balances[i]);
      balDiv.appendChild(p);
    }

    var transfers = computeTransfers(result.balances);
    var transDiv = document.getElementById('transfers');
    transDiv.innerHTML = '';
    for (var i = 0; i < transfers.length; i++) {
      var t = transfers[i];
      var p = document.createElement('p');
      p.textContent = t.from + ' → ' + t.to + ': ' + formatMoney(t.cents);
      transDiv.appendChild(p);
    }
  }

  document.getElementById('start').addEventListener('click', function() {
    var raw = document.getElementById('names').value;
    var names = parseNames(raw);
    if (names.length < 2 || names.length > 6) {
      alert('Please enter 2 to 6 unique traveler names.');
      return;
    }
    startTrip(names);
  });

  document.getElementById('add').addEventListener('click', function() {
    var desc = document.getElementById('description').value.trim();
    var payer = document.getElementById('payer').value;
    var amount = document.getElementById('amount').value.trim();
    if (!desc || !payer || !amount) {
      alert('Please fill in all fields.');
      return;
    }
    if (!addExpense(desc, payer, amount)) {
      alert('Invalid amount. Use a positive number with up to two decimal places.');
      return;
    }
    document.getElementById('description').value = '';
    document.getElementById('amount').value = '';
  });

  document.getElementById('reset').addEventListener('click', function() {
    resetTrip();
  });

  // Restore from localStorage on load
  var saved = load();
  if (saved) {
    state = saved;
    document.getElementById('setup-section').style.display = 'none';
    document.getElementById('trip-section').style.display = '';
    populatePayer();
    render();
  }
})();
