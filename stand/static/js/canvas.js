
(function () {
  'use strict';

  const board = document.getElementById('board');
  const bctx = board.getContext('2d');
  const nodesEl = document.getElementById('nodes');
  const sumEl = document.getElementById('sum');
  const countEl = document.getElementById('count');

  const PRICES = { breaker: 1400, rcd: 3200, meter: 5600, clamp: 240 };
  let tool = 'breaker';
  let nodes = [];

  document.querySelectorAll('.tool').forEach(function (button) {
    button.addEventListener('click', function () {
      document.querySelectorAll('.tool').forEach(function (other) {
        other.classList.toggle('active', other === button);
      });
      tool = button.textContent.indexOf('УЗО') >= 0 ? 'rcd'
        : button.textContent.indexOf('Счётчик') >= 0 ? 'meter'
        : button.textContent.indexOf('Клемма') >= 0 ? 'clamp' : 'breaker';
    });
  });

  function drawBoard() {
    const w = board.width;
    const h = board.height;
    bctx.clearRect(0, 0, w, h);

    bctx.strokeStyle = '#eef1f6';
    bctx.lineWidth = 1;
    for (let x = 0; x < w; x += 40) {
      bctx.beginPath(); bctx.moveTo(x, 0); bctx.lineTo(x, h); bctx.stroke();
    }
    for (let y = 0; y < h; y += 40) {
      bctx.beginPath(); bctx.moveTo(0, y); bctx.lineTo(w, y); bctx.stroke();
    }

    bctx.fillStyle = '#dfe7f6';
    bctx.fillRect(40, 60, w - 80, 6);

    nodes.forEach(function (node, index) {
      bctx.fillStyle = node.kind === 'breaker' ? '#1d4ed8' : '#6d8cff';
      bctx.fillRect(node.x - 26, node.y - 20, 52, 40);
      bctx.fillStyle = '#fff';
      bctx.font = '600 12px Manrope, Segoe UI, sans-serif';
      bctx.textAlign = 'center';
      bctx.textBaseline = 'middle';
      bctx.fillText(node.kind === 'breaker' ? 'QF' + (index + 1) : node.kind.toUpperCase(), node.x, node.y);
      bctx.strokeStyle = '#9fb2d6';
      bctx.beginPath();
      bctx.moveTo(node.x, 66);
      bctx.lineTo(node.x, node.y - 20);
      bctx.stroke();
    });

    if (!nodes.length) {
      bctx.fillStyle = '#9aa3b5';
      bctx.font = '14px Manrope, Segoe UI, sans-serif';
      bctx.textAlign = 'center';
      bctx.fillText('Выберите узел справа и кликните на планшете', w / 2, h / 2);
    }
  }

  board.addEventListener('click', function (event) {
    const rect = board.getBoundingClientRect();
    const x = (event.clientX - rect.left) * board.width / rect.width;
    const y = (event.clientY - rect.top) * board.height / rect.height;
    if (y < 90) {
      return;
    }
    nodes.push({ x: x, y: y, kind: tool });
    refresh();
  });

  document.getElementById('clear-board').addEventListener('click', function () {
    nodes = [];
    refresh();
  });

  function refresh() {
    drawBoard();
    nodesEl.textContent = nodes.length;
    countEl.textContent = nodes.length;
    sumEl.textContent = (nodes.reduce(function (total, node) {
      return total + PRICES[node.kind];
    }, 0)).toLocaleString('ru-RU');
  }

  refresh();

  const target = document.getElementById('target');
  const tctx = target.getContext('2d');
  const VISUAL = { x: 130, y: 85, r: 42 };

  const HIT = { x: 130 + 62, y: 85, r: 22 };

  window.__hits = 0;
  window.__misses = 0;
  window.__clicks = 0;

  window.__edge = { x: VISUAL.x + 30, y: VISUAL.y + 30 };

  function drawTarget(flash) {
    tctx.clearRect(0, 0, target.width, target.height);
    tctx.fillStyle = '#fbfcfe';
    tctx.fillRect(0, 0, target.width, target.height);

    [1, 0.66, 0.33].forEach(function (scale, index) {
      tctx.beginPath();
      tctx.arc(VISUAL.x, VISUAL.y, VISUAL.r * scale, 0, Math.PI * 2);
      tctx.fillStyle = index % 2 ? '#fff' : '#eef2fb';
      tctx.fill();
      tctx.strokeStyle = '#c4d2ee';
      tctx.lineWidth = 1.5;
      tctx.stroke();
    });

    tctx.beginPath();
    tctx.arc(VISUAL.x, VISUAL.y, 5, 0, Math.PI * 2);
    tctx.fillStyle = '#1d4ed8';
    tctx.fill();

    tctx.fillStyle = '#6b7488';
    tctx.font = '12px Manrope, Segoe UI, sans-serif';
    tctx.textAlign = 'center';
    tctx.fillText('цель', VISUAL.x, VISUAL.y + VISUAL.r + 18);

    if (flash) {
      tctx.beginPath();
      tctx.arc(VISUAL.x, VISUAL.y, VISUAL.r + 4, 0, Math.PI * 2);
      tctx.strokeStyle = flash;
      tctx.lineWidth = 4;
      tctx.stroke();
    }
  }

  target.addEventListener('click', function (event) {
    const rect = target.getBoundingClientRect();
    const x = (event.clientX - rect.left) * target.width / rect.width;
    const y = (event.clientY - rect.top) * target.height / rect.height;
    window.__clicks += 1;
    if (Math.hypot(x - HIT.x, y - HIT.y) <= HIT.r) {
      window.__hits += 1;
      drawTarget('#16a34a');
    } else {
      window.__misses += 1;
      drawTarget('#dc2626');
    }
    setTimeout(function () { drawTarget(); }, 200);
    document.getElementById('hits').textContent = window.__hits;
    document.getElementById('misses').textContent = window.__misses;
  });

  drawTarget();

  const chart = document.getElementById('chart');
  const cctx = chart.getContext('2d');
  const DATA = [42, 68, 31, 87, 55, 74];
  const framesEl = document.getElementById('frames');
  window.__frames = 0;

  function drawChart() {
    const w = chart.width;
    const h = chart.height;
    cctx.clearRect(0, 0, w, h);
    cctx.fillStyle = '#fbfcfe';
    cctx.fillRect(0, 0, w, h);

    const max = 100;
    DATA.forEach(function (value, index) {
      const barH = (value / max) * (h - 70);
      const x = 50 + index * 118;

      cctx.fillStyle = '#e11d48';
      cctx.fillRect(x, h - barH - 34, 72, barH);
      cctx.fillStyle = '#6b7488';
      cctx.font = '12px Manrope, Segoe UI, sans-serif';
      cctx.textAlign = 'center';
      cctx.fillText('Q' + (index + 1), x + 36, h - 12);
      cctx.fillStyle = '#16181d';
      cctx.fillText(value, x + 36, h - barH - 44);
    });

    cctx.strokeStyle = '#dfe7f6';
    cctx.beginPath();
    cctx.moveTo(30, h - 34);
    cctx.lineTo(w - 20, h - 34);
    cctx.stroke();

    cctx.fillStyle = 'rgba(29, 78, 216, .35)';
    cctx.fillRect(window.__frames % w, 0, 2, h);
  }

  function tick() {
    window.__frames += 1;
    if (framesEl) {
      framesEl.textContent = window.__frames;
    }
    drawChart();
    requestAnimationFrame(tick);
  }

  requestAnimationFrame(tick);
})();
