(function () {
  const meta = document.querySelector('meta[name="csrf-token"]');
  const csrfToken = meta ? meta.content : '';

  function post(url, body) {
    return fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
        'X-CSRFToken': csrfToken,
      },
      body: JSON.stringify(body || {}),
    })
      .then(async (response) => ({ status: response.status, data: await response.json() }))
      .catch(() => ({ status: 0, data: { ok: false, message: 'Помилка запиту. Спробуйте ще раз.' } }));
  }

  function showMessage(text, type) {
    const box = document.createElement('div');
    box.className = `alert alert-${type} position-fixed top-0 end-0 m-3 shadow`;
    box.style.zIndex = 2000;
    box.textContent = text;
    document.body.appendChild(box);
    setTimeout(() => box.remove(), 2500);
  }

  document.addEventListener('click', async (event) => {
    const cartBtn = event.target.closest('.add-to-cart-btn');
    if (cartBtn) {
      const id = cartBtn.dataset.productId;
      const qtyInput = document.getElementById(`qty-${id}`);
      const quantity = qtyInput ? parseInt(qtyInput.value, 10) || 1 : 1;
      const { data } = await post(`/api/cart/add/${id}`, { quantity });
      if (data.cart_count !== undefined) {
        document.getElementById('cart-count').textContent = data.cart_count;
      }
      showMessage(data.message, data.ok ? 'success' : 'warning');
      return;
    }

    const wishBtn = event.target.closest('.wishlist-btn');
    if (wishBtn) {
      const { status, data } = await post(`/api/wishlist/toggle/${wishBtn.dataset.productId}`);
      if (status === 401) {
        window.location.href = data.login_url;
        return;
      }
      if (status !== 200) {
        showMessage(data.message || 'Помилка запиту.', 'warning');
        return;
      }
      wishBtn.textContent = data.active ? '♥' : '♡';
      const card = wishBtn.closest('[data-wishlist-card]');
      if (card && !data.active) {
        card.remove();
      }
      showMessage(data.active ? 'Додано до списку бажань' : 'Видалено зі списку бажань', 'info');
    }
  });
})();