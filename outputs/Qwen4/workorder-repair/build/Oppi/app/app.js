(function () {
  'use strict';

  var STORAGE_KEY = 'workOrders.v1';
  var STATUSES = ['Received', 'Diagnosing', 'Repairing', 'Completed'];

  var form = document.getElementById('order-form');
  var customerEl = document.getElementById('customer');
  var equipmentEl = document.getElementById('equipment');
  var descriptionEl = document.getElementById('description');
  var partsEl = document.getElementById('parts');
  var hoursEl = document.getElementById('hours');
  var rateEl = document.getElementById('rate');
  var statusEl = document.getElementById('status');
  var saveBtn = document.getElementById('save');
  var cancelBtn = document.getElementById('cancel-edit');
  var errorEl = document.getElementById('form-error');
  var modeNote = document.getElementById('mode-note');
  var searchEl = document.getElementById('search');
  var filterEl = document.getElementById('filter');
  var ordersEl = document.getElementById('orders');

  var orders = load();
  var editingId = null;

  function load() {
    try {
      var raw = localStorage.getItem(STORAGE_KEY);
      var data = raw ? JSON.parse(raw) : [];
      return Array.isArray(data) ? data : [];
    } catch (e) {
      return [];
    }
  }

  function persist() {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(orders));
  }

  function uid() {
    return Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
  }

  // Round to nearest cent, half up. Inputs are validated to at most two
  // decimals, so scale by 100 first and round the integer cents to avoid
  // binary floating-point artifacts (e.g. 10 + 0.5 * 0.15 = 10.074999999999998).
  function roundCents(n) {
    return Math.round(n * 100) / 100;
  }

  function computeTotal(parts, hours, rate) {
    var cents = Math.round(parts * 100) + Math.round(hours * 100) * Math.round(rate * 100) / 100;
    return Math.round(cents) / 100;
  }

  function formatUSD(n) {
    return '$' + n.toFixed(2);
  }

  function parseMoney(value, label) {
    var trimmed = String(value).trim();
    if (trimmed === '') {
      return { error: label + ' is required.' };
    }
    if (!/^\d+(\.\d{1,2})?$/.test(trimmed)) {
      return { error: label + ' must be a number with at most two decimals.' };
    }
    var n = Number(trimmed);
    if (!isFinite(n) || n < 0) {
      return { error: label + ' must be a finite nonnegative number.' };
    }
    return { value: n };
  }

  function showError(msg) {
    errorEl.textContent = msg;
    errorEl.hidden = false;
  }

  function clearError() {
    errorEl.textContent = '';
    errorEl.hidden = true;
  }

  function resetForm() {
    form.reset();
    statusEl.value = 'Received';
    editingId = null;
    saveBtn.textContent = 'Save Order';
    cancelBtn.hidden = true;
    modeNote.textContent = 'Creating a new order.';
    clearError();
  }

  function loadIntoForm(order) {
    editingId = order.id;
    customerEl.value = order.customer;
    equipmentEl.value = order.equipment;
    descriptionEl.value = order.description;
    partsEl.value = String(order.parts);
    hoursEl.value = String(order.hours);
    rateEl.value = String(order.rate);
    statusEl.value = order.status;
    saveBtn.textContent = 'Update Order';
    cancelBtn.hidden = false;
    modeNote.textContent = 'Editing order for ' + order.customer + '.';
    clearError();
    customerEl.focus();
  }

  function handleSubmit(event) {
    event.preventDefault();
    clearError();

    var customer = customerEl.value.trim();
    var equipment = equipmentEl.value.trim();
    var description = descriptionEl.value.trim();

    if (!customer) { showError('Customer is required.'); return; }
    if (!equipment) { showError('Equipment is required.'); return; }
    if (!description) { showError('Job description is required.'); return; }

    var partsRes = parseMoney(partsEl.value, 'Parts');
    if (partsRes.error) { showError(partsRes.error); return; }
    var hoursRes = parseMoney(hoursEl.value, 'Labor hours');
    if (hoursRes.error) { showError(hoursRes.error); return; }
    var rateRes = parseMoney(rateEl.value, 'Hourly rate');
    if (rateRes.error) { showError(rateRes.error); return; }

    var status = statusEl.value;
    if (STATUSES.indexOf(status) === -1) status = 'Received';

    var record = {
      id: editingId || uid(),
      customer: customer,
      equipment: equipment,
      description: description,
      parts: partsRes.value,
      hours: hoursRes.value,
      rate: rateRes.value,
      status: status,
      total: computeTotal(partsRes.value, hoursRes.value, rateRes.value)
    };

    if (editingId) {
      var idx = orders.findIndex(function (o) { return o.id === editingId; });
      if (idx !== -1) {
        orders[idx] = record;
      } else {
        orders.push(record);
      }
    } else {
      orders.push(record);
    }

    persist();
    resetForm();
    render();
  }

  function makeEl(tag, className, text) {
    var el = document.createElement(tag);
    if (className) el.className = className;
    if (text !== undefined) el.textContent = text;
    return el;
  }

  function renderOrder(order) {
    var card = makeEl('article', 'order');

    card.appendChild(makeEl('h3', null, order.customer));
    card.appendChild(makeEl('p', 'meta', 'Equipment: ' + order.equipment));
    card.appendChild(makeEl('p', 'desc', order.description));

    var figures = makeEl('div', 'figures');
    var partsSpan = makeEl('span');
    partsSpan.appendChild(makeEl('strong', null, 'Parts'));
    partsSpan.appendChild(document.createTextNode(formatUSD(order.parts)));
    figures.appendChild(partsSpan);

    var hoursSpan = makeEl('span');
    hoursSpan.appendChild(makeEl('strong', null, 'Labor'));
    hoursSpan.appendChild(document.createTextNode(order.hours + ' h @ ' + formatUSD(order.rate) + '/h'));
    figures.appendChild(hoursSpan);

    var totalSpan = makeEl('span');
    totalSpan.appendChild(makeEl('strong', null, 'Total'));
    var totalVal = makeEl('span', 'total', formatUSD(order.total));
    totalSpan.appendChild(totalVal);
    figures.appendChild(totalSpan);

    card.appendChild(figures);

    var stageWrap = makeEl('p', 'meta');
    stageWrap.appendChild(makeEl('strong', null, 'Status: '));
    stageWrap.appendChild(makeEl('span', 'stage', order.status));
    card.appendChild(stageWrap);

    var actions = makeEl('div', 'actions');
    var editBtn = makeEl('button', 'edit', 'Edit');
    editBtn.type = 'button';
    editBtn.addEventListener('click', function () {
      loadIntoForm(order);
    });
    actions.appendChild(editBtn);
    card.appendChild(actions);

    return card;
  }

  function render() {
    var query = searchEl.value.trim().toLowerCase();
    var filter = filterEl.value;

    ordersEl.textContent = '';

    var visible = orders.filter(function (o) {
      var matchesQuery = !query ||
        o.customer.toLowerCase().indexOf(query) !== -1 ||
        o.equipment.toLowerCase().indexOf(query) !== -1;
      var matchesFilter = filter === 'All' || o.status === filter;
      return matchesQuery && matchesFilter;
    });

    if (visible.length === 0) {
      ordersEl.appendChild(makeEl('p', 'empty', 'No orders match the current search or filter.'));
      return;
    }

    visible.forEach(function (o) {
      ordersEl.appendChild(renderOrder(o));
    });
  }

  form.addEventListener('submit', handleSubmit);
  cancelBtn.addEventListener('click', resetForm);
  searchEl.addEventListener('input', render);
  filterEl.addEventListener('change', render);

  resetForm();
  render();
})();