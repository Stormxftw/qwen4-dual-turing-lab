(function () {
  const STORAGE_KEY = 'work_orders';
  let orders = [];
  let editingId = null;

  function load() {
    try {
      orders = JSON.parse(localStorage.getItem(STORAGE_KEY)) || [];
    } catch (e) {
      orders = [];
    }
  }

  function save() {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(orders));
  }

  function roundHalfUp(n) {
    // Scale by 10000 to avoid floating point issues with 2-decimal inputs
    return Math.round(n * 10000) / 10000;
  }

  function formatUSD(n) {
    return '$' + n.toFixed(2);
  }

  function computeTotal(parts, hours, rate) {
    // Compute in integer cents to avoid floating point errors
    const partsCents = Math.round(parts * 100);
    const hoursCents = Math.round(hours * 100);
    const rateCents = Math.round(rate * 100);
    // hours * rate in cents: (hoursCents * rateCents) / 100
    const laborCents = Math.round((hoursCents * rateCents) / 100);
    const totalCents = partsCents + laborCents;
    return totalCents / 100;
  }

  function validate() {
    const customer = document.getElementById('customer').value.trim();
    const equipment = document.getElementById('equipment').value.trim();
    const description = document.getElementById('description').value.trim();
    const parts = parseFloat(document.getElementById('parts').value);
    const hours = parseFloat(document.getElementById('hours').value);
    const rate = parseFloat(document.getElementById('rate').value);
    const status = document.getElementById('status').value;

    if (!customer || !equipment || !description) return null;
    if (!isFinite(parts) || parts < 0) return null;
    if (!isFinite(hours) || hours < 0) return null;
    if (!isFinite(rate) || rate < 0) return null;

    const partsStr = document.getElementById('parts').value.trim();
    const hoursStr = document.getElementById('hours').value.trim();
    const rateStr = document.getElementById('rate').value.trim();

    if (!/^\d+(\.\d{1,2})?$/.test(partsStr)) return null;
    if (!/^\d+(\.\d{1,2})?$/.test(hoursStr)) return null;
    if (!/^\d+(\.\d{1,2})?$/.test(rateStr)) return null;

    return { customer, equipment, description, parts, hours, rate, status };
  }

  function resetForm() {
    document.getElementById('order-form').reset();
    document.getElementById('status').value = 'Received';
    editingId = null;
    document.getElementById('form-title').textContent = 'New Work Order';
    document.getElementById('save').textContent = 'Save Order';
    document.getElementById('cancel').style.display = 'none';
  }

  function loadIntoForm(order) {
    editingId = order.id;
    document.getElementById('customer').value = order.customer;
    document.getElementById('equipment').value = order.equipment;
    document.getElementById('description').value = order.description;
    document.getElementById('parts').value = order.parts;
    document.getElementById('hours').value = order.hours;
    document.getElementById('rate').value = order.rate;
    document.getElementById('status').value = order.status;
    document.getElementById('form-title').textContent = 'Edit Work Order';
    document.getElementById('save').textContent = 'Update Order';
    document.getElementById('cancel').style.display = 'inline-block';
  }

  function render() {
    const list = document.getElementById('orders-list');
    const search = document.getElementById('search').value.trim().toLowerCase();
    const filter = document.getElementById('filter').value;

    let filtered = orders.filter(function (o) {
      if (filter !== 'All' && o.status !== filter) return false;
      if (search) {
        const match = o.customer.toLowerCase().includes(search) ||
                      o.equipment.toLowerCase().includes(search);
        if (!match) return false;
      }
      return true;
    });

    list.innerHTML = '';
    filtered.forEach(function (o) {
      const div = document.createElement('div');
      div.className = 'order';

      const total = computeTotal(o.parts, o.hours, o.rate);

      div.innerHTML =
        '<h3>' + escapeHTML(o.customer) + '</h3>' +
        '<p><strong>Equipment:</strong> ' + escapeHTML(o.equipment) + '</p>' +
        '<p><strong>Description:</strong> ' + escapeHTML(o.description) + '</p>' +
        '<p><strong>Parts:</strong> ' + formatUSD(o.parts) +
        ' | <strong>Hours:</strong> ' + o.hours +
        ' | <strong>Rate:</strong> ' + formatUSD(o.rate) + '</p>' +
        '<p class="total">' + formatUSD(total) + '</p>' +
        '<p><span class="stage">' + escapeHTML(o.status) + '</span></p>';

      const btn = document.createElement('button');
      btn.className = 'edit';
      btn.textContent = 'Edit';
      btn.addEventListener('click', function () {
        loadIntoForm(o);
      });
      div.appendChild(btn);
      list.appendChild(div);
    });
  }

  function escapeHTML(str) {
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
  }

  function handleSubmit(e) {
    e.preventDefault();
    const data = validate();
    if (!data) return;

    if (editingId !== null) {
      const idx = orders.findIndex(function (o) { return o.id === editingId; });
      if (idx !== -1) {
        orders[idx] = Object.assign({}, orders[idx], data);
      }
    } else {
      data.id = Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
      orders.push(data);
    }

    save();
    resetForm();
    render();
  }

  function init() {
    load();
    render();
    document.getElementById('order-form').addEventListener('submit', handleSubmit);
    document.getElementById('cancel').addEventListener('click', resetForm);
    document.getElementById('search').addEventListener('input', render);
    document.getElementById('filter').addEventListener('change', render);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();