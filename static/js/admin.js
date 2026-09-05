/**
 * NeerVibe Admin Dashboard Logic
 * Handles Admin authentication, metrics, order management, status updates, stock control, product catalog, and CSV export.
 */

const ADMIN_TOKEN_KEY = 'neervibe_admin_token';
let catalogProducts = [];

function getAdminToken() {
  return localStorage.getItem(ADMIN_TOKEN_KEY);
}

function checkAdminAuth() {
  const token = getAdminToken();
  const isLoginPage = window.location.pathname.includes('/admin/index.html') || window.location.pathname === '/admin/';
  
  if (!token && !isLoginPage) {
    window.location.href = '/admin/index.html';
  } else if (token && isLoginPage) {
    window.location.href = '/admin/dashboard.html';
  }
}

// Admin Login
async function handleAdminLogin(event) {
  event.preventDefault();
  const email = document.getElementById('admin-email').value;
  const password = document.getElementById('admin-password').value;
  const errorEl = document.getElementById('login-error');

  try {
    const res = await fetch('/api/admin/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password })
    });

    const data = await res.json();
    if (res.ok && data.access_token) {
      localStorage.setItem(ADMIN_TOKEN_KEY, data.access_token);
      window.location.href = '/admin/dashboard.html';
    } else {
      errorEl.textContent = data.detail || 'Invalid email or password';
      errorEl.style.display = 'block';
    }
  } catch (err) {
    errorEl.textContent = 'Server connection error: ' + err.message;
    errorEl.style.display = 'block';
  }
}

// Fetch and render dashboard metrics & stock levels
async function loadDashboardStats() {
  const token = getAdminToken();
  if (!token) return;

  try {
    const res = await fetch('/api/admin/stats', {
      headers: { 'Authorization': `Bearer ${token}` }
    });

    if (res.status === 401) {
      logoutAdmin();
      return;
    }

    const data = await res.json();
    
    document.getElementById('stat-today-rev').textContent = `₹${data.today_revenue.toLocaleString('en-IN')}`;
    document.getElementById('stat-month-rev').textContent = `₹${data.month_revenue.toLocaleString('en-IN')}`;
    document.getElementById('stat-total-rev').textContent = `₹${data.total_revenue.toLocaleString('en-IN')}`;
    document.getElementById('stat-total-orders').textContent = data.total_orders_count;
    document.getElementById('stat-pending-orders').textContent = data.pending_orders;
    document.getElementById('stat-packed-orders').textContent = data.packed_orders;
    document.getElementById('stat-shipped-orders').textContent = data.shipped_orders;
    document.getElementById('stat-delivered-orders').textContent = data.delivered_orders;

    // Render stock controls
    const stockContainer = document.getElementById('stock-levels-container');
    if (stockContainer) {
      stockContainer.innerHTML = data.products_stock.map(p => `
        <div class="stock-card ${p.stock < 20 ? 'low-stock' : ''}">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.75rem;">
            <h4 style="font-weight:700; font-size:1.05rem;">${p.title}</h4>
            ${p.stock < 20 ? '<span class="badge badge-danger">⚠️ Low Stock</span>' : '<span class="badge badge-success">In Stock</span>'}
          </div>
          <div style="display:flex; align-items:center; gap:1rem;">
            <label style="font-size:0.9rem; font-weight:500;">Units Available:</label>
            <input type="number" id="stock-input-${p.id}" value="${p.stock}" min="0" class="stock-num-input">
            <button onclick="updateStock(${p.id})" class="btn btn-sm btn-outline">Update Stock</button>
          </div>
        </div>
      `).join('');
    }

  } catch (err) {
    console.error('Error loading dashboard stats:', err);
  }
}

// Fetch and render orders table
async function loadOrdersTable() {
  const token = getAdminToken();
  if (!token) return;

  const searchInput = document.getElementById('order-search-input')?.value || '';
  const paymentFilter = document.getElementById('payment-filter')?.value || '';
  const statusFilter = document.getElementById('status-filter')?.value || '';

  const params = new URLSearchParams();
  if (searchInput) params.append('search', searchInput);
  if (paymentFilter) params.append('payment_status', paymentFilter);
  if (statusFilter) params.append('fulfillment_status', statusFilter);

  try {
    const res = await fetch(`/api/admin/orders?${params.toString()}`, {
      headers: { 'Authorization': `Bearer ${token}` }
    });

    const orders = await res.json();
    const tableBody = document.getElementById('admin-orders-tbody');
    if (!tableBody) return;

    if (orders.length === 0) {
      tableBody.innerHTML = `<tr><td colspan="7" style="text-align:center; padding:2rem; color:var(--color-text-muted);">No orders found matching criteria.</td></tr>`;
      return;
    }

    tableBody.innerHTML = orders.map(o => `
      <tr>
        <td><strong>${o.order_code}</strong><br><small style="color:#6B7280;">${new Date(o.created_at).toLocaleString()}</small></td>
        <td>
          <strong>${o.customer_name}</strong><br>
          <span style="font-size:0.8rem; color:#6B7280;">${o.customer_phone} • ${o.customer_email}</span>
        </td>
        <td>
          <div style="font-size:0.85rem;">${o.address_line1}, ${o.city}, ${o.state} - ${o.pincode}</div>
        </td>
        <td>
          ${o.items.map(i => `<div style="font-size:0.85rem;">• ${i.product_title} (${i.quantity}x)</div>`).join('')}
        </td>
        <td><strong>₹${o.total_amount.toFixed(2)}</strong></td>
        <td>
          <span class="badge ${o.payment_status === 'Paid' ? 'badge-success' : o.payment_status === 'Failed' ? 'badge-danger' : 'badge-warning'}">
            ${o.payment_status}
          </span>
        </td>
        <td>
          <select onchange="updateOrderStatus(${o.id}, this.value)" class="status-select">
            <option value="Pending" ${o.fulfillment_status === 'Pending' ? 'selected' : ''}>Pending</option>
            <option value="Packed" ${o.fulfillment_status === 'Packed' ? 'selected' : ''}>Packed</option>
            <option value="Shipped" ${o.fulfillment_status === 'Shipped' ? 'selected' : ''}>Shipped</option>
            <option value="Delivered" ${o.fulfillment_status === 'Delivered' ? 'selected' : ''}>Delivered</option>
          </select>
        </td>
      </tr>
    `).join('');

  } catch (err) {
    console.error('Error loading orders table:', err);
  }
}

// 1-Click Export Orders to CSV
async function exportOrdersCSV() {
  const token = getAdminToken();
  if (!token) return;

  const searchInput = document.getElementById('order-search-input')?.value || '';
  const paymentFilter = document.getElementById('payment-filter')?.value || '';
  const statusFilter = document.getElementById('status-filter')?.value || '';

  const params = new URLSearchParams();
  if (searchInput) params.append('search', searchInput);
  if (paymentFilter) params.append('payment_status', paymentFilter);
  if (statusFilter) params.append('fulfillment_status', statusFilter);

  try {
    const res = await fetch(`/api/admin/orders/export-csv?${params.toString()}`, {
      headers: { 'Authorization': `Bearer ${token}` }
    });

    if (!res.ok) {
      alert("Failed to export orders CSV");
      return;
    }

    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    
    const contentDisposition = res.headers.get('Content-Disposition');
    let filename = `NeerVibe_Orders_${new Date().toISOString().slice(0,10).replace(/-/g,'')}.csv`;
    if (contentDisposition && contentDisposition.includes('filename=')) {
      filename = contentDisposition.split('filename=')[1].replace(/"/g, '');
    }
    
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(url);
  } catch (err) {
    alert("Export Error: " + err.message);
  }
}

// Product Catalog Management Functions
async function loadProductsCatalog() {
  const tableBody = document.getElementById('admin-catalog-tbody');
  if (!tableBody) return;

  try {
    const res = await fetch('/api/products');
    catalogProducts = await res.json();

    if (catalogProducts.length === 0) {
      tableBody.innerHTML = `<tr><td colspan="6" style="text-align:center; padding:2rem;">No products found in catalog.</td></tr>`;
      return;
    }

    tableBody.innerHTML = catalogProducts.map(p => `
      <tr>
        <td>
          <img src="${p.image_url}" alt="${p.title}" style="width:48px; height:48px; border-radius:6px; object-fit:cover;">
        </td>
        <td>
          <strong>${p.title}</strong><br>
          <span style="font-size:0.8rem; color:#6B7280;">${p.subtitle || p.size} • slug: ${p.slug}</span>
        </td>
        <td>
          <strong>₹${p.price}</strong>
          ${p.mrp ? `<br><small style="text-decoration:line-through; color:#9CA3AF;">₹${p.mrp}</small>` : ''}
        </td>
        <td>${p.size}</td>
        <td>
          <span class="badge ${p.stock < 20 ? 'badge-danger' : 'badge-success'}">${p.stock} Units</span>
        </td>
        <td>
          <div style="display:flex; gap:0.5rem;">
            <button onclick="editProduct(${p.id})" class="btn btn-sm btn-outline">Edit</button>
            <button onclick="deleteProduct(${p.id})" class="btn btn-sm btn-outline" style="color:var(--color-danger); border-color:var(--color-danger);">Remove</button>
          </div>
        </td>
      </tr>
    `).join('');

  } catch (err) {
    console.error('Error loading products catalog:', err);
  }
}

// Modal open / close
function openProductModal(productId = null) {
  const overlay = document.getElementById('product-modal-overlay');
  const title = document.getElementById('modal-product-title');
  const form = document.getElementById('product-form');
  form.reset();

  if (productId) {
    const prod = catalogProducts.find(p => p.id === productId);
    if (prod) {
      title.textContent = `Edit Product — ${prod.title}`;
      document.getElementById('form-product-id').value = prod.id;
      document.getElementById('form-product-title').value = prod.title;
      document.getElementById('form-product-subtitle').value = prod.subtitle || '';
      document.getElementById('form-product-price').value = prod.price;
      document.getElementById('form-product-mrp').value = prod.mrp || '';
      document.getElementById('form-product-size').value = prod.size;
      document.getElementById('form-product-stock').value = prod.stock;
      document.getElementById('form-product-image-url').value = prod.image_url;
      document.getElementById('form-img-preview').src = prod.image_url;
      document.getElementById('form-product-description').value = prod.description;
      document.getElementById('form-product-benefits').value = (prod.benefits || []).join('\n');
      
      const nutritionLines = prod.nutrition ? Object.entries(prod.nutrition).map(([k, v]) => `${k}: ${v}`).join('\n') : '';
      document.getElementById('form-product-nutrition').value = nutritionLines;
    }
  } else {
    title.textContent = "Add New Product to Store";
    document.getElementById('form-product-id').value = "";
    document.getElementById('form-product-image-url').value = "/images/ref_img_2.jpg";
    document.getElementById('form-img-preview').src = "/images/ref_img_2.jpg";
    document.getElementById('form-product-nutrition').value = "";
  }

  overlay.classList.add('active');
}

function closeProductModal() {
  document.getElementById('product-modal-overlay')?.classList.remove('active');
}

function closeProductModalOnBackdrop(e) {
  if (e.target.id === 'product-modal-overlay') {
    closeProductModal();
  }
}

// Upload Product Image
async function uploadImageFile(input) {
  const file = input.files[0];
  if (!file) return;

  const token = getAdminToken();
  const formData = new FormData();
  formData.append('file', file);

  try {
    const res = await fetch('/api/admin/upload-image', {
      method: 'POST',
      headers: { 'Authorization': `Bearer ${token}` },
      body: formData
    });

    const data = await res.json();
    if (res.ok && data.image_url) {
      document.getElementById('form-product-image-url').value = data.image_url;
      document.getElementById('form-img-preview').src = data.image_url;
    } else {
      alert("Image upload failed: " + (data.detail || "Server error"));
    }
  } catch (err) {
    alert("Image upload error: " + err.message);
  }
}

// Save Product (Create or Edit)
async function handleProductFormSubmit(e) {
  e.preventDefault();
  const token = getAdminToken();
  const saveBtn = document.getElementById('save-product-btn');
  saveBtn.disabled = true;
  saveBtn.textContent = "Saving Product...";

  const productId = document.getElementById('form-product-id').value;
  const benefitsText = document.getElementById('form-product-benefits').value;
  const benefitsList = benefitsText.split('\n').map(b => b.trim()).filter(b => b.length > 0);

  const nutritionText = document.getElementById('form-product-nutrition').value;
  const nutritionDict = {};
  nutritionText.split('\n').forEach(line => {
    const parts = line.split(':');
    if (parts.length >= 2) {
      const key = parts[0].trim();
      const val = parts.slice(1).join(':').trim();
      if (key && val) nutritionDict[key] = val;
    }
  });

  const payload = {
    title: document.getElementById('form-product-title').value,
    subtitle: document.getElementById('form-product-subtitle').value || null,
    price: parseFloat(document.getElementById('form-product-price').value),
    mrp: parseFloat(document.getElementById('form-product-mrp').value) || null,
    size: document.getElementById('form-product-size').value,
    stock: parseInt(document.getElementById('form-product-stock').value),
    image_url: document.getElementById('form-product-image-url').value,
    description: document.getElementById('form-product-description').value,
    benefits: benefitsList,
    nutrition: nutritionDict
  };

  const url = productId ? `/api/admin/products/${productId}` : '/api/admin/products';
  const method = productId ? 'PUT' : 'POST';

  try {
    const res = await fetch(url, {
      method: method,
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      },
      body: JSON.stringify(payload)
    });

    const data = await res.json();
    if (res.ok) {
      alert(productId ? "Product updated successfully!" : "New product added to store catalog!");
      closeProductModal();
      loadProductsCatalog();
      loadDashboardStats();
    } else {
      alert("Failed to save product: " + (data.detail || "Error saving"));
    }
  } catch (err) {
    alert("Error: " + err.message);
  } finally {
    saveBtn.disabled = false;
    saveBtn.textContent = "Save Product to Store";
  }
}

function editProduct(productId) {
  openProductModal(productId);
}

// Delete Product
async function deleteProduct(productId) {
  const prod = catalogProducts.find(p => p.id === productId);
  if (!confirm(`Are you sure you want to remove "${prod ? prod.title : 'this product'}" from the active store catalog?`)) {
    return;
  }

  const token = getAdminToken();
  try {
    const res = await fetch(`/api/admin/products/${productId}`, {
      method: 'DELETE',
      headers: { 'Authorization': `Bearer ${token}` }
    });

    if (res.ok) {
      loadProductsCatalog();
      loadDashboardStats();
    } else {
      alert("Failed to remove product.");
    }
  } catch (err) {
    alert("Error: " + err.message);
  }
}

// Update order status
async function updateOrderStatus(orderId, newStatus) {
  const token = getAdminToken();
  try {
    const res = await fetch(`/api/admin/orders/${orderId}/status`, {
      method: 'PATCH',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      },
      body: JSON.stringify({ fulfillment_status: newStatus })
    });
    if (res.ok) {
      loadDashboardStats();
    } else {
      alert('Failed to update status');
    }
  } catch (err) {
    alert('Error: ' + err.message);
  }
}

// Update product stock
async function updateStock(productId) {
  const token = getAdminToken();
  const newStock = parseInt(document.getElementById(`stock-input-${productId}`).value);
  if (isNaN(newStock) || newStock < 0) {
    alert('Please enter a valid stock quantity');
    return;
  }

  try {
    const res = await fetch('/api/admin/stock', {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      },
      body: JSON.stringify({ product_id: productId, stock: newStock })
    });
    if (res.ok) {
      alert('Stock level updated successfully!');
      loadDashboardStats();
      loadProductsCatalog();
    } else {
      alert('Failed to update stock');
    }
  } catch (err) {
    alert('Error: ' + err.message);
  }
}

// Logout
function logoutAdmin() {
  localStorage.removeItem(ADMIN_TOKEN_KEY);
  window.location.href = '/admin/index.html';
}

document.addEventListener('DOMContentLoaded', () => {
  checkAdminAuth();
  if (window.location.pathname.includes('/admin/dashboard.html')) {
    loadDashboardStats();
    loadOrdersTable();
    loadProductsCatalog();
  }
});
