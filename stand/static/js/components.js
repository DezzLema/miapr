
(function () {
  'use strict';

  class ShopReview extends HTMLElement {
    connectedCallback() {
      if (this.shadowRoot) {
        return;
      }
      const root = this.attachShadow({ mode: 'open' });

      root.innerHTML =
        '<style>' +
        ':host{display:block;background:#fff;border:1px solid #e4e7ec;border-radius:14px;padding:18px 20px;' +
        'font-family:Manrope,"Segoe UI",system-ui,sans-serif;box-shadow:0 1px 2px rgba(22,24,29,.05)}' +
        '.head{display:flex;justify-content:space-between;align-items:center;margin-bottom:8px}' +
        '.author{font-weight:700;font-size:14.5px}' +
        '.date{color:#7b8193;font-size:12.5px}' +
        '.stars{color:#f5a623;letter-spacing:1px}' +
        '.text{color:#4b5162;font-size:14px;line-height:1.55;margin:0}' +
        '</style>' +
        '<div class="head"><span class="author"></span><span class="date"></span></div>' +
        '<div class="stars"></div>' +
        '<p class="text"></p>';
      root.querySelector('.author').textContent = this.getAttribute('author') || 'Покупатель';
      root.querySelector('.date').textContent = this.getAttribute('date') || '';
      const rating = Number(this.getAttribute('rating') || 5);
      root.querySelector('.stars').textContent = '★'.repeat(rating) + '☆'.repeat(5 - rating);
    }
  }

  class ShopRating extends HTMLElement {
    connectedCallback() {
      if (this.shadowRoot) {
        return;
      }
      const value = Number(this.getAttribute('value') || 0);
      const root = this.attachShadow({ mode: 'open' });
      root.innerHTML =
        '<style>span{font-size:18px;color:#f5a623}</style>' +
        '<span role="img" aria-label="Рейтинг ' + value + ' из 5">' +
        '★'.repeat(value) + '☆'.repeat(5 - value) + '</span>';
    }
  }

  customElements.define('shop-review', ShopReview);
  customElements.define('shop-rating', ShopRating);
})();

(function () {
  'use strict';

  const dialog = document.getElementById('dlg');
  const opener = document.getElementById('open-dialog');
  const closer = document.getElementById('close-dialog');
  if (!dialog || !opener) {
    return;
  }

  opener.addEventListener('click', function () {

    dialog.showModal();
  });

  if (closer) {
    closer.addEventListener('click', function () {
      dialog.close('close');
    });
  }
})();
