    const BREAKFAST = [
      { id:'omelette',    name:'Omelette nature',   price:4,  img:'https://via.placeholder.com/420x280?text=Omelette', desc:'Œufs frais battus, sel & poivre.' },
      { id:'beignets',    name:'Beignets chauds',  price:3,  img:'https://via.placeholder.com/420x280?text=Beignets', desc:'Beignets dorés, sucre léger.' },
      { id:'pain-beurre', name:'Pain & beurre',    price:2,  img:'https://via.placeholder.com/420x280?text=Pain+Beurre', desc:'Tranche pain, beurre doux.' }
    ];
    const SIDES = [
      { id:'frites',  name:'Frites croustillantes', price:3, img:'https://via.placeholder.com/420x280?text=Frites', desc:'Pommes de terre fraîches.' },
      { id:'banane',  name:'Banane plantain',       price:3, img:'https://via.placeholder.com/420x280?text=Plantain', desc:'Plantain frit, légèrement sucré.' },
      { id:'riz',     name:'Riz blanc',             price:2, img:'https://via.placeholder.com/420x280?text=Riz', desc:'Riz nature parfumé.' }
    ];
    const DRINKS = [
      { id:'eau',     name:'Eau minérale 50cl', price:1, img:'https://via.placeholder.com/420x280?text=Eau', desc:'Fraîche, scellée.' },
      { id:'soda',    name:'Soda 33cl',         price:2, img:'https://via.placeholder.com/420x280?text=Soda', desc:'Sélection au choix.' },
      { id:'jus',     name:'Jus naturel',       price:3, img:'https://via.placeholder.com/420x280?text=Jus', desc:'Fruits locaux pressés.' }
    ];

    const money = new Intl.NumberFormat('fr-FR', { style:'currency', currency:'USD', maximumFractionDigits:0 });

    function cardHTML(p){
      return `
        <div class="product-card h-100 d-flex flex-column">
          <img src="${p.img}" class="img-fluid mb-3" alt="${p.name}">
          <div class="d-flex justify-content-between align-items-center mb-1">
            <h5 class="mb-0">${p.name}</h5>
            <span class="badge text-bg-light">${money.format(p.price)}</span>
          </div>
          <p class="text-muted small mb-3">${p.desc||""}</p>
          <div class="mt-auto">
            <button class="btn btn-brand w-100" onclick='lgCart.addToCart(${JSON.stringify(p)})'>
              <i class="bi bi-bag-plus me-1"></i> Ajouter au panier
            </button>
          </div>
        </div>`;
    }

    function renderList(list, containerId){
      const wrap = document.getElementById(containerId);
      wrap.innerHTML = '';
      list.forEach(p=>{
        const col = document.createElement('div');
        col.className = 'col-sm-6 col-lg-4';
        col.innerHTML = cardHTML(p);
        wrap.appendChild(col);
      });
    }

    document.addEventListener('DOMContentLoaded', ()=>{
      renderList(BREAKFAST, 'list-breakfast');
      renderList(SIDES, 'list-sides');
      renderList(DRINKS, 'list-drinks');
      lgCart.syncBadge();
    });

const lgCart = {
  items: JSON.parse(localStorage.getItem("lg-cart") || "[]"),

  save() {
    localStorage.setItem("lg-cart", JSON.stringify(this.items));
    this.syncBadge();
  },

  addToCart(product) {
    const found = this.items.find(p => p.id === product.id);
    if (found) found.qty += 1;
    else this.items.push({ ...product, qty: 1 });
    this.save();
    alert(`${product.name} ajouté au panier`);
  },

  syncBadge() {
    const count = this.items.reduce((s, p) => s + p.qty, 0);
    const badge = document.getElementById("cart-count");
    if (badge) badge.textContent = count;
  }
};

