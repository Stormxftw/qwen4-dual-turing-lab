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

  function clearStorage() {
    localStorage.removeItem(STORAGE_KEY);
  }

  let state = load();

  function formatMoney(cents) {
    const abs = Math.abs(cents);
    const dollars = Math.floor(abs / 100);
    const c = abs % 100;
    const sign = cents < 0 ? '-' : '';
    return sign + '$' + dollars + '.' + (c < 10 ? '0' : '') + c;
  }

  function computeBalances(names, expenses) {
    const n = names.length;
    let totalCents = 0;
    for (const e of expenses) totalCents += e.cents;
    const baseCents = Math.floor(totalCents / n);
    const remainder = totalCents % n;
    const balances = {};
    for (let i = 0; i < n; i++) {
      const owed = baseCents + (i < remainder ? 1 : 0);
      balances[names[i]] = -owed;
    }
    for (const e of expenses) {
      balances[e.payer] += e.cents;
    }
    return balances;
  }

  function computeTransfers(balances, names) {
    const creditors = [];
    const debtors = [];
    for (const name of names) {
      const b = balances[name];
      if (b > 0) creditors.push({ name, amount: b });
      else if (b < 0) debtors.push({ name, amount: -b });
    }
    creditors.sort((a, b) => b.amount - a.amount);
    debtors.sort((a, b) => b.amount - a.amount);
    const transfers = [];
    let ci = 0, di = 0;
    while (ci < creditors.length && di < debtors.length) {
      const pay = Math.min(creditors[ci].amount, debtors[di].amount);
      if (pay > 0) {
        transfers.push({ from: debtors[di].name, to: creditors[ci].name, cents: pay });
      }
      creditors[ci].amount -= pay;
      debtors[di].amount -= pay;
      if (creditors[ci].amount === 0) ci++;
      if (debtors[di].amount === 0) di++;
    }
    return transfers;
  }

  function render() {
    const setupSection = document.getElementById('setup-section');
    const tripSection = document.getElementById('trip-section');

    if (!state) {
      setupSection.style.display = '';
      tripSection.style.display = 'none';
      return;
    }

    setupSection.style.display = 'none';
    tripSection.style.display = '';

    const payerSelect = document.getElementById('payer');
    payerSelect.innerHTML = '';
    for (const name of state.names) {
      const opt = document.createElement('option');
      opt.value = name;
      opt.textContent = name;
      payerSelect.appendChild(opt);
    }

    const expenseList = document.getElementById('expense-list');
    expenseList.innerHTML = '';
    for (let i = 0; i < state.expenses.length; i++) {
      const e = state.expenses[i];
      const row = document.createElement('div');
      row.className = 'expense';
      const desc = document.createElement('span');
      desc.className = 'expense-desc';
      desc.textContent = e.description;
      const payer = document.createElement('span');
      payer.className = 'expense-payer';
      payer.textContent = e.payer;
      const amt = document.createElement('span');
      amt.className = 'expense-amount';
      amt.textContent = formatMoney(e.cents);
      const del = document.createElement('button');
      del.className = 'delete';
      del.textContent = 'Delete';
      del.setAttribute('data-index', i);
      del.addEventListener('click', function() {
        state.expenses.splice(i, 1);
        save(state);
        render();
      });
      row.appendChild(desc);
      row.appendChild(payer);
      row.appendChild(amt);
      row.appendChild(del);
      expenseList.appendChild(row);
    }

    let totalCents = 0;
    for (const e of state.expenses) totalCents += e.cents;
    document.getElementById('total').textContent = formatMoney(totalCents);

    const balances = computeBalances(state.names, state.expenses);
    const balancesDiv = document.getElementById('balances');
    balancesDiv.innerHTML = '';
    for (const name of state.names) {
      const row = document.createElement('div');
      row.className = 'balance';
      const nameSpan = document.createElement('span');
      nameSpan.className = 'balance-name';
      nameSpan.textContent = name;
      const netSpan = document.createElement('span');
      netSpan.className = 'net';
      netSpan.textContent = formatMoney(balances[name]);
      row.appendChild(nameSpan);
      row.appendChild(netSpan);
      balancesDiv.appendChild(row);
    }

    const transfers = computeTransfers(balances, state.names);
    const transfersDiv = document.getElementById('transfers');
    transfersDiv.innerHTML = '';
    if (transfers.length === 0) {
      const p = document.createElement('p');
      p.className = 'settled';
      p.textContent = 'All settled up!';
      transfersDiv.appendChild(p);
    } else {
      for (const t of transfers) {
        const row = document.createElement('div');
        row.className = 'transfer';
        const fromSpan = document.createElement('span');
        fromSpan.className = 'from';
        fromSpan.textContent = t.from;
        const arrow = document.createElement('span');
        arrow.textContent = ' → ';
        const toSpan = document.createElement('span');
        toSpan.className = 'to';
        toSpan.textContent = t.to;
        const sumSpan = document.createElement('span');
        sumSpan.className = 'sum';
        sumSpan.textContent = formatMoney(t.cents);
        row.appendChild(fromSpan);
        row.appendChild(arrow);
        row.appendChild(toSpan);
        row.appendChild(sumSpan);
        transfersDiv.appendChild(row);
      }
    }
  }

  document.getElementById('start').addEventListener('click', function() {
    const raw = document.getElementById('names').value;
    const parts = raw.split(',').map(s => s.trim());
    if (parts.some(s => s.length === 0)) return;
    const uniqueParts = parts.filter((s, i) => parts.findIndex(t => t.toLowerCase() === s.toLowerCase()) === i);
    if (uniqueParts.length < 2 || uniqueParts.length > 6) {
      return;
    }
    state = { names: uniqueParts, expenses: [] };
    if (parts.length < 2 || parts.length > 6) {
      return;
    }
    const seen = new Set();
    for (const p of parts) {
      const lower = p.toLowerCase();
      if (seen.has(lower)) return;
      seen.add(lower);
    }
    state = { names: parts, expenses: [] };
    save(state);
    document.getElementById('names').value = '';
    render();
  });

  document.getElementById('add').addEventListener('click', function() {
    if (!state) return;
    const desc = document.getElementById('description').value.trim();
    if (!desc) return;
    const payer = document.getElementById('payer').value;
    const amountStr = document.getElementById('amount').value.trim();
    if (!amountStr) return;
    const match = amountStr.match(/^(\d+)(?:\.(\d{1,2}))?$/);
    if (!match) return;
    const dollars = parseInt(match[1], 10);
    const centsStr = (match[2] || '').padEnd(2, '0');
    const cents = dollars * 100 + parseInt(centsStr, 10);
    if (cents <= 0) return;
    state.expenses.push({ description: desc, payer: payer, cents: cents });
    save(state);
    document.getElementById('description').value = '';
    document.getElementById('amount').value = '';
    render();
  });

  document.getElementById('reset').addEventListener('click', function() {
    if (confirm('Reset this trip? All data will be cleared.')) {
      clearStorage();
      state = null;
      render();
    }
  });

  render();
})();
