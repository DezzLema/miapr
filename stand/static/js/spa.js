
(function () {
  'use strict';

  const state = { orders: [], filter: '', status: '' };

  const ordersEl = document.getElementById('orders');
  const skeleton = document.getElementById('skeleton');
  const errorEl = document.getElementById('error');
  const statusEl = document.getElementById('status');
  const searchEl = document.getElementById('search');
  const statusFilter = document.getElementById('status-filter');
  const recoEl = document.getElementById('recommendations');
  const recoError = document.getElementById('reco-error');

  const STATUS_CLASS = { paid: 'warn', done: 'ok', cancel: 'bad' };

  function orderHtml(order, duplicate) {
    const badgeClass = STATUS_CLASS[order.status_key] || 'neutral';
    const sum = order.sum.toLocaleString('ru-RU') + ' ₽';
    return (
      '<article class="order" data-testid="order-card" data-status="' + order.status_key + '">' +
        '<div class="order-id">' + order.id + '<small>' + order.date + '</small></div>' +
        '<div class="muted">' + order.items + ' позиции · ' +
          '<span class="badge ' + badgeClass + '">' + order.status + '</span>' +
          (duplicate ? ' <span class="badge neutral">копия</span>' : '') +
        '</div>' +
        '<div class="order-sum">' + sum + '<small>подробнее →</small></div>' +
      '</article>'
    );
  }

  function render() {
    const needle = state.filter.trim().toLowerCase();
    const visible = state.orders.filter(function (order) {
      if (state.status && order.status_key !== state.status) {
        return false;
      }
      return !needle || order.id.toLowerCase().indexOf(needle) >= 0;
    });

    let html = '';
    visible.forEach(function (order, index) {
      html += orderHtml(order, index === 0);
    });
    ordersEl.innerHTML = html;
    ordersEl.hidden = false;
    statusEl.textContent = 'Показано ' + visible.length + ' из ' + state.orders.length;
  }

  function productCard(product) {
    const price = product.price.toLocaleString('ru-RU') + ' ₽';
    return (
      '<article class="product" data-testid="reco-card">' +
        '<div class="product-body">' +
          '<span class="product-cat">' + product.category + '</span>' +
          '<span class="product-name">' + product.name + '</span>' +
          '<div class="price-row"><span class="price">' + price + '</span></div>' +
          '<div class="product-foot">' +
            '<a class="btn btn-sm btn-ghost" href="/pages/html/catalog#' + product.sku + '">Открыть</a>' +
            '<button class="btn btn-sm" type="button">Повторить</button>' +
          '</div>' +
        '</div>' +
      '</article>'
    );
  }

  fetch('/api/orders')
    .then(function (response) {
      if (!response.ok) {
        throw new Error('HTTP ' + response.status);
      }
      return response.json();
    })
    .then(function (data) {
      state.orders = data.orders || [];
      render();

    })
    .catch(function () {
      errorEl.hidden = false;
      skeleton.hidden = true;
      statusEl.textContent = '';
    });

  searchEl.addEventListener('input', function () {

  });

  statusFilter.addEventListener('change', function () {
    state.status = statusFilter.value;
    render();
  });

  fetch('/api/recommendations')
    .then(function (response) {
      if (!response.ok) {
        throw new Error('HTTP ' + response.status);
      }
      return response.json();
    })
    .then(function (data) {
      recoEl.innerHTML = (data.items || []).map(productCard).join('');
    })
    .catch(function () {
      recoError.hidden = false;
    });

  const views = {
    orders: document.getElementById('view-orders'),
    favorites: document.getElementById('view-favorites'),
    profile: document.getElementById('view-profile'),
  };

  document.querySelectorAll('.tabs button').forEach(function (button) {
    button.addEventListener('click', function () {
      document.querySelectorAll('.tabs button').forEach(function (other) {
        other.classList.toggle('active', other === button);
      });
      Object.keys(views).forEach(function (key) {
        views[key].hidden = key !== button.dataset.tab;
      });
    });
  });

  setTimeout(function () {
    throw new Error('dashboard: render pipeline failed');
  }, 40);
})();
