  // ===================== Données depuis Django =====================
  const LOCATIONS = [
    {% for p in points %}
      {
        id: {{ p.id }},
        name: "{{ p.name|escapejs }}",
        addr: "{{ p.address|default_if_none:''|escapejs }}{% if p.city %}, {{ p.city|escapejs }}{% endif %}",
        phone: "{{ p.phone|default_if_none:''|escapejs }}",
        hours: "{{ p.opening_hours|default_if_none:''|escapejs }}",
        lat: {{ p.latitude|default:"null" }},
        lng: {{ p.longitude|default:"null" }},
        url: "{% url 'locations:detail' p.id %}"
      },
    {% endfor %}
  ].filter(p => p.lat !== null && p.lng !== null);

  let map, markers = [], bounds;
  let userMarker, userCircle;

  window.addEventListener('DOMContentLoaded', () => {
    initMap();
    renderList(LOCATIONS);
    bindSearch();

    const btnGeo = document.getElementById('btn-geoloc');
    const btnFit = document.getElementById('btn-fit');

    if (btnGeo) btnGeo.addEventListener('click', geoloc);
    if (btnFit) btnFit.addEventListener('click', fitAll);

    if (LOCATIONS.length) fitAll();

    // 🔑 CORRECTION MAJEURE : forcer Leaflet à recalculer la taille
    setTimeout(() => {
      if (map) map.invalidateSize();
    }, 300);
  });

  function initMap(){
    map = L.map('map', { zoomControl:true }).setView([-4.35, 15.31], 12);

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 20,
      attribution: '&copy; OpenStreetMap'
    }).addTo(map);

    bounds = L.latLngBounds();

    LOCATIONS.forEach(p => {
      const m = L.marker([p.lat, p.lng]).addTo(map);
      markers.push({ id: p.id, marker: m });

      const addr = p.addr?.trim() || "Adresse non renseignée";
      const hoursHtml = p.hours?.trim()
        ? `<span class="badge badge-open mt-1 d-inline-block">${p.hours}</span><br>`
        : "";
      const phoneHtml = p.phone?.trim()
        ? `<span><i class="bi bi-telephone"></i> ${p.phone}</span><br>`
        : "";

      const itin = `https://www.google.com/maps/dir/?api=1&destination=${encodeURIComponent(p.lat + ',' + p.lng)}`;

      m.bindPopup(`
        <div style="min-width:220px">
          <strong>${p.name}</strong><br>
          <small class="text-muted">${addr}</small><br>
          ${hoursHtml}
          ${phoneHtml}
          <a target="_blank" href="${itin}" class="link-dark">
            <i class="bi bi-sign-turn-right"></i> Itinéraire
          </a>
        </div>
      `);

      bounds.extend([p.lat, p.lng]);
    });
  }

  function fitAll(){
    if (bounds && bounds.isValid()) {
      map.fitBounds(bounds.pad(0.2));
    }
  }

  function focusOne(id){
    const p = LOCATIONS.find(x => x.id === id);
    const m = markers.find(x => x.id === id)?.marker;
    if (!p || !m) return;

    map.setView([p.lat, p.lng], 15);
    m.openPopup();
  }

  function renderList(data){
    const list = document.getElementById('list');
    if (!list) return;

    list.innerHTML = '';

    if (!data.length){
      list.innerHTML = `<div class="text-muted">Aucun point trouvé.</div>`;
      return;
    }

    data.forEach(p => {
      const addr = p.addr?.trim() || 'Adresse non renseignée';

      const item = document.createElement('div');
      item.className = 'loc-card';

      item.innerHTML = `
        <div class="d-flex align-items-start justify-content-between gap-2">
          <div>
            <div class="fw-semibold">${p.name}</div>
            <div class="text-muted small">${addr}</div>
            <div class="mt-1 d-flex flex-wrap gap-2">
              ${p.hours ? `<span class="badge badge-open">${p.hours}</span>` : ''}
              ${p.phone ? `<span class="small"><i class="bi bi-telephone"></i> ${p.phone}</span>` : ''}
            </div>
          </div>
          <div class="text-end">
            <a href="${p.url}" class="btn btn-sm btn-outline-dark">Fiche</a>
          </div>
        </div>
        <div class="mt-2 d-flex gap-2">
          <button class="btn btn-sm btn-outline-secondary" data-action="focus">
            Voir sur la carte
          </button>
          <a class="btn btn-sm btn-dark" target="_blank"
             href="https://www.google.com/maps/dir/?api=1&destination=${encodeURIComponent(p.lat+','+p.lng)}">
            <i class="bi bi-sign-turn-right"></i> Itinéraire
          </a>
        </div>
      `;

      item.querySelector('[data-action="focus"]')
        .addEventListener('click', () => focusOne(p.id));

      list.appendChild(item);
    });
  }

  function bindSearch(){
    const input = document.getElementById('search');
    if (!input) return;

    input.addEventListener('input', () => {
      const q = input.value.trim().toLowerCase();

      const filtered = !q ? LOCATIONS : LOCATIONS.filter(p =>
        (p.name||'').toLowerCase().includes(q) ||
        (p.addr||'').toLowerCase().includes(q) ||
        (p.phone||'').toLowerCase().includes(q) ||
        (p.hours||'').toLowerCase().includes(q)
      );

      renderList(filtered);

      markers.forEach(({id, marker}) => {
        filtered.some(p => p.id === id)
          ? marker.addTo(map)
          : map.removeLayer(marker);
      });

      bounds = L.latLngBounds();
      filtered.forEach(p => bounds.extend([p.lat, p.lng]));
      if (filtered.length) map.fitBounds(bounds.pad(0.2));
    });
  }

  function geoloc(){
    if (!navigator.geolocation){
      alert("La géolocalisation n'est pas supportée.");
      return;
    }

    navigator.geolocation.getCurrentPosition(pos => {
      const { latitude, longitude, accuracy } = pos.coords;

      if (userMarker) map.removeLayer(userMarker);
      if (userCircle) map.removeLayer(userCircle);

      userMarker = L.marker([latitude, longitude], { title:"Ma position" }).addTo(map);
      userCircle = L.circle([latitude, longitude], { radius: accuracy || 50 }).addTo(map);

      const all = [[latitude, longitude]];
      LOCATIONS.forEach(p => all.push([p.lat, p.lng]));
      map.fitBounds(L.latLngBounds(all).pad(0.2));
    }, () => {
      alert("Impossible de récupérer votre position.");
    }, {
      enableHighAccuracy:true,
      timeout:8000,
      maximumAge:0
    });
  }
