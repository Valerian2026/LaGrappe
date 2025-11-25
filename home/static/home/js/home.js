
/* ====== Données (exemple) ====== */
const PRODUCTS = [
  { id:'pizza-royale', name:'Pizza Royale', price:15, img:'https://via.placeholder.com/420x280?text=Pizza+Royale', desc:'Délicieuse pizza aux saveurs royales.' },
  { id:'burger-maison', name:'Burger Maison', price:10, img:'https://via.placeholder.com/420x280?text=Burger+Maison', desc:'Burger juteux au goût unique.' },
  { id:'poulet-braise', name:'Poulet Braisé', price:12, img:'https://via.placeholder.com/420x280?text=Poulet+Brais%C3%A9', desc:'Poulet braisé, marinade maison.' },
  { id:'salade-fraicheur', name:'Salade Fraîcheur', price:7,  img:'https://via.placeholder.com/420x280?text=Salade+Fra%C3%AEcheur', desc:'Salade croquante et légère.' }

  ];

const PROMOS = [
  { pid:'pizza-royale',  label:'-20%', old:19,  new:15 },
  { pid:'burger-maison', label:'-15%', old:12,  new:10 },
  { pid:'poulet-braise', label:'-10%', old:13,  new:12 }
];

const NEWS = [
  /*{ title:'Ouverture du nouveau point de retrait', img:'https://images.unsplash.com/photo-1556741533-411cf82e4e2d?q=80&w=1200&auto=format&fit=crop', date:'09/2025', text:'Un nouveau point de retrait ouvre ses portes à Gombe pour vous servir plus vite.' },
  { title:'Nouvelle recette de burger 100% local', img:'https://images.unsplash.com/photo-1550317138-10000687a72b?q=80&w=1200&auto=format&fit=crop', date:'08/2025', text:'Découvrez notre burger maison revisité avec des produits locaux.' },
  { title:'Livraison élargie', img:'https://images.unsplash.com/photo-1542831371-29b0f74f9713?q=80&w=1200&auto=format&fit=crop', date:'08/2025', text:'Nous livrons désormais dans de nouveaux quartiers de Kinshasa.' }
  */
  ];

/* ====== Panier ====== */
const fmt = new Intl.NumberFormat('fr-FR', { style:'currency', currency:'USD', maximumFractionDigits:0 });
let cart = JSON.parse(localStorage.getItem('lagrappe_cart')) || {}; // { [id]: qty }
const saveCart = () => localStorage.setItem('lagrappe_cart', JSON.stringify(cart));

/** Retourne l'objet promo pour un produit donné (ou undefined) */
function getPromo(pid){
  return PROMOS.find(pr => pr.pid === pid);
}

/** Retourne le prix effectif (promo si dispo, sinon prix normal) */
function effectivePrice(pid){
  const prod = PRODUCTS.find(p => p.id === pid);
  if(!prod) return 0;
  const promo = getPromo(pid);
  return promo ? Number(promo.new) : Number(prod.price);
}

/** Décompose le panier en lignes avec prix effectif */
function cartItemsArray(){
  return Object.entries(cart).map(([id, qty])=>{
    const p = PRODUCTS.find(x=>x.id===id);
    if(!p) return null;
    const unit = effectivePrice(id);
    return { ...p, unit, qty, line: unit * qty };
  }).filter(Boolean);
}

function updateCartBadge(){
  const count = Object.values(cart).reduce((a,b)=>a+b,0);
  const badge = document.getElementById('cart-count');
  if (badge) badge.textContent = count;
}

/** Modifs panier */
function addToCart(id, delta=1){
  if(!PRODUCTS.some(p=>p.id===id)) return;
  cart[id] = Math.max( (cart[id]||0) + delta, 0 );
  if(cart[id] === 0) delete cart[id];
  saveCart(); renderMiniCart(); 
}

function setQty(id, qty){
  qty = Number(qty)||0;
  if(qty<=0){ delete cart[id]; }
  else { cart[id] = qty; }
  saveCart(); renderMiniCart();
}

function removeFromCart(id){
  delete cart[id]; saveCart(); renderMiniCart();
}

/* ====== Rendus ====== */
/* 
function renderProducts(){
  const wrap = document.getElementById('product-list');
  if (!wrap) return;
  wrap.innerHTML = '';
  PRODUCTS.forEach(p=>{
    const col = document.createElement('div');
    col.className = 'col-md-6 col-xl-4';
    const promo = getPromo(p.id);
    const priceHtml = promo
      ? `<div class="d-flex align-items-center gap-2">
           <span class="text-decoration-line-through text-muted">${fmt.format(promo.old)}</span>
           <span class="badge text-bg-warning text-dark fw-bold">${fmt.format(promo.new)}</span>
         </div>`
      : `<span class="badge text-bg-light">${fmt.format(p.price)}</span>`;

    col.innerHTML = `
      <div class="product-card h-100 d-flex flex-column">
        <img src="${p.img}" class="img-fluid mb-3 rounded" alt="${p.name}">
        <div class="d-flex justify-content-between align-items-center mb-1">
          <h5 class="mb-0">${p.name}</h5>
          ${priceHtml}
        </div>
        <p class="text-muted small mb-3">${p.desc}</p>
        <div class="mt-auto">
          <button class="btn btn-warning text-dark fw-bold w-100" data-add="${p.id}">
            <i class="bi bi-bag-plus me-1"></i> Ajouter au panier
          </button>
        </div>
      </div>`;
    wrap.appendChild(col);
  });

  // Délégation d'événements pour les boutons "Ajouter"
  wrap.addEventListener('click', (e)=>{
    const btn = e.target.closest('[data-add]');
    if(btn){ addToCart(btn.getAttribute('data-add'), 1); }
  }, { once:true }); // attaché une fois après rendu
}
  */
/*
function renderPromos(){
  const wrap = document.getElementById('promo-list');
  if (!wrap) return;
  wrap.innerHTML = '';
  PROMOS.forEach(pr=>{
    const p = PRODUCTS.find(x=>x.id===pr.pid);
    if(!p) return;
    const col = document.createElement('div');
    col.className = 'col-md-6 col-xl-4';
    col.innerHTML = `
      <div class="product-card h-100 d-flex flex-column position-relative">
        <span class="badge promo-badge position-absolute top-0 start-0 m-2">${pr.label}</span>
        <img src="${p.img}" class="img-fluid mb-3 rounded" alt="${p.name}">
        <h5 class="mb-1">${p.name}</h5>
        <p class="text-muted small mb-2">${p.desc}</p>
        <div class="d-flex align-items-center gap-2 mb-3">
          <span class="text-decoration-line-through text-muted">${fmt.format(pr.old)}</span>
          <span class="fw-bold">${fmt.format(pr.new)}</span>
        </div>
        <div class="mt-auto">
          <button class="btn btn-dark w-100" data-add="${p.id}">
            <i class="bi bi-cart-plus me-1"></i> J’en profite
          </button>
        </div>
      </div>`;
    wrap.appendChild(col);
  });

  wrap.addEventListener('click', (e)=>{
    const btn = e.target.closest('[data-add]');
    if(btn){ addToCart(btn.getAttribute('data-add'), 1); }
  }, { once:true });
}
*/
/* 
function renderNews(){
  const wrap = document.getElementById('news-list');
  if (!wrap) return;
  wrap.innerHTML = '';
  NEWS.forEach(n=>{
    const col = document.createElement('div');
    col.className = 'col-md-6 col-xl-4';
    col.innerHTML = `
      <div class="card h-100 news-card">
        <img src="${n.img}" class="card-img-top" alt="${n.title}">
        <div class="card-body d-flex flex-column">
          <div class="d-flex justify-content-between align-items-center mb-1">
            <h5 class="card-title mb-0">${n.title}</h5>
            <span class="badge text-bg-light">${n.date}</span>
          </div>
          <p class="card-text text-muted small mb-3">${n.text}</p>
          <a href="#" class="btn btn-outline-dark mt-auto btn-sm">Lire</a>
        </div>
      </div>`;
    wrap.appendChild(col);
  });
}
*/
/* ====== Mini-panier avec - / + / supprimer ====== */
function renderMiniCart(){
  const list = document.getElementById('cart-items');
  const totalEl = document.getElementById('cart-total');
  if (!list || !totalEl) { updateCartBadge(); return; }

  const items = cartItemsArray();
  list.innerHTML = '';
  let total = 0;

  if (items.length===0){
    list.innerHTML = `<li class="cart-empty">Votre panier est vide.</li>`;
  } else {
    items.forEach(it=>{
      total += it.line;
      const li = document.createElement('li');
      li.className = 'mb-2 d-flex align-items-center justify-content-between gap-2';
      li.innerHTML = `
        <div class="small flex-grow-1">
          <strong>${it.name}</strong><br>
          <span class="text-muted">${fmt.format(it.unit)} × ${it.qty} = <b>${fmt.format(it.line)}</b></span>
        </div>
        <div class="btn-group btn-group-sm" role="group" aria-label="Quantité">
          <button class="btn btn-outline-secondary" data-dec="${it.id}">−</button>
          <input class="form-control text-center" style="width:64px" value="${it.qty}" data-qty="${it.id}" />
          <button class="btn btn-outline-secondary" data-inc="${it.id}">+</button>
          <button class="btn btn-outline-danger" title="Supprimer" data-del="${it.id}">🗑️</button>
        </div>`;
      list.appendChild(li);
    });
  }

  totalEl.textContent = fmt.format(total);
  updateCartBadge();

  // Délégation sur la liste
  list.onclick = (e)=>{
    const inc = e.target.closest('[data-inc]'); if(inc) return addToCart(inc.getAttribute('data-inc'), +1);
    const dec = e.target.closest('[data-dec]'); if(dec) return addToCart(dec.getAttribute('data-dec'), -1);
    const del = e.target.closest('[data-del]'); if(del) return removeFromCart(del.getAttribute('data-del'));
  };
  list.onchange = (e)=>{
    const input = e.target.closest('input[data-qty]');
    if(input){ setQty(input.getAttribute('data-qty'), input.value); }
  };
}

/* ====== Compte à rebours ====== */
const PROMO_KEY = 'lagrappe_promo_ends_at';
function getPromoEnd(){
  const saved = localStorage.getItem(PROMO_KEY);
  if(saved) return new Date(saved);
  const ends = new Date(Date.now() + 48*60*60*1000);
  localStorage.setItem(PROMO_KEY, ends.toISOString());
  return ends;
}
const promoEnd = getPromoEnd();

function tickCountdown(){
  const el = document.getElementById('promo-countdown');
  if (!el) return;
  const diff = promoEnd - new Date();
  if (diff<=0){ el.textContent = "Terminé"; return; }
  const h = Math.floor(diff/3_600_000);
  const m = Math.floor((diff%3_600_000)/60_000);
  const s = Math.floor((diff%60_000)/1000);
  el.textContent = `${String(h).padStart(2,'0')}:${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')}`;
}

/* ====== Actions globales ====== */
document.getElementById('clear-btn')?.addEventListener('click', ()=>{
  cart = {}; saveCart(); renderMiniCart();
});

document.addEventListener('DOMContentLoaded', ()=>{
  renderProducts();
  renderPromos();
  renderNews();
  renderMiniCart();
  tickCountdown();
  setInterval(tickCountdown, 1000);
});

