// UrbanThread Frontend Interactions

document.addEventListener('DOMContentLoaded', () => {
  // PDP Image Gallery Switcher
  const mainImg = document.getElementById('pdp-main-image');
  const thumbs = document.querySelectorAll('.pdp-thumb');
  if (mainImg && thumbs.length > 0) {
    thumbs.forEach((thumb) => {
      thumb.addEventListener('click', () => {
        mainImg.src = thumb.dataset.fullSrc || thumb.src;
        thumbs.forEach((t) => t.classList.remove('active'));
        thumb.classList.add('active');
      });
    });
  }

  // PDP Variant Selector: update max quantity & stock badge
  const variantSelect = document.getElementById('variant-select');
  const qtyInput = document.getElementById('qty-input');
  const stockBadge = document.getElementById('variant-stock-badge');
  const addCartBtn = document.getElementById('add-to-cart-btn');
  const buyNowBtn = document.getElementById('buy-now-btn');

  if (variantSelect && qtyInput && stockBadge) {
    const updateVariantState = () => {
      const selected = variantSelect.options[variantSelect.selectedIndex];
      const stock = parseInt(selected.dataset.stock || '0', 10);
      if (stock > 0) {
        stockBadge.textContent = `In Stock (${stock} available)`;
        stockBadge.className = 'badge bg-success-subtle text-success border border-success-subtle';
        qtyInput.max = stock;
        if (parseInt(qtyInput.value, 10) > stock) {
          qtyInput.value = stock;
        }
        if (addCartBtn) addCartBtn.disabled = false;
        if (buyNowBtn) buyNowBtn.disabled = false;
      } else {
        stockBadge.textContent = 'Out of Stock';
        stockBadge.className = 'badge bg-danger-subtle text-danger border border-danger-subtle';
        if (addCartBtn) addCartBtn.disabled = true;
        if (buyNowBtn) buyNowBtn.disabled = true;
      }
    };

    variantSelect.addEventListener('change', updateVariantState);
    updateVariantState();
  }
});
