/**
 * AKA-UKA MARKET — Frontend Application
 * Loads categories and foods from the API, handles filtering
 */

(function () {
  'use strict';

  const API = {
    categories: '/api/categories',
    foods: '/api/foods',
  };

  const PLACEHOLDER_IMG = '/static/images/placeholder.jpg';
  const BOT_LINK = 'https://t.me/sinovzakaz_bot';

  // State
  let allFoods = [];
  let categories = [];
  let activeCategory = 'all';

  // DOM refs
  const categoriesTabs = document.getElementById('categoriesTabs');
  const productsGrid = document.getElementById('productsGrid');
  const menuTitle = document.getElementById('menuTitle');

  // ========== INITIALIZATION ==========
  async function init() {
    try {
      const [catsRes, foodsRes] = await Promise.all([
        fetch(API.categories).then(r => r.json()),
        fetch(API.foods).then(r => r.json()),
      ]);

      categories = catsRes || [];
      allFoods = foodsRes || [];

      renderCategoryTabs();
      renderProducts();
    } catch (err) {
      console.error('Failed to load data:', err);
      productsGrid.innerHTML = `
        <div class="empty-state">
          <div class="empty-state-icon">😔</div>
          <div class="empty-state-text">
            Ma'lumotlarni yuklashda xatolik yuz berdi.<br>
            Sahifani qayta yuklang yoki keyinroq urinib ko'ring.
          </div>
        </div>
      `;
    }
  }

  // ========== CATEGORY TABS ==========
  function renderCategoryTabs() {
    // Keep the "Barchasi" tab, add others
    let tabsHTML = `<button class="cat-tab ${activeCategory === 'all' ? 'active' : ''}" data-cat="all">Barchasi</button>`;

    const catEmojis = {
      'lavash': '🌯', 'burger': '🍔', 'pizza': '🍕',
      'ichimlik': '🥤', 'sous': '🍟', 'shirinlik': '🍰',
      'salat': '🥗', 'sho\'rva': '🍲', 'non': '🍞',
      'go\'sht': '🥩', 'baliq': '🐟', 'desert': '🍨',
    };

    for (const cat of categories) {
      const name = cat.name || '';
      const nameLower = name.toLowerCase();
      let emoji = '📂';
      for (const [key, icon] of Object.entries(catEmojis)) {
        if (nameLower.includes(key)) {
          emoji = icon;
          break;
        }
      }

      tabsHTML += `<button class="cat-tab ${activeCategory === String(cat.id) ? 'active' : ''}" data-cat="${cat.id}">${emoji} ${name}</button>`;
    }

    categoriesTabs.innerHTML = tabsHTML;

    // Attach click events
    categoriesTabs.querySelectorAll('.cat-tab').forEach(btn => {
      btn.addEventListener('click', () => {
        activeCategory = btn.dataset.cat;
        // Update active class
        categoriesTabs.querySelectorAll('.cat-tab').forEach(t => t.classList.remove('active'));
        btn.classList.add('active');
        renderProducts();

        // Scroll tab into view
        btn.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'center' });
      });
    });
  }

  // ========== PRODUCTS RENDERING ==========
  function renderProducts() {
    let filtered = allFoods;

    if (activeCategory !== 'all') {
      const catId = parseInt(activeCategory);
      filtered = allFoods.filter(f => f.category_id === catId);
    }

    // Update section title
    if (activeCategory === 'all') {
      menuTitle.textContent = '🍽 Menyumiz';
    } else {
      const cat = categories.find(c => c.id === parseInt(activeCategory));
      menuTitle.textContent = cat ? `🍽 ${cat.name}` : '🍽 Menyumiz';
    }

    if (filtered.length === 0) {
      productsGrid.innerHTML = `
        <div class="empty-state">
          <div class="empty-state-icon">🍽</div>
          <div class="empty-state-text">
            Bu kategoriyada hozircha taomlar yo'q.<br>
            Tez orada yangilanadi!
          </div>
        </div>
      `;
      return;
    }

    productsGrid.innerHTML = filtered.map(food => createFoodCard(food)).join('');
  }

  function createFoodCard(food) {
    const imgSrc = food.photo_id ? `/photo/${food.photo_id}` : PLACEHOLDER_IMG;
    const price = formatPrice(food.price);
    const desc = food.description || "Mazali taom";
    const unavailableClass = food.is_available ? '' : ' unavailable';

    return `
      <div class="food-card${unavailableClass}">
        <img
          class="food-card-img"
          src="${imgSrc}"
          alt="${escapeHtml(food.name)}"
          loading="lazy"
          onerror="this.src='${PLACEHOLDER_IMG}'"
        >
        <div class="food-card-body">
          <div class="food-card-name">${escapeHtml(food.name)}</div>
          <div class="food-card-desc">${escapeHtml(desc)}</div>
          <div class="food-card-bottom">
            <div class="food-card-price">${price} <small>so'm</small></div>
            <a href="${BOT_LINK}" target="_blank" class="btn-cart" aria-label="Buyurtma berish" title="Telegram orqali buyurtma berish">
              🛒
            </a>
          </div>
        </div>
      </div>
    `;
  }

  // ========== UTILITIES ==========
  function formatPrice(num) {
    if (!num && num !== 0) return '0';
    return Math.round(num).toLocaleString('uz-UZ');
  }

  function escapeHtml(str) {
    if (!str) return '';
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
  }

  // ========== START ==========
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
