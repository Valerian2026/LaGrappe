// === Panier partagé (localStorage) ===
// Structures:
//  - lagrappe_cart: { [id]: qty }
//  - lagrappe_items: { [id]: {id, name, price, img} }

const CART_KEY = "lagrappe_cart";
const ITEMS_KEY = "lagrappe_items";
const CURRENCY = "USD";

const fmt = new Intl.NumberFormat("fr-FR", {
  style: "currency",
  currency: CURRENCY,
  maximumFractionDigits: 0,
});

function loadCart() {
  return JSON.parse(localStorage.getItem(CART_KEY) || "{}");
}
function saveCart(cart) {
  localStorage.setItem(CART_KEY, JSON.stringify(cart));
}
function loadItems() {
  return JSON.parse(localStorage.getItem(ITEMS_KEY) || "{}");
}
function saveItems(items) {
  localStorage.setItem(ITEMS_KEY, JSON.stringify(items));
}

function syncBadge() {
  const cart = loadCart();
  const count = Object.values(cart).reduce((a, b) => a + b, 0);
  const badge = document.getElementById("cart-count");
  if (badge) badge.textContent = count || 0;
}

function addToCart(product, qty = 1) {
  // product = {id, name, price, img}
  if (!product || !product.id) return;

  const cart = loadCart();
  const items = loadItems();

  if (!items[product.id]) {
    items[product.id] = {
      id: product.id,
      name: product.name,
      price: product.price,
      img: product.img || "",
    };
    saveItems(items);
  }

  cart[product.id] = (cart[product.id] || 0) + qty;
  if (cart[product.id] <= 0) delete cart[product.id];
  saveCart(cart);
  syncBadge();
}

function setQty(id, qty) {
  const cart = loadCart();
  if (qty <= 0) delete cart[id];
  else cart[id] = qty;
  saveCart(cart);
  syncBadge();
}

function removeFromCart(id) {
  const cart = loadCart();
  delete cart[id];
  saveCart(cart);
  syncBadge();
}

function clearCart() {
  saveCart({});
  syncBadge();
}

function cartLines() {
  const cart = loadCart();
  const items = loadItems();
  return Object.entries(cart)
    .map(([id, q]) => {
      const p = items[id];
      if (!p) return null;
      return { ...p, qty: q, line: (p.price || 0) * q };
    })
    .filter(Boolean);
}

function cartTotal() {
  return cartLines().reduce((s, l) => s + l.line, 0);
}

// Expose global pour les onclick HTML
window.lgCart = {
  addToCart,
  setQty,
  removeFromCart,
  clearCart,
  cartLines,
  cartTotal,
  fmt,
  syncBadge,
};

