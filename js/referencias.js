/* Geoportal RMP – aba "Referências"
   Para incluir uma referência, copie um bloco { ... } do grupo certo e troque os campos.
   - ref:  a referência no formato ABNT (use <b>…</b> para o destaque do título)
   - link: endereço do texto completo ou da página do trabalho (opcional)
   - recorte: "AUP" (Aglomeração Urbana de Piracicaba) ou "RMP" (Região Metropolitana de Piracicaba)
   Dentro de cada grupo, a lista é ordenada automaticamente por ordem alfabética. */
const REFERENCIAS = [
  {
    grupo: "Artigos em periódicos",
    itens: [
      { recorte: "AUP", ano: 2020,
        ref: "ALVES, J. D. G.; D'ANTONA, Á. O. Dispersão e fragmentação urbana: uma análise espacial com base na distribuição da população. <b>Revista Brasileira de Cartografia</b>, v. 72, n. 1, p. 126-141, 2020. DOI: 10.14393/rbcv72n1-49504.",
        link: "https://doi.org/10.14393/rbcv72n1-49504" },
      { recorte: "RMP", ano: 2025,
        ref: "ALVES, J. D. G.; D'ANTONA, Á. O. Dispersão, fragmentação e segregação urbana na Região Metropolitana de Piracicaba (RMP). <b>Geografia</b>, Rio Claro, v. 50, n. 1, p. 667-692, 2025. DOI: 10.5016/geografia.v50i1.18834.",
        link: "https://doi.org/10.5016/geografia.v50i1.18834" },
      { recorte: "RMP", ano: 2025,
        ref: "MARIA, I. M.; GONÇALVES JUNIOR, O.; TOLEDO, R. A. Os desafios de administrar os recursos hídricos da Bacia PCJ na Região Metropolitana de Piracicaba. <b>REDD – Revista Espaço de Diálogo e Desconexão</b>, Araraquara, v. 17, n. 2, p. 124-139, 2025. DOI: 10.32760/1984-1736/REDD/2025.v17i2.19754.",
        link: "https://doi.org/10.32760/1984-1736/REDD/2025.v17i2.19754" },
      { recorte: "RMP", ano: 2026,
        ref: "PANCHER, A. M.; GOMES, C. B.; COSTOLA, G. A. Elaboração de propostas para o uso e ocupação das terras da Região Metropolitana de Piracicaba mediada pelo Geodesign. <b>Revista Continentes</b>, n. 28, 2026. DOI: 10.51308/continentes.v1i28.553.",
        link: "https://doi.org/10.51308/continentes.v1i28.553" },
    ],
  },
  {
    grupo: "Trabalhos em eventos",
    itens: [
      { recorte: "RMP", ano: 2023,
        ref: "FELTRE, C.; TERCI, E. T. Sinergias e desigualdades dos municípios da Região Metropolitana de Piracicaba. In: ENCONTRO NACIONAL DA ANPUR, 20., 2023, Belém. <b>Anais</b> […]. Belém: ANPUR, 2023.",
        link: "https://anpur.org.br/wp-content/uploads/2023/05/st03-22.pdf" },
      { recorte: "RMP", ano: 2025,
        ref: "TERCI, E. T.; FELTRE, C. Impactos da reestruturação produtiva na configuração da Região Metropolitana de Piracicaba: desafios da gestão e planejamento. In: ENCONTRO NACIONAL DA ANPUR, 21., 2025. <b>Anais</b> […]. ANPUR, 2025.",
        link: "https://sites.usp.br/oes-rpm/impactos-da-reestruturacao-produtiva-na-configuracao-da-regiao-metropolitana-de-piracicaba-metropolizacao-do-espaco-planejamento-governanca-e-gestao/" },
    ],
  },
  {
    grupo: "Teses",
    itens: [
      { recorte: "RMP", ano: 2023,
        ref: "MARQUES, J. R. <b>A formação e configuração da região metropolitana de Piracicaba-SP</b>. 2023. Tese (Doutorado em Geografia) – Instituto de Geociências e Ciências Exatas, Universidade Estadual Paulista, Rio Claro, 2023.",
        link: "https://hdl.handle.net/11449/253046" },
    ],
  },
  {
    grupo: "Dissertações",
    itens: [
      { recorte: "AUP", ano: 2019,
        ref: "ALVES, J. D. G. <b>Mobilidade espacial da população e urbanização dispersa</b>: regionalização do cotidiano na aglomeração urbana de Piracicaba - SP. 2019. Dissertação (Mestrado em Ciências Humanas e Sociais Aplicadas) – Faculdade de Ciências Aplicadas, Universidade Estadual de Campinas, Limeira, 2019.",
        link: "https://hdl.handle.net/20.500.12733/1636494" },
      { recorte: "RMP", ano: 2024,
        ref: "GREGO, R. B. <b>Configuração socioeconômica e urbanização na Região Metropolitana de Piracicaba</b>: reescalonamento urbano no desenvolvimento de uma metrópole emergente. 2024. Dissertação (Mestrado) – Universidade Estadual de Campinas, 2024.",
        link: "https://hdl.handle.net/20.500.12733/26568" },
      { recorte: "RMP", ano: 2024,
        ref: "MARCONI, M. S. <b>O desenvolvimento rural na região metropolitana de Piracicaba-SP</b>: diferenciação espacial de processos sociais, econômicos e ambientais. 2024. Dissertação (Mestrado) – Universidade Estadual Paulista, 2024.",
        link: "https://hdl.handle.net/11449/256703" },
      { recorte: "RMP", ano: 2025,
        ref: "RIBEIRO, B. S. <b>Estimativa da pegada hídrica cinza urbana da região metropolitana de Piracicaba-SP</b>. 2025. Dissertação (Mestrado em Geografia) – Instituto de Geociências e Ciências Exatas, Universidade Estadual Paulista, Rio Claro, 2025.",
        link: "https://hdl.handle.net/11449/311425" },
      { recorte: "RMP", ano: 2025,
        ref: "RUSIGNELLI, L. F. <b>Planejamento territorial regional</b>: desafios e perspectivas a partir do estudo de caso da região metropolitana de Piracicaba. 2025. Dissertação (Mestrado) – Universidade Estadual de Campinas, 2025.",
        link: "https://hdl.handle.net/20.500.12733/41227" },
      { recorte: "RMP", ano: 2025,
        ref: "SILVANO, F. L. <b>Análise do Índice de Efetividade das Gestões Municipais</b>: uma abordagem para avaliação e aprimoramento da administração pública da Região Metropolitana de Piracicaba. 2025. Dissertação (Mestrado) – Universidade Estadual de Campinas, 2025.",
        link: "https://hdl.handle.net/20.500.12733/41297" },
      { recorte: "AUP", ano: 2018,
        ref: "SILVEIRA, M. S. <b>Qualidade dos alimentos e sua construção social</b>: o sistema de inspeção municipal e as feiras dos produtores na aglomeração urbana de Piracicaba. 2018. Dissertação (Mestrado) – Universidade de São Paulo, 2018.",
        link: "https://bdtd.ibict.br/vufind/Record/USP_bc85f437cd2b8ae21c46599258ad0411" },
    ],
  },
  {
    grupo: "Legislação",
    itens: [
      { recorte: "AUP", ano: 2012,
        ref: "SÃO PAULO (Estado). <b>Lei Complementar nº 1.178, de 26 de junho de 2012</b>. Cria a Aglomeração Urbana de Piracicaba – AU-Piracicaba, e dá providências correlatas. São Paulo: Assembleia Legislativa, 2012.",
        link: "https://www.al.sp.gov.br/repositorio/legislacao/lei.complementar/2012/lei.complementar-1178-26.06.2012.html" },
      { recorte: "RMP", ano: 2021,
        ref: "SÃO PAULO (Estado). <b>Lei Complementar nº 1.360, de 24 de agosto de 2021</b>. Cria a Região Metropolitana de Piracicaba. São Paulo: Assembleia Legislativa, 2021.",
        link: "https://www.al.sp.gov.br/repositorio/legislacao/lei.complementar/2021/lei.complementar-1360-24.08.2021.html" },
    ],
  },
];

(function () {
  const $ = id => document.getElementById(id);
  const semTags = s => s.replace(/<[^>]+>/g, "");
  const norm = s => semTags(s).normalize("NFD").replace(/[̀-ͯ'’]/g, "").toLowerCase();
  let filtroRecorte = "";

  function monta() {
    const busca = norm($("ref-busca").value || "");
    let total = 0;
    const html = REFERENCIAS.map(g => {
      const itens = g.itens
        .filter(i => (!filtroRecorte || i.recorte === filtroRecorte) && (!busca || norm(i.ref).includes(busca)))
        .sort((a, b) => norm(a.ref).localeCompare(norm(b.ref), "pt-BR"));
      total += itens.length;
      if (!itens.length) return "";
      return `<section class="caixa ref-grupo"><h3>${g.grupo} <span class="ref-n">${itens.length}</span></h3><ol class="ref-lista">` +
        itens.map(i => `<li><span class="ref-tag ref-${i.recorte.toLowerCase()}" title="${i.recorte === "AUP" ? "Aglomeração Urbana de Piracicaba" : "Região Metropolitana de Piracicaba"}">${i.recorte}</span>` +
          `<p>${i.ref}${i.link ? ` <a href="${i.link}" target="_blank" rel="noopener">Acessar ↗</a>` : ""}</p></li>`).join("") +
        `</ol></section>`;
    }).join("");
    $("lista-referencias").innerHTML = html || `<p class="nota">Nenhuma referência encontrada.</p>`;
    $("ref-total").textContent = total;
  }

  $("ref-busca").addEventListener("input", monta);
  document.querySelectorAll("#ref-filtro button").forEach(b => b.addEventListener("click", () => {
    filtroRecorte = b.dataset.recorte;
    document.querySelectorAll("#ref-filtro button").forEach(x => x.classList.toggle("ativo", x === b));
    monta();
  }));
  monta();
})();
