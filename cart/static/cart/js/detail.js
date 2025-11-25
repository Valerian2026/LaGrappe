
    const CATALOG = {
  "pizza-royale":  { name:"Pizza Royale",  price:15 },
  "burger-maison": { name:"Burger Maison", price:10 },
  "poulet-braise": { name:"Poulet Braisé", price:12 },
  "salade-fraicheur": { name:"Salade Fraîcheur", price:7 }
};

const PROMOS = {
  // si tu as des promos, mets le prix remisé ici (facultatif)
   "pizza-royale": 15,
   "burger-maison": 10,
};
    const KEY = 'lagrappe_cart';
    const fmt = new Intl.NumberFormat('fr-FR', { style:'currency', currency:'USD', maximumFractionDigits:0 });

function effectivePrice(id){
  if (id in PROMOS) return Number(PROMOS[id]);
  return Number(CATALOG[id]?.price ?? 0);
}

function loadCart(){
  try{
    const raw = JSON.parse(localStorage.getItem(KEY)) || {};
    for(const [id, v] of Object.entries(raw)){
      const name  = CATALOG[id]?.name ?? id;
      const price = effectivePrice(id); // ✅ prix réel (promo si dispo)
      if(typeof v === 'number'){
        raw[id] = { name, price, qty: v };
      } else {
        raw[id] = { 
          name,
          price,                       // ✅ écrase 0 par le vrai prix
          qty: Number(v.qty||0)
        };
      }
    }
    return raw;
  }catch{ return {}; }
}

    function saveCart(cart){ localStorage.setItem(KEY, JSON.stringify(cart)); updateCartBadge(cart); }
    function updateCartBadge(cart){
      const count = Object.values(cart).reduce((a,b)=> a + Number(b.qty||0), 0);
      const badge = document.getElementById('cart-count');
      if (badge) badge.textContent = count;
    }

    function cartItemsArray(cart){
      return Object.entries(cart).map(([id, it]) => ({
        id, name: it.name || id, price: Number(it.price||0), qty: Number(it.qty||0),
        line: Number(it.price||0) * Number(it.qty||0),
      })).filter(x => x.qty > 0);
    }

    function rowTemplate(item){
      return `
        <tr>
          <td>${item.name}</td>
          <td class="text-center">${fmt.format(item.price)}</td>
          <td class="text-center">
            <div class="btn-group" role="group">
              <button class="btn btn-outline-secondary qty-btn" data-dec="${item.id}">−</button>
              <button class="btn btn-outline-secondary disabled qty-btn">${item.qty}</button>
              <button class="btn btn-outline-secondary qty-btn" data-inc="${item.id}">+</button>
            </div>
          </td>
          <td class="text-end"><strong>${fmt.format(item.line)}</strong></td>
          <td class="text-end">
            <button class="btn btn-outline-danger btn-sm" data-del="${item.id}" title="Supprimer"><i class="bi bi-trash3"></i></button>
          </td>
        </tr>`;
    }

    function renderCart(){
      const tbody = document.getElementById('cart-table-body');
      const totalEl = document.getElementById('cart-total');
      const cart = loadCart();
      const items = cartItemsArray(cart);

      tbody.innerHTML = '';
      let total = 0;

      if(items.length===0){
        tbody.innerHTML = `<tr><td colspan="5" class="text-center text-muted">Votre panier est vide.</td></tr>`;
      }else{
        items.forEach(it=>{
          total += it.line;
          tbody.insertAdjacentHTML('beforeend', rowTemplate(it));
        });
      }
      if(totalEl) totalEl.textContent = fmt.format(total);
      updateCartBadge(cart);
    }

    function incItem(id){
      const cart = loadCart();
      if(!cart[id]) return;
      cart[id].qty += 1;
      saveCart(cart); renderCart();
    }
    function decItem(id){
      const cart = loadCart();
      if(!cart[id]) return;
      cart[id].qty -= 1;
      if(cart[id].qty <= 0) delete cart[id];
      saveCart(cart); renderCart();
    }
    function delItem(id){
      const cart = loadCart();
      delete cart[id];
      saveCart(cart); renderCart();
    }
    function clearCart(){
      localStorage.setItem(KEY, JSON.stringify({}));
      renderCart();
    }

    document.addEventListener('click', (e)=>{
      const inc = e.target.closest('[data-inc]');
      const dec = e.target.closest('[data-dec]');
      const del = e.target.closest('[data-del]');
      if(inc) incItem(inc.getAttribute('data-inc'));
      if(dec) decItem(dec.getAttribute('data-dec'));
      if(del) delItem(del.getAttribute('data-del'));
    });

    document.getElementById('clear-btn').addEventListener('click', clearCart);

    // Synchro serveur (facultatif) avant ouverture modale
    function getCookie(name){
      const m = document.cookie.match('(^|;)\\s*'+name+'\\s*=\\s*([^;]+)');
      return m ? m.pop() : '';
    }
    document.getElementById('checkout-btn').addEventListener('click', async (e)=>{
      const cart = loadCart();
      if(Object.keys(cart).length === 0){
        e.preventDefault();
        alert('Votre panier est vide.');
        return;
      }
      try{
        await fetch("{% url 'cart:sync' %}", {
          method: "POST",
          headers: { "Content-Type": "application/json", "X-CSRFToken": getCookie("csrftoken") },
          body: JSON.stringify({ items: cart })
        });
      }catch(err){ console.warn(err); }
    });

    // Affiche le total dans la modale à l’ouverture
    document.getElementById('flexpayModal')?.addEventListener('show.bs.modal', () => {
      const totalText = document.getElementById('cart-total')?.textContent || '0';
      document.getElementById('fp-total-preview').textContent = totalText;
    });

    // Soumission POST vers /paiements/flexpay/book/
    document.getElementById('fp-submit').addEventListener('click', (e)=>{
      e.preventDefault();
      const totalEl = document.getElementById('cart-total');
      const rawTotal = (totalEl?.textContent || '0').replace(/[^\d.,]/g,'').replace(',', '.');
      const amount = rawTotal || '0';
      const msisdn  = document.getElementById('fp-msisdn').value.trim();
      const deposit = document.getElementById('fp-deposit').value || '0';
      const days    = document.getElementById('fp-days').value || '45';
      if(!msisdn){ alert("Veuillez saisir un numéro Mobile Money."); return; }
      document.getElementById('fp-amount').value         = amount;
      document.getElementById('fp-msisdn-hidden').value  = msisdn;
      document.getElementById('fp-deposit-hidden').value = deposit;
      document.getElementById('fp-days-hidden').value    = days;
      document.getElementById('flexpay-form').submit(); // POST avec CSRF
    });
    document.addEventListener('DOMContentLoaded', renderCart);
