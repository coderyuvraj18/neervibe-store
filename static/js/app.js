/**
 * NeerVibe Storefront JavaScript Logic
 * State management for Cart, Cart Drawer, FAQs, and Micro-interactions
 */

const CART_KEY = 'neervibe_cart_v1';

// Initial state
let cart = JSON.parse(localStorage.getItem(CART_KEY)) || [];

// Save cart to local storage and update UI
function saveCart() {
  localStorage.setItem(CART_KEY, JSON.stringify(cart));
  updateCartUI();
}

// Add item to cart
function addToCart(product, quantity = 1) {
  const existingIndex = cart.findIndex(item => item.id === product.id);
  if (existingIndex > -1) {
    cart[existingIndex].quantity += quantity;
  } else {
    cart.push({
      id: product.id,
      slug: product.slug,
      title: product.title,
      price: product.price,
      image_url: product.image_url,
      size: product.size,
      quantity: quantity
    });
  }
  saveCart();
  showToast(`Added ${quantity}x ${product.title} to cart!`);
  openCartDrawer();
}

// Update item quantity
function updateItemQuantity(productId, newQty) {
  if (newQty <= 0) {
    removeFromCart(productId);
    return;
  }
  const item = cart.find(i => i.id === productId);
  if (item) {
    item.quantity = newQty;
    saveCart();
  }
}

// Remove item from cart
function removeFromCart(productId) {
  cart = cart.filter(i => i.id !== productId);
  saveCart();
}

// Get total count & subtotal
function getCartSummary() {
  const count = cart.reduce((sum, item) => sum + item.quantity, 0);
  const subtotal = cart.reduce((sum, item) => sum + (item.price * item.quantity), 0);
  return { count, subtotal };
}

// Update header badge and drawer UI
function updateCartUI() {
  const { count, subtotal } = getCartSummary();

  // Header badges
  document.querySelectorAll('.cart-count-badge').forEach(el => {
    el.textContent = count;
    el.style.display = count > 0 ? 'flex' : 'none';
  });

  // Drawer items container
  const drawerBody = document.getElementById('cart-drawer-items');
  if (drawerBody) {
    if (cart.length === 0) {
      drawerBody.innerHTML = `
        <div style="text-align: center; padding: 3rem 1rem;">
          <div style="font-size: 3rem; margin-bottom: 1rem;">🌿</div>
          <h4 style="font-family: var(--font-serif); font-size: 1.25rem; margin-bottom: 0.5rem;">Your Cart is Empty</h4>
          <p style="color: var(--color-text-muted); font-size: 0.9rem; margin-bottom: 1.5rem;">Discover our pure organic juices and nourish your wellness today.</p>
          <a href="/index.html#products" onclick="closeCartDrawer()" class="btn btn-primary btn-sm">Shop Organic Juices</a>
        </div>
      `;
    } else {
      drawerBody.innerHTML = cart.map(item => `
        <div class="cart-item">
          <img src="${item.image_url}" alt="${item.title}" class="cart-item-img">
          <div class="cart-item-info">
            <div class="cart-item-title">${item.title}</div>
            <div class="cart-item-price">₹${item.price} <span style="font-size:0.75rem; color:var(--color-text-muted);">(${item.size})</span></div>
            <div class="cart-item-actions">
              <div class="qty-selector" style="transform: scale(0.85); transform-origin: left center;">
                <button class="qty-btn" onclick="updateItemQuantity(${item.id}, ${item.quantity - 1})">-</button>
                <input class="qty-input" type="text" value="${item.quantity}" readonly>
                <button class="qty-btn" onclick="updateItemQuantity(${item.id}, ${item.quantity + 1})">+</button>
              </div>
              <button class="remove-item-btn" onclick="removeFromCart(${item.id})">Remove</button>
            </div>
          </div>
        </div>
      `).join('');
    }
  }

  // Subtotal display
  const subtotalEl = document.getElementById('cart-drawer-subtotal');
  if (subtotalEl) {
    subtotalEl.textContent = `₹${subtotal.toFixed(2)}`;
  }

  // Free shipping bar
  const freeShippingBar = document.getElementById('cart-free-shipping-text');
  if (freeShippingBar) {
    const diff = 500 - subtotal;
    if (diff > 0 && subtotal > 0) {
      freeShippingBar.innerHTML = `Add <strong>₹${diff.toFixed(2)}</strong> more for <strong>FREE Shipping</strong>! 🚚`;
    } else if (subtotal >= 500) {
      freeShippingBar.innerHTML = `🎉 You have unlocked <strong>FREE Shipping</strong>!`;
    } else {
      freeShippingBar.innerHTML = `🌿 Free Shipping on orders over ₹500`;
    }
  }
}

// Open & Close Cart Drawer
function openCartDrawer() {
  document.getElementById('cart-overlay')?.classList.add('active');
  document.getElementById('cart-drawer')?.classList.add('active');
  document.body.style.overflow = 'hidden';
}

function closeCartDrawer() {
  document.getElementById('cart-overlay')?.classList.remove('active');
  document.getElementById('cart-drawer')?.classList.remove('active');
  document.body.style.overflow = '';
}

// Toast notification helper
function showToast(message) {
  let toast = document.getElementById('toast-notification');
  if (!toast) {
    toast = document.createElement('div');
    toast.id = 'toast-notification';
    toast.style.cssText = `
      position: fixed;
      bottom: 2rem;
      left: 50%;
      transform: translateX(-50%) translateY(100px);
      background-color: var(--color-primary-dark);
      color: #FFFFFF;
      padding: 0.85rem 1.5rem;
      border-radius: var(--radius-full);
      box-shadow: 0 10px 30px rgba(0,0,0,0.2);
      font-weight: 500;
      font-size: 0.9rem;
      z-index: 9999;
      transition: transform 0.3s cubic-bezier(0.175, 0.885, 0.32, 1.275);
      pointer-events: none;
    `;
    document.body.appendChild(toast);
  }
  toast.textContent = message;
  toast.style.transform = 'translateX(-50%) translateY(0)';
  setTimeout(() => {
    toast.style.transform = 'translateX(-50%) translateY(100px)';
  }, 3000);
}

// FAQ Accordions
function initFaqs() {
  document.querySelectorAll('.faq-question').forEach(button => {
    button.addEventListener('click', () => {
      const faqItem = button.parentElement;
      const isOpen = faqItem.classList.contains('open');

      // Close all other faqs
      document.querySelectorAll('.faq-item').forEach(item => item.classList.remove('open'));

      if (!isOpen) {
        faqItem.classList.add('open');
      }
    });
  });
}

// Initialize on DOM load
document.addEventListener('DOMContentLoaded', () => {
  updateCartUI();
  initFaqs();
});
