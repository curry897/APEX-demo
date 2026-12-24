'use strict';

// All interactions use the already-exported public aggregate data in the document.
const search = document.querySelector('#catalog-search');
const category = document.querySelector('#catalog-type');
const inventory = Array.from(document.querySelectorAll('#inventory tbody tr'));
const inventoryCount = document.querySelector('#inventory-count');
const more = document.querySelector('#inventory-more');
const pageSize = 12;
let showAll = false;

function renderInventory() {
  const query = search.value.trim().toLowerCase();
  const selectedCategory = category.value;
  const matches = inventory.filter(row => {
    return (!selectedCategory || row.dataset.category === selectedCategory) &&
      (!query || row.textContent.toLowerCase().includes(query));
  });
  const visible = new Set(showAll ? matches : matches.slice(0, pageSize));
  inventory.forEach(row => { row.hidden = !visible.has(row); });
  inventoryCount.textContent = matches.length
    ? `显示 ${visible.size} / ${matches.length} 项 · 全部 ${inventory.length} 项`
    : '未找到匹配渠道';
  more.hidden = matches.length <= pageSize;
  more.textContent = showAll ? '收起列表' : `显示全部 ${matches.length} 项`;
  more.setAttribute('aria-expanded', String(showAll));
}

function resetInventory() {
  showAll = false;
  renderInventory();
}

search.addEventListener('input', resetInventory);
category.addEventListener('change', resetInventory);
more.addEventListener('click', () => {
  showAll = !showAll;
  renderInventory();
});
renderInventory();

const evidenceFilter = document.querySelector('#evidence-filter');
const evidenceRows = Array.from(document.querySelectorAll('#evidence-table tbody tr'));
evidenceFilter.addEventListener('change', () => {
  const type = evidenceFilter.value;
  evidenceRows.forEach(row => { row.hidden = Boolean(type && row.dataset.evidence !== type); });
});

const navItems = Array.from(document.querySelectorAll('nav a[href^="#"]'));
if ('IntersectionObserver' in window) {
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      navItems.forEach(link => {
        if (link.hash === `#${entry.target.id}`) link.setAttribute('aria-current', 'location');
        else link.removeAttribute('aria-current');
      });
    }
  }, { rootMargin: '-15% 0px -60% 0px' });
  navItems.forEach(link => observer.observe(document.querySelector(link.hash)));
}
