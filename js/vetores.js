/* Geoportal RMP – camadas vetoriais genéricas (CONFIG.vetores) e resumo dos temas novos no perfil do município.
   Cada feição traz "classe" e "cor". Polígonos não capturam o clique: a consulta por clique do mapa
   (app.js → GEO.consultaExtra) testa se o ponto está dentro deles. Pontos têm popup próprio. */
(function () {
  const $ = id => document.getElementById(id);
  const fmt = (v, c = 0) => v == null || v === "" || isNaN(v) ? "–" :
    Number(v).toLocaleString("pt-BR", { minimumFractionDigits: c, maximumFractionDigits: c });
  const esc = s => String(s == null ? "" : s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const TEMAS = { sociedade: "corpo-sociedade", riscos: "corpo-riscos", recursos: "corpo-recursos" };
  const camadas = {};   // id -> { cfg, dados, layer, on, opac, filtro }
  let resumo = null;

  // ---------- Painel: blocos gerados a partir da configuração ----------
  function montaPainel() {
    const blocos = {};
    CONFIG.vetores.forEach(c => {
      const k = c.tema + "|" + c.bloco;
      if (!blocos[k]) {
        const corpo = $(TEMAS[c.tema]); if (!corpo) return;
        const d = document.createElement("details"); d.className = "bloco";
        d.innerHTML = `<summary>${esc(c.bloco)}</summary>`;
        corpo.appendChild(d); blocos[k] = d;
      }
      const d = blocos[k], div = document.createElement("div"); div.className = "vet";
      div.innerHTML = `
        <label class="chk"><input type="checkbox" id="vet-${c.id}"><span>${esc(c.nome)}</span></label>
        ${c.filtro ? `<select id="vet-f-${c.id}" class="vet-filtro" aria-label="${esc(c.filtro.rotulo)}" disabled></select>` : ""}
        ${c.tipo === "pol" ? `<label class="rotulo" for="vet-o-${c.id}">Opacidade <span id="vet-ov-${c.id}">${Math.round(c.opac * 100)}%</span></label>
          <input type="range" id="vet-o-${c.id}" min="0" max="100" value="${Math.round(c.opac * 100)}">` : ""}
        <div id="vet-leg-${c.id}" class="legenda vet-leg" hidden></div>
        <p class="nota">${c.nota ? esc(c.nota) + " " : ""}Fonte: ${esc(c.fonte)}.</p>`;
      d.appendChild(div);
      camadas[c.id] = { cfg: c, opac: c.opac || 0.7, on: false };
      $("vet-" + c.id).onchange = e => alterna(c.id, e.target.checked);
      if (c.tipo === "pol") $("vet-o-" + c.id).oninput = e => {
        const o = e.target.value / 100; camadas[c.id].opac = o; $("vet-ov-" + c.id).textContent = e.target.value + "%";
        if (camadas[c.id].layer) camadas[c.id].layer.setStyle(estilo(camadas[c.id]));
      };
    });
  }

  // ---------- Mapa ----------
  let mapa, rend = {};
  function preparaMapa() {
    mapa = GEO.mapa;
    [["vpol", 402], ["vlin", 425], ["vpto", 456]].forEach(([n, z]) => {
      mapa.createPane(n).style.zIndex = z;
      rend[n] = L.canvas({ pane: n, padding: 0.3 });
    });
  }
  const estilo = cam => f => {
    const c = cam.cfg, p = f.properties;
    if (c.tipo === "lin") return { color: p.cor || "#08519c", weight: c.peso || 1.5, opacity: 0.95, fill: false, dashArray: c.tracejado || null };
    return { fillColor: p.cor || "#888", fillOpacity: cam.opac, color: c.borda || "#ffffff", weight: c.borda ? 0.9 : 0.4, opacity: 0.8 };
  };
  const visivel = cam => f => !cam.filtro || String(f.properties[cam.cfg.filtro.campo]) === cam.filtro;

  function popupHtml(c, p) {
    const linhas = c.popup.filter(([k]) => p[k] != null && p[k] !== "").map(([k, r, casas]) =>
      `<tr><td>${esc(r)}</td><td>${k === "classe" ? `<span class="pt" style="background:${p.cor}"></span>` : ""}${casas != null ? fmt(p[k], casas) : esc(p[k])}</td></tr>`).join("");
    return `<b>${esc(c.titulo || c.nome)}</b><table>${linhas}</table>`;
  }

  function criaLayer(cam) {
    const c = cam.cfg;
    if (c.tipo === "pto") {
      cam.layer = L.geoJSON(cam.dados, {
        filter: visivel(cam),
        pointToLayer: (f, ll) => L.circleMarker(ll, { renderer: rend.vpto, radius: c.raio || 4, color: "#ffffff", weight: 1, fillColor: f.properties.cor, fillOpacity: 0.95 }),
        onEachFeature: (f, l) => {
          l.bindTooltip(esc(f.properties[c.popup[0][0]] || c.titulo), { direction: "top", offset: [0, -4] });
          l.on("click", e => { L.DomEvent.stop(e); L.popup({ maxWidth: 300 }).setLatLng(e.latlng).setContent(`<div class="popup">${popupHtml(c, f.properties)}</div>`).openOn(mapa); });
        },
      });
    } else {
      cam.layer = L.geoJSON(cam.dados, { renderer: rend[c.tipo === "lin" ? "vlin" : "vpol"], style: estilo(cam), interactive: false, filter: visivel(cam) });
    }
  }

  async function alterna(id, ligado) {
    const cam = camadas[id];
    cam.on = ligado;
    if (ligado && !cam.dados) {
      $("vet-leg-" + id).hidden = false; $("vet-leg-" + id).innerHTML = `<div class="nota">Carregando…</div>`;
      try {
        const r = await fetch(CONFIG.BASE_DADOS + cam.cfg.arquivo); if (!r.ok) throw new Error(r.status);
        cam.dados = await r.json();
      } catch (e) { $("vet-leg-" + id).innerHTML = `<div class="aviso">Camada indisponível.</div>`; cam.on = false; $("vet-" + id).checked = false; return; }
      if (cam.cfg.filtro) {
        const f = cam.cfg.filtro, vals = [...new Set(cam.dados.features.map(x => String(x.properties[f.campo])))].sort().reverse();
        const sel = $("vet-f-" + id);
        sel.innerHTML = vals.map(v => `<option value="${v}">${esc(f.rotulo)} ${esc(v)}</option>`).join("") + `<option value="">Todos os anos</option>`;
        cam.filtro = vals.includes(f.inicial) ? f.inicial : vals[0]; sel.value = cam.filtro; sel.disabled = false;
        sel.onchange = e => { cam.filtro = e.target.value || null; recria(cam); };
      }
      criaLayer(cam);
    }
    if (!cam.layer) return;
    $("vet-leg-" + id).hidden = !ligado;
    ligado ? cam.layer.addTo(mapa) : mapa.removeLayer(cam.layer);
    if (ligado) legenda(cam);
  }
  function recria(cam) {
    const tinha = mapa.hasLayer(cam.layer); if (tinha) mapa.removeLayer(cam.layer);
    criaLayer(cam); if (tinha) cam.layer.addTo(mapa); legenda(cam);
  }

  // ---------- Legenda: classes presentes, com contagem (pontos) ou área (polígonos) ----------
  function classes(cam) {
    const c = cam.cfg, mun = GEO.estado.municipio, out = {};
    cam.dados.features.forEach(f => {
      const p = f.properties;
      if (cam.filtro && String(p[c.filtro.campo]) !== cam.filtro) return;
      const k = p.classe || c.nome;
      const o = out[k] = out[k] || { cor: p.cor, n: 0, area: 0, nMun: 0 };
      o.n++; o.area += +p.area_km2 || 0;
      if (mun && p.CD_MUN === mun) o.nMun++;
    });
    let lista = Object.entries(out);
    if (c.ordem) lista.sort((a, b) => (c.ordem.indexOf(a[0]) + 1 || 99) - (c.ordem.indexOf(b[0]) + 1 || 99));
    else if (c.id === "geologia" || c.id === "ipvs") lista.sort((a, b) => a[0].localeCompare(b[0], "pt-BR", { numeric: true }));
    else lista.sort((a, b) => (b[1].area || b[1].n) - (a[1].area || a[1].n));
    return lista;
  }
  function legenda(cam) {
    const c = cam.cfg, el = $("vet-leg-" + c.id); if (!cam.dados) return;
    const lista = classes(cam), mun = GEO.estado.municipio, temMun = cam.dados.features.some(f => f.properties.CD_MUN);
    const nomeMun = mun ? $("sel-mun").selectedOptions[0].text : "";
    let cab = "", val;
    if (c.tipo === "pto") {
      const tot = lista.reduce((s, [, o]) => s + o.n, 0), totM = lista.reduce((s, [, o]) => s + o.nMun, 0);
      cab = mun && temMun ? `${fmt(totM)} em ${esc(nomeMun)} · ${fmt(tot)} na RMP` : `${fmt(tot)} na RMP`;
      val = o => fmt(mun && temMun ? o.nMun : o.n);
    } else if (c.tipo === "lin") {
      cab = ""; val = () => "";
    } else {
      const usaArea = lista.some(([, o]) => o.area > 0) && !["iprs"].includes(c.id);
      cab = usaArea ? "km² na RMP" + (c.id === "ucs" ? " (área recortada)" : "") : (mun && temMun ? `nº em ${esc(nomeMun)}` : "nº de polígonos");
      val = o => usaArea ? fmt(o.area, o.area < 10 ? 2 : 0) : fmt(mun && temMun ? o.nMun : o.n);
      if (c.id === "iprs") { cab = ""; val = o => fmt(o.n) + " mun."; }
    }
    const sw = o => c.tipo === "pto" ? `<span class="pto" style="background:${o.cor}"></span>`
      : c.tipo === "lin" ? `<span class="linha" style="border-top:${Math.max(c.peso || 1.5, 1.5)}px ${c.tracejado ? "dashed" : "solid"} ${o.cor}"></span>`
      : `<span class="cor" style="background:${o.cor}"></span>`;
    el.innerHTML = (cab ? `<div class="nota" style="margin-bottom:4px">${cab}</div>` : "") +
      lista.map(([k, o]) => `<div class="item">${sw(o)}<span class="vet-rot">${esc(k)}</span><small class="cod">${val(o)}</small></div>`).join("");
  }

  // ---------- Consulta por clique (polígonos) ----------
  function dentroAnel(x, y, anel) {
    let d = false;
    for (let i = 0, j = anel.length - 1; i < anel.length; j = i++) {
      const [xi, yi] = anel[i], [xj, yj] = anel[j];
      if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) d = !d;
    }
    return d;
  }
  const dentroPol = (x, y, pol) => dentroAnel(x, y, pol[0]) && !pol.slice(1).some(b => dentroAnel(x, y, b));
  function contem(geom, x, y) {
    if (!geom) return false;
    if (geom.type === "Polygon") return dentroPol(x, y, geom.coordinates);
    if (geom.type === "MultiPolygon") return geom.coordinates.some(p => dentroPol(x, y, p));
    return false;
  }
  function consulta(latlng) {
    const x = latlng.lng, y = latlng.lat, partes = [];
    Object.values(camadas).forEach(cam => {
      if (!cam.on || !cam.dados || cam.cfg.tipo === "pto" || !mapa.hasLayer(cam.layer)) return;
      const f = cam.dados.features.find(f => visivel(cam)(f) && contem(f.geometry, x, y));
      if (f) partes.push(popupHtml(cam.cfg, f.properties));
    });
    return partes.length ? `<div class="vet-pop">${partes.join("<hr>")}</div>` : "";
  }

  // ---------- "Monte seu mapa": camadas ligadas ----------
  function ativas() {
    return Object.values(camadas).filter(c => c.on && c.layer && mapa.hasLayer(c.layer)).map(cam => {
      const c = cam.cfg;
      const itens = classes(cam).map(([k, o]) => c.tipo === "pto" ? { ponto: o.cor, rotulo: k }
        : c.tipo === "lin" ? { linha: o.cor, larg: c.peso || 1.5, rotulo: c.nome } : { cor: o.cor, rotulo: k });
      return { id: "vet-" + c.id, titulo: c.nome + (cam.filtro ? ` – ${cam.filtro}` : ""), fonte: c.fonte, itens };
    });
  }

  // ---------- Perfil do município: resumo dos temas novos ----------
  function perfil() {
    const el = $("info-mun-extra"); if (!el || !resumo) return;
    const cd = GEO.estado.municipio, d = cd ? resumo.municipios[cd] : resumo.RMP; if (!d) { el.innerHTML = ""; return; }
    const c = d.censo || {}, f = d.focos || {}, ult = Object.keys(f).sort().pop();
    const lin = (r, v) => `<tr><td>${r}</td><td>${v}</td></tr>`;
    el.innerHTML = `<div class="sub-tit">Sociedade (Censo 2022)</div><table>
      ${lin("Rendimento médio do responsável", "R$ " + fmt(c.renda_media))}
      ${lin("Taxa de alfabetização (15+)", fmt(c.tx_alfab, 1) + "%")}
      ${lin("Idosos (60+)", fmt(c.pct_60mais, 1) + "%")}
      ${lin("População preta e parda", fmt(c.pct_pretos_pardos, 1) + "%")}
      ${lin("Domicílios na rede de água", fmt(c.pct_agua_rede, 1) + "%")}
      ${lin("Domicílios na rede de esgoto", fmt(c.pct_esgoto_rede, 1) + "%")}
      ${lin("Domicílios com lixo coletado", fmt(c.pct_lixo_coletado, 1) + "%")}
      ${cd ? lin("IPRS 2018", esc(d.iprs || "–")) : ""}
      ${lin("Favelas e comunidades urbanas", d.favelas ? `${fmt(d.favelas)} (${fmt(d.pop_favelas)} moradores)` : "nenhuma")}
      </table><div class="sub-tit">Ambiente e riscos</div><table>
      ${lin("Setores de risco geológico", fmt(d.setores_risco))}
      ${lin("Áreas contaminadas (Cetesb)", fmt(d.areas_contaminadas))}
      ${ult ? lin(`Focos de queimada em ${ult}`, fmt(f[ult] || 0)) : ""}
      ${lin("Processos minerários (ANM)", fmt(d.processos_minerarios))}
      ${lin("Poços no SIAGAS", fmt(d.pocos))}</table>`;
  }

  // ---------- Início ----------
  function inicia() {
    preparaMapa(); montaPainel();
    GEO.consultaExtra = (GEO.consultaExtra || []).concat(consulta);
    GEO.camadasExtra = ativas;
    fetch(CONFIG.BASE_DADOS + CONFIG.arquivos.novos_temas).then(r => r.ok ? r.json() : null).then(j => { resumo = j; perfil(); }).catch(() => {});
    document.addEventListener("municipio", () => {
      perfil();
      Object.values(camadas).forEach(c => { if (c.on && c.dados) legenda(c); });
    });
  }
  if (window.GEO && GEO.mapa) inicia(); else document.addEventListener("DOMContentLoaded", inicia);
})();
