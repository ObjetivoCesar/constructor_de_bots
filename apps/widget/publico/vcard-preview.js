/* Componente independiente de vista previa estilo iOS Contacts (ALL · $0 · sin IA)
 * Uso: window.VCardPreview.create(ficha, { compact: true|false, onOpen: fn })
 * Cero innerHTML: todo texto se inserta con textContent (sin XSS).
 */
"use strict";
(() => {
  const SOCIALS = [
    ["instagram", "Instagram"],
    ["facebook", "Facebook"],
    ["tiktok", "TikTok"],
    ["linkedin", "LinkedIn"],
    ["youtube", "YouTube"],
    ["x", "X"],
  ];

  function el(tag, text, cls) {
    const node = document.createElement(tag);
    if (text != null) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  }

  function svgIcon(pathD) {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("viewBox", "0 0 24 24");
    const p = document.createElementNS(ns, "path");
    p.setAttribute("d", pathD);
    svg.append(p);
    return svg;
  }

  function normalize(ficha) {
    const f = ficha || {};
    const name = String(f.empresa || f.nombre || "").trim();
    const subtitle = [f.profesion, f.cargo, f.ciudad].filter(Boolean).join(" · ");
    const socials = SOCIALS.filter(([k]) => !!f[k]).map(([k, label]) => ({ key: k, label, value: f[k] }));
    const ready = !!(name && (f.telefono || f.correo || f.foto_url));
    return {
      ready,
      name: name || "Tu Contacto Digital",
      subtitle,
      photo: f.foto_url || "",
      telefono: f.telefono || "",
      correo: f.correo || "",
      direccion: f.direccion || "",
      web: f.web || "",
      google_business: f.google_business || "",
      menu_digital: f.menu_digital || "",
      bio: f.bio || "",
      productos_servicios: f.productos_servicios || "",
      etiquetas: f.etiquetas || "",
      socials,
    };
  }

  function avatarNode(data) {
    const wrap = el("div", null, "vc-ios-avatar");
    if (data.photo) {
      const img = document.createElement("img");
      img.src = data.photo;
      img.alt = "Foto o logo de contacto";
      wrap.append(img);
    } else {
      wrap.textContent = (data.name.trim()[0] || "A").toUpperCase();
    }
    return wrap;
  }

  function addRow(group, label, value, plain = false) {
    if (!value) return;
    const row = el("div", null, "vc-ios-row");
    row.append(el("span", label), el("strong", value, plain ? "plain" : null));
    group.append(row);
  }

  function create(ficha, opts = {}) {
    const data = normalize(ficha);
    const compact = !!opts.compact;
    if (compact) {
      const card = el("div", null, "vc-ios-compact");
      card.setAttribute("role", "button");
      card.setAttribute("tabindex", "0");
      card.setAttribute("aria-label", "Ver vista previa de tu Contacto Digital");
      const meta = el("div", null, "vc-ios-compact-meta");
      meta.append(
        el("div", data.name, "vc-ios-name"),
        el("div", [data.telefono, data.correo].filter(Boolean).join(" · ") || "Toca para ver tu tarjeta", "vc-ios-sub"),
      );
      card.append(avatarNode(data), meta, el("span", "Ver ›", "vc-ios-open"));
      const open = () => opts.onOpen && opts.onOpen();
      card.onclick = open;
      card.onkeydown = e => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          open();
        }
      };
      return card;
    }

    const card = el("div", null, "vc-ios");
    card.append(el("span", "Vista previa · estilo iPhone", "vc-ios-badge"));
    card.append(avatarNode(data));
    card.append(el("h3", data.name, "vc-ios-name"));
    if (data.subtitle) card.append(el("p", data.subtitle, "vc-ios-sub"));
    else card.append(el("p", "Contacto Digital · ActivaQR", "vc-ios-sub"));

    const actions = el("div", null, "vc-ios-actions");
    const defs = [
      ["Mensaje", "M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z", !!data.telefono],
      ["Llamar", "M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6A19.79 19.79 0 0 1 2.12 4.18 2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.12.86.34 1.7.65 2.5a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.58-1.22a2 2 0 0 1 2.11-.45c.8.31 1.64.53 2.5.65A2 2 0 0 1 22 16.92z", !!data.telefono],
      ["Correo", "M4 4h16a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2zm16 2-8 6-8-6", !!data.correo],
      ["Web", "M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm0 0c2.5 2.7 4 6.2 4 10s-1.5 7.3-4 10m0-20c-2.5 2.7-4 6.2-4 10s1.5 7.3 4 10M2 12h20", !!data.web],
    ];
    for (const [label, d, active] of defs) {
      const b = el("div", null, "vc-ios-act" + (active ? "" : " off"));
      b.append(svgIcon(d), el("span", label));
      actions.append(b);
    }
    card.append(actions);

    const g1 = el("div", null, "vc-ios-group");
    if (ficha.empresa) addRow(g1, "nombre", ficha.nombre, true);
    addRow(g1, "móvil · WhatsApp", data.telefono);
    addRow(g1, "correo · trabajo", data.correo);
    addRow(g1, "dirección", data.direccion, true);
    addRow(g1, "sitio web", data.web);
    if (g1.childElementCount) card.append(g1);

    const hasLinks = !!(data.google_business || data.menu_digital || data.socials.length);
    if (hasLinks) {
      const g2 = el("div", null, "vc-ios-group");
      addRow(g2, "Google Maps", data.google_business);
      addRow(g2, "Menú / Catálogo", data.menu_digital);
      if (data.socials.length) {
        const row = el("div", null, "vc-ios-row");
        row.append(el("span", "redes sociales"));
        const chips = el("div", null, "vc-ios-chips");
        for (const s of data.socials) chips.append(el("span", s.label + " · " + s.value, "vc-ios-chip"));
        row.append(chips);
        g2.append(row);
      }
      card.append(g2);
    }

    if (data.bio || data.productos_servicios || data.etiquetas) {
      const g3 = el("div", null, "vc-ios-group");
      addRow(g3, "acerca de", data.bio, true);
      addRow(g3, "productos y servicios", data.productos_servicios, true);
      if (data.etiquetas) {
        const row = el("div", null, "vc-ios-row");
        row.append(el("span", "etiquetas de búsqueda"), el("div", data.etiquetas, "vc-ios-tags"));
        g3.append(row);
      }
      card.append(g3);
    }

    card.append(el("p", "Vista previa. Si algo está mal, dime qué dato quieres cambiar en el chat.", "vc-ios-note"));
    if (opts.onEdit) {
      const edit = el("button", "Corregir un dato", "vc-ios-cta");
      edit.type = "button";
      edit.onclick = opts.onEdit;
      card.append(edit);
    }
    return card;
  }

  window.VCardPreview = { create, normalize };
})();
