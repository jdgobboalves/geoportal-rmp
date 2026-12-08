"""
Prepara as camadas dos temas novos a partir de dados_brutos/novos (ver baixar_temas_novos.py).

Cada camada vetorial sai em WGS84 com as propriedades "classe" e "cor" (usadas pelo mapa e pela legenda)
e com CD_MUN/NM_MUN quando a feição cai num município da RMP.

Saídas:
  dados/sociedade/  ipvs2010.geojson, iprs2018.geojson, favelas2022.geojson
  dados/riscos/     ucs.geojson, areas_contaminadas.geojson, risco_geologico.geojson, focos_queimada.geojson
  dados/recursos/   pedologia.geojson, geologia.geojson, mineracao.geojson, ugrhi.geojson, subbacias.geojson,
                    balanco_hidrico.geojson, pocos_siagas.geojson
  dados/setores_rmp.geojson   (+ variáveis do Censo 2022: idade, cor/raça, alfabetização, renda, saneamento)
  dados/municipios_rmp.geojson (+ as mesmas variáveis agregadas por município)
  dados/novos_temas.json       (resumo por município para o painel)
"""
from pathlib import Path
import json, zipfile, struct, warnings, re
import numpy as np
import pandas as pd
import geopandas as gpd
import pyogrio

warnings.filterwarnings("ignore")
RAIZ = Path(__file__).resolve().parent.parent
BR = RAIZ / "dados_brutos" / "novos"
DADOS = RAIZ / "dados"
for d in ["sociedade", "riscos", "recursos"]:
    (DADOS / d).mkdir(exist_ok=True)

mun = gpd.read_file(DADOS / "municipios_rmp.geojson")
CODS = set(mun.CD_MUN)
NOME = dict(zip(mun.CD_MUN, mun.NM_MUN))
rmp = mun.union_all()
mun_m = mun[["CD_MUN", "NM_MUN", "geometry"]]
UTM = "EPSG:31983"


def le(arq):
    g = gpd.read_file(BR / arq)
    return g.set_crs(4326, allow_override=True) if g.crs is None else g.to_crs(4326)


def recorta(g, simpl=0.0):
    g = g[g.intersects(rmp)].copy()
    g["geometry"] = g.intersection(rmp)
    g = g[~g.is_empty & g.geom_type.isin(["Polygon", "MultiPolygon"])]
    if simpl:
        g["geometry"] = g.simplify(simpl, preserve_topology=True)
    g["area_km2"] = (g.to_crs(UTM).area / 1e6).round(3)
    return g


def com_municipio(g):
    """Ponto -> município da RMP (descarta o que cai fora)."""
    j = gpd.sjoin(g, mun_m, predicate="within", how="inner").drop(columns="index_right")
    return j


def municipio_maior(g):
    """Polígono -> município com maior sobreposição (CD_MUN/NM_MUN)."""
    g = g.reset_index(drop=True)
    inter = gpd.overlay(g[["geometry"]].assign(_i=range(len(g))), mun_m, how="intersection", keep_geom_type=True)
    inter["_a"] = inter.to_crs(UTM).area
    top = inter.sort_values("_a").groupby("_i").last()
    g["CD_MUN"] = g.index.map(top["CD_MUN"]); g["NM_MUN"] = g.index.map(top["NM_MUN"])
    return g


def grava(g, arq, campos):
    g = g[[c for c in campos if c in g.columns] + ["geometry"]].copy()
    for c in g.columns:
        if c != "geometry" and g[c].dtype == object:
            g[c] = g[c].fillna("").astype(str).str.strip().replace({"nan": "", "None": ""})
    dest = DADOS / arq
    if dest.exists(): dest.unlink()
    pyogrio.write_dataframe(g, dest, driver="GeoJSON", layer_options={"COORDINATE_PRECISION": 5, "RFC7946": "YES"})
    print(f"{arq}: {len(g)} feições, {dest.stat().st_size // 1024} KB")


PALETA = ["#1b9e77", "#d95f02", "#7570b3", "#e7298a", "#66a61e", "#e6ab02", "#a6761d", "#1f78b4",
          "#b2df8a", "#fb9a99", "#fdbf6f", "#cab2d6", "#8dd3c7", "#bebada", "#80b1d3", "#fccde5", "#bc80bd", "#ccebc5"]


def cores_auto(classes, fixas=None):
    fixas = fixas or {}
    out, i = {}, 0
    for c in classes:
        if c in fixas: out[c] = fixas[c]
        else: out[c] = PALETA[i % len(PALETA)]; i += 1
    return out


# ======================================================================
# SOCIEDADE
# ======================================================================
# IPVS 2010 (Seade) – setores censitários de 2010
ipvs = le("dg_ipvs2010.json")
ipvs = ipvs[ipvs.Cod_mun.astype(str).isin(CODS)].copy()
ipvs["Grupo"] = pd.to_numeric(ipvs.Grupo, errors="coerce")
NOMES_IPVS = {1: "1 – Baixíssima vulnerabilidade", 2: "2 – Vulnerabilidade muito baixa", 3: "3 – Vulnerabilidade baixa",
              4: "4 – Vulnerabilidade média (urbanos)", 5: "5 – Vulnerabilidade alta (urbanos)",
              6: "6 – Vulnerabilidade muito alta (aglomerados subnormais)", 7: "7 – Vulnerabilidade alta (rurais)"}
CORES_IPVS = {1: "#1a9641", 2: "#a6d96a", 3: "#ffffbf", 4: "#fdae61", 5: "#f46d43", 6: "#a50026", 7: "#8c6bb1"}
ipvs = ipvs[ipvs.Grupo.isin(NOMES_IPVS)]
ipvs["classe"] = ipvs.Grupo.map(NOMES_IPVS); ipvs["cor"] = ipvs.Grupo.map(CORES_IPVS)
ipvs["CD_MUN"] = ipvs.Cod_mun.astype(str); ipvs["NM_MUN"] = ipvs.CD_MUN.map(NOME)
ipvs["setor_2010"] = ipvs.Cod_setor.astype(str)
ipvs["geometry"] = ipvs.simplify(0.00003, preserve_topology=True)
ipvs["area_km2"] = (ipvs.to_crs(UTM).area / 1e6).round(3)
grava(ipvs, "sociedade/ipvs2010.geojson", ["setor_2010", "CD_MUN", "NM_MUN", "classe", "cor", "area_km2"])

# IPRS 2018 (Seade) – grupos por município (geometria = malha municipal do geoportal)
iprs = le("dg_iprs2018.json")[["Codigo", "IPRS_Grupo"]]
iprs["CD_MUN"] = iprs.Codigo.astype(str)
NOMES_IPRS = {1: "Grupo 1 – Dinâmicos", 2: "Grupo 2 – Desiguais", 3: "Grupo 3 – Equitativos",
              4: "Grupo 4 – Em transição", 5: "Grupo 5 – Vulneráveis"}
CORES_IPRS = {1: "#1a9850", 2: "#fdae61", 3: "#91cf60", 4: "#fee08b", 5: "#d73027"}
g = mun_m.merge(iprs[["CD_MUN", "IPRS_Grupo"]], on="CD_MUN", how="left")
g["IPRS_Grupo"] = pd.to_numeric(g.IPRS_Grupo, errors="coerce")
g["classe"] = g.IPRS_Grupo.map(NOMES_IPRS).fillna("Sem dado"); g["cor"] = g.IPRS_Grupo.map(CORES_IPRS).fillna("#cccccc")
g["geometry"] = g.simplify(0.0003, preserve_topology=True)
g["area_km2"] = (g.to_crs(UTM).area / 1e6).round(2)
grava(g, "sociedade/iprs2018.geojson", ["CD_MUN", "NM_MUN", "classe", "cor", "area_km2"])
IPRS_MUN = dict(zip(g.CD_MUN, g.classe))

# Favelas e comunidades urbanas 2022 – união dos setores censitários com código de FCU
st = gpd.read_file(RAIZ / "dados_brutos" / "SP_setores_CD2022.gpkg",
                   where="CD_MUN IN (%s)" % ",".join(f"'{c}'" for c in CODS),
                   columns=["CD_SETOR", "CD_MUN", "NM_MUN", "CD_FCU", "NM_FCU", "v0001", "v0007"]).to_crs(4326)
fcu = st[st.CD_FCU.notna() & (st.CD_FCU.astype(str).str.strip() != "")].copy()
for c in ["v0001", "v0007"]:
    fcu[c] = pd.to_numeric(fcu[c], errors="coerce")
fav = fcu.dissolve(by=["CD_FCU", "NM_FCU", "CD_MUN", "NM_MUN"], aggfunc={"v0001": "sum", "v0007": "sum"}).reset_index()
fav = fav.rename(columns={"NM_FCU": "nome", "v0001": "pop", "v0007": "domicilios"})
fav["classe"] = "Favela ou comunidade urbana"; fav["cor"] = "#c51b7d"
fav["area_km2"] = (fav.to_crs(UTM).area / 1e6).round(3)
grava(fav, "sociedade/favelas2022.geojson", ["CD_FCU", "nome", "CD_MUN", "NM_MUN", "pop", "domicilios", "area_km2", "classe", "cor"])

# ======================================================================
# ÁREAS PROTEGIDAS E RISCOS
# ======================================================================
# Unidades de conservação – CNUC/MMA (dbf com textos truncados no meio de caracteres: leitura manual)
def le_dbf(b):
    n, hl, rl = struct.unpack("<xxxxIHH", b[:12])
    campos, p = [], 32
    while b[p] != 0x0D:
        campos.append((b[p:p + 11].split(b"\0")[0].decode(), b[p + 16])); p += 32
    linhas = []
    for i in range(n):
        r = b[hl + i * rl: hl + (i + 1) * rl]; o = 1; d = {}
        for nome, tam in campos:
            d[nome] = r[o:o + tam].decode("utf-8", "ignore").strip(); o += tam
        linhas.append(d)
    return pd.DataFrame(linhas)

Z = BR / "cnuc_2025_08.zip"
att = le_dbf(zipfile.ZipFile(Z).read("cnuc_2025_08.dbf"))
geo = pyogrio.read_dataframe(f"zip://{Z}!cnuc_2025_08.shp", columns=[])
uc = gpd.GeoDataFrame(att, geometry=geo.geometry.values, crs=geo.crs).to_crs(4326)
uc = uc[uc.intersects(rmp)].copy()
uc["area_total_ha"] = pd.to_numeric(uc.ha_total, errors="coerce").round(1)
uc = recorta(uc, 0.0001)
uc["area_rmp_ha"] = (uc.area_km2 * 100).round(1)
def classe_uc(r):
    if r.grupo.startswith("Prote"): return "Proteção integral"
    if "Proteção Ambiental" in r.categoria: return "Área de Proteção Ambiental (APA)"
    return "Uso sustentável – outras (floresta, RPPN)"
uc["classe"] = uc.apply(classe_uc, axis=1)
uc["cor"] = uc.classe.map({"Proteção integral": "#1b7837", "Área de Proteção Ambiental (APA)": "#b8e186",
                           "Uso sustentável – outras (floresta, RPPN)": "#4dac26"})
uc["nome"] = uc.nome_uc.str.title().str.replace(r"\b(De|Do|Da|Dos|Das|E)\b", lambda m: m.group(0).lower(), regex=True)
uc["criacao"] = uc.cria_ano.str[-4:]
uc = uc.sort_values("area_km2", ascending=False)   # APAs grandes embaixo
grava(uc, "riscos/ucs.geojson", ["nome", "categoria", "esfera", "grupo", "criacao", "cria_ato", "org_gestor",
                                 "area_total_ha", "area_rmp_ha", "area_km2", "classe", "cor"])

# Áreas contaminadas e reabilitadas – Cetesb
ac = com_municipio(le("dg_areas_contaminadas.json"))
ac["classe"] = ac.Classificacao_Atual.fillna("Sem classificação").str.strip()
ac["classe"] = ac.classe.str.replace(r"\s+", " ", regex=True)
fix_ac = {}
for c in ac.classe.unique():
    if "Reabilitada" in c: fix_ac[c] = "#1a9850"
    elif "Monitoramento" in c or "(AME)" in c: fix_ac[c] = "#91bfdb"
    elif "Reutiliza" in c or "(ACRu)" in c: fix_ac[c] = "#fee08b"
    elif "Crítica" in c or "(AC crítica)" in c: fix_ac[c] = "#a50026"
    elif "Investiga" in c or "(ACI)" in c: fix_ac[c] = "#f46d43"
    elif "Remedia" in c or "(ACRe)" in c: fix_ac[c] = "#fdae61"
    elif "Contaminada" in c: fix_ac[c] = "#d73027"
ac["cor"] = ac.classe.map(cores_auto(sorted(ac.classe.unique()), fix_ac))
ac = ac.rename(columns={"Razao_Social": "empresa", "Atividade": "atividade", "Grupo_Contaminante": "contaminantes",
                        "Meios_Impactados": "meios", "Endereco": "endereco"})
ac["data_class"] = pd.to_datetime(ac.Data_Classificacao, errors="coerce", format="mixed").dt.strftime("%d/%m/%Y")
grava(ac, "riscos/areas_contaminadas.geojson", ["empresa", "atividade", "classe", "data_class", "contaminantes", "meios",
                                                "endereco", "CD_MUN", "NM_MUN", "cor"])

# Setores de risco geológico – SGB
rg = le("sgb_risco_geologico.json")
rg = rg[rg.intersects(rmp)].copy()
rg = municipio_maior(rg)
rg["classe"] = "Risco " + rg.grau_risco.str.strip().str.lower()
rg["cor"] = rg.grau_risco.str.strip().str.lower().map({"alto": "#f46d43", "muito alto": "#a50026"}).fillna("#fdae61")
rg["tipologia"] = rg[["tipolo_g1", "tipolo_g2", "tipolo_g3"]].apply(lambda r: ", ".join(dict.fromkeys(v for v in r if isinstance(v, str) and v.strip())), axis=1)
rg["data"] = pd.to_datetime(rg.data_setor, errors="coerce").dt.strftime("%m/%Y")
rg["descricao"] = rg.descricao.fillna("").str.slice(0, 400)
grava(rg, "riscos/risco_geologico.geojson", ["num_setor", "local", "tipologia", "classe", "grau_vulne", "num_edif", "num_domi",
                                             "num_pess", "descricao", "data", "CD_MUN", "NM_MUN", "cor"])

# Focos de queimada – INPE, satélite de referência (AQUA tarde), 2015–2025
partes = []
for a in range(2015, 2026):
    f = le(f"dg_focos_{a}.json"); f["ano"] = str(a); partes.append(f)
fq = com_municipio(pd.concat(partes, ignore_index=True))
fq["classe"] = "Foco de queimada"; fq["cor"] = "#e4572e"
fq = fq.rename(columns={"Data": "data", "Hora": "hora", "Bioma": "bioma"})
grava(fq, "riscos/focos_queimada.geojson", ["ano", "data", "hora", "CD_MUN", "NM_MUN", "classe", "cor"])

# ======================================================================
# SOLOS, GEOLOGIA E RECURSOS
# ======================================================================
pe = recorta(le("dg_pedologia.json"), 0.0002)
pe = pe.rename(columns={"Descrição": "descricao", "Unid_mapea": "unidade", "Ordem": "ordem", "Subordem": "subordem",
                        "Textura_1": "textura", "Relevo": "relevo", "Profundida": "profundidade"})
CORES_SOLO = {"Latossolos": "#c0392b", "Argissolos": "#e67e22", "Nitossolos": "#8e3b1f", "Neossolos": "#f1d77a",
              "Cambissolos": "#c9a26b", "Gleissolos": "#5b8db8", "Luvissolos": "#a5774b", "Planossolos": "#9ab3a5",
              "Chernossolos": "#4d4d4d", "Organossolos": "#2b2b2b", "Plintossolos": "#d98880",
              "Área Urbana": "#bdbdbd", "Rios, represas e lagoas": "#9ecae1"}
pe["classe"] = pe.ordem.replace({"Área Urbana": "Área urbana"})
pe["cor"] = pe.ordem.map(CORES_SOLO).fillna("#999999")
grava(pe, "recursos/pedologia.geojson", ["unidade", "ordem", "subordem", "descricao", "textura", "relevo", "profundidade",
                                         "area_km2", "classe", "cor"])

ge = recorta(le("sgb_geologia.json"), 0.0002)
ge["classe"] = ge.sigla.str.strip() + " – " + ge.nome.str.strip()
ordem_ge = ge.groupby("classe").idade_max.max().sort_values().index.tolist()
CORES_GEO = ["#fff7bc", "#fee391", "#fec44f", "#d9f0a3", "#addd8e", "#78c679", "#c6dbef", "#9ecae1", "#6baed6",
             "#fcbba1", "#fc9272", "#fb6a4a", "#dadaeb", "#bcbddc", "#9e9ac8", "#d9d9d9", "#bdbdbd", "#a1d99b"]
ge["cor"] = ge.classe.map({c: CORES_GEO[i % len(CORES_GEO)] for i, c in enumerate(ordem_ge)})
ge["idade"] = ge.apply(lambda r: f"{r.sistema_max} ({r.idade_max}–{r.idade_min} Ma)" if pd.notna(r.idade_max) else "", axis=1)
ge["legenda"] = ge.legenda.fillna("").str.slice(0, 400)
ge["litotipos"] = ge.litotipos.fillna("").str.slice(0, 300)
grava(ge, "recursos/geologia.geojson", ["sigla", "nome", "hierarquia", "litotipos", "idade", "legenda", "area_km2", "classe", "cor"])

# Processos minerários – ANM/SIGMINE
an = pd.concat([gpd.read_file(p) for p in sorted(BR.glob("anm_parte_*.geojson"))], ignore_index=True)
an = gpd.GeoDataFrame(an, geometry="geometry", crs=4326).drop_duplicates("OBJECTID")
an = an[an.intersects(rmp)].copy()
an = municipio_maior(an)
an["FASE"] = an.FASE.str.strip().str.capitalize()
ORDEM_FASE = ["Concessão de lavra", "Licenciamento", "Requerimento de lavra", "Requerimento de licenciamento",
              "Autorização de pesquisa", "Requerimento de pesquisa", "Disponibilidade", "Direito de requerer a lavra",
              "Registro de extração", "Lavra garimpeira", "Requerimento de lavra garimpeira", "Apto para disponibilidade"]
FIX_FASE = {"Concessão de lavra": "#7f2704", "Licenciamento": "#d94801", "Requerimento de lavra": "#fd8d3c",
            "Requerimento de licenciamento": "#fdae6b", "Autorização de pesquisa": "#2171b5",
            "Requerimento de pesquisa": "#9ecae1", "Disponibilidade": "#969696"}
an["classe"] = an.FASE
an["cor"] = an.classe.map(cores_auto(sorted(an.classe.unique()), FIX_FASE))
an["geometry"] = an.simplify(0.00003, preserve_topology=True)
an = an.rename(columns={"PROCESSO": "processo", "NOME": "titular", "SUBS": "substancia", "USO": "uso", "AREA_HA": "area_ha",
                        "ULT_EVENTO": "ultimo_evento"})
grava(an, "recursos/mineracao.geojson", ["processo", "classe", "titular", "substancia", "uso", "area_ha", "ultimo_evento",
                                         "CD_MUN", "NM_MUN", "cor"])

# Bacias: UGRHI (DAEE) e sub-bacias (dissolvidas por nome)
ug = recorta(le("dg_ugrhi.json"), 0.0003)
ug["classe"] = "UGRHI " + ug.Codigo.astype(str) + " – " + ug.Nome.str.strip().str.replace("Jundaí", "Jundiaí")
ug["cor"] = "#08519c"
grava(ug, "recursos/ugrhi.geojson", ["classe", "area_km2", "cor"])

sb = le("dg_subbacias.json")
sb["nome"] = sb.DSUBBC.str.strip().str.title().str.replace(r"\b(De|Do|Da|Dos|Das|E)\b", lambda m: m.group(0).lower(), regex=True)
sb = sb.dissolve(by=["NUGRHI", "nome"]).reset_index()
sb = recorta(sb, 0.0003)
sb = sb[sb.area_km2 > 0.5]
sb["classe"] = "Sub-bacia"; sb["cor"] = "#2b8cbe"
grava(sb, "recursos/subbacias.geojson", ["nome", "NUGRHI", "area_km2", "classe", "cor"])

bh = recorta(le("dg_balanco_hidrico_2024.json"), 0.0003)
bh["balanco"] = pd.to_numeric(bh.Porcentagem_Balanco_Q95, errors="coerce")
def cls_bh(v):
    if pd.isna(v): return "Sem dado"
    return "Até 30%" if v <= 30 else "30% a 50%" if v <= 50 else "50% a 100%" if v <= 100 else "Acima de 100%"
bh["classe"] = bh.balanco.map(cls_bh)
bh["cor"] = bh.classe.map({"Até 30%": "#c6dbef", "30% a 50%": "#fdd0a2", "50% a 100%": "#fd8d3c", "Acima de 100%": "#a63603"}).fillna("#cccccc")
bh["nome"] = bh.Num_SUBUGRHI.astype(str) + " – " + bh.Nome_SUBUGRHI.str.strip()
grava(bh, "recursos/balanco_hidrico.geojson", ["nome", "balanco", "area_km2", "classe", "cor"])

po = le("sgb_siagas.json")
po = com_municipio(po.drop(columns=[c for c in ["CD_MUN", "NM_MUN"] if c in po.columns]))
def uso_poco(u):
    u = (u or "").lower()
    if not u.strip(): return "Uso não informado"
    if "abastecimento urbano" in u or "múltiplo" in u: return "Abastecimento urbano / múltiplo"
    if "domést" in u: return "Abastecimento doméstico"
    if "industr" in u: return "Industrial"
    if "irriga" in u or "pecu" in u or "dessedenta" in u: return "Agropecuário"
    return "Outros usos"
po["classe"] = po.uso_agua.fillna("").map(uso_poco)
po["cor"] = po.classe.map({"Abastecimento urbano / múltiplo": "#08519c", "Abastecimento doméstico": "#6baed6",
                           "Industrial": "#756bb1", "Agropecuário": "#31a354", "Outros usos": "#fd8d3c",
                           "Uso não informado": "#bdbdbd"})
cols_po = [c for c in po.columns if c in ["nome_ponto", "local_ponto", "natureza_ponto", "situacao", "uso_agua",
                                           "profundidade", "profundidade_final", "vazao_estabilizacao", "aquifero", "data_instalacao"]]
grava(po, "recursos/pocos_siagas.geojson", cols_po + ["CD_MUN", "NM_MUN", "classe", "cor"])

# ======================================================================
# CENSO 2022 – novas variáveis por setor
# ======================================================================
prefixos = tuple(CODS)
def le_censo(zipname, cols):
    z = zipfile.ZipFile(BR / zipname); n = [x for x in z.namelist() if x.endswith(".csv")][0]
    partes = []
    with z.open(n) as f:
        for ch in pd.read_csv(f, sep=";", dtype=str, chunksize=200000, encoding="latin-1"):
            ch = ch.rename(columns={ch.columns[0]: "CD_SETOR"})
            ch = ch[ch.CD_SETOR.str[:7].isin(CODS)]
            if len(ch): partes.append(ch[["CD_SETOR"] + [c for c in cols if c in ch.columns]])
    d = pd.concat(partes)
    for c in d.columns[1:]:
        d[c] = pd.to_numeric(d[c].str.replace(",", ".", regex=False), errors="coerce")
    return d.set_index("CD_SETOR")

dem = le_censo("Agregados_por_setores_demografia_BR.zip", [f"V0{i}" for i in range(1006, 1042)])
cor = le_censo("Agregados_por_setores_cor_ou_raca_BR.zip", [f"V0{i}" for i in range(1317, 1322)])
alf = le_censo("Agregados_por_setores_alfabetizacao_BR.zip", ["V00900", "V00901"])
dom = le_censo("Agregados_por_setores_caracteristicas_domicilio2_BR_20250417.zip",
               [f"V00{i}" for i in range(111, 119)] + [f"V00{i}" for i in range(309, 317)] + [f"V00{i}" for i in range(397, 403)])
ren = le_censo("Agregados_por_setores_renda_responsavel_BR_20260508_csv.zip", ["V06001", "V06004", "V06006"])

t = dem.join([cor, alf, dom, ren], how="outer")
S = lambda cols: t[cols].sum(axis=1, min_count=1)   # "X" (sigilo) conta como 0
pop = t["V01006"]
pop15 = S(["V00900", "V00901"])   # 15 anos ou mais: sabe + não sabe ler e escrever
alf15 = t["V00900"]
cnt = {
    "pop_dem": pop, "p_0a14": S(["V01031", "V01032", "V01033"]), "p_60mais": S(["V01040", "V01041"]),
    "homens": t["V01007"], "mulheres": t["V01008"],
    "cor_tot": S([f"V0{i}" for i in range(1317, 1322)]), "pretos_pardos": S(["V01318", "V01320"]),
    "pop15": pop15, "alf15": alf15,
    "dom_agua_tot": S([f"V00{i}" for i in range(111, 119)]), "dom_agua_rede": t["V00111"],
    "dom_esg_tot": S([f"V00{i}" for i in range(309, 317)]), "dom_esg_rede": t["V00309"],
    "dom_lixo_tot": S([f"V00{i}" for i in range(397, 403)]), "dom_lixo_col": S(["V00397", "V00398"]),
    "resp": t["V06001"], "renda_media": t["V06004"], "renda_mediana": t["V06006"],
}
c = pd.DataFrame(cnt)
c["cor_tot"] = c.pop_dem   # denominador de cor/raça = população total
for num, den in [("p_0a14", "pop_dem"), ("p_60mais", "pop_dem"), ("pretos_pardos", "cor_tot"), ("alf15", "pop15"),
                 ("dom_agua_rede", "dom_agua_tot"), ("dom_esg_rede", "dom_esg_tot"), ("dom_lixo_col", "dom_lixo_tot")]:
    c.loc[c[den].isna() | (c[den] <= 0), num] = np.nan
    c.loc[c[num].isna(), den] = np.nan
pct = lambda a, b: (100 * c[a] / c[b]).where(c[b] > 0).round(1)
novas = pd.DataFrame({
    "pct_0a14": pct("p_0a14", "pop_dem"), "pct_60mais": pct("p_60mais", "pop_dem"),
    "ind_envelh": (100 * c.p_60mais / c.p_0a14).where(c.p_0a14 > 0).round(1),
    "razao_sexo": (100 * c.homens / c.mulheres).where(c.mulheres > 0).round(1),
    "pct_pretos_pardos": pct("pretos_pardos", "cor_tot"),
    "tx_alfab": pct("alf15", "pop15"),
    "pct_agua_rede": pct("dom_agua_rede", "dom_agua_tot"), "pct_esgoto_rede": pct("dom_esg_rede", "dom_esg_tot"),
    "pct_lixo_coletado": pct("dom_lixo_col", "dom_lixo_tot"),
    "renda_media": c.renda_media.round(0), "renda_mediana": c.renda_mediana.round(0),
})

# setores do geoportal
sg = json.loads((DADOS / "setores_rmp.geojson").read_text(encoding="utf-8"))
nv = novas.to_dict("index")
for f in sg["features"]:
    d = nv.get(f["properties"]["CD_SETOR"], {})
    for k in novas.columns:
        v = d.get(k)
        f["properties"][k] = None if v is None or (isinstance(v, float) and np.isnan(v)) else float(v)
(DADOS / "setores_rmp.geojson").write_text(json.dumps(sg, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print("setores_rmp.geojson atualizado")

# agregados por município (somas dos setores; renda média ponderada pelos responsáveis)
c["CD_MUN"] = c.index.str[:7]
c["renda_x_resp"] = c.renda_media * c.resp
m = c.groupby("CD_MUN").sum(min_count=1)
def pctm(a, b, df=m): return (100 * df[a] / df[b]).round(1)
agreg = pd.DataFrame({
    "pct_0a14": pctm("p_0a14", "pop_dem"), "pct_60mais": pctm("p_60mais", "pop_dem"),
    "ind_envelh": (100 * m.p_60mais / m.p_0a14).round(1), "razao_sexo": (100 * m.homens / m.mulheres).round(1),
    "pct_pretos_pardos": pctm("pretos_pardos", "cor_tot"),
    "tx_alfab": pctm("alf15", "pop15"),
    "pct_agua_rede": pctm("dom_agua_rede", "dom_agua_tot"), "pct_esgoto_rede": pctm("dom_esg_rede", "dom_esg_tot"),
    "pct_lixo_coletado": pctm("dom_lixo_col", "dom_lixo_tot"),
    "renda_media": (m.renda_x_resp / m.resp.where(c.renda_media.notna().groupby(c.CD_MUN).any())).round(0),
})
tot = c.drop(columns="CD_MUN").sum(min_count=1)
rmp_ag = {k: round(float(v), 1) for k, v in {
    "pct_0a14": 100 * tot.p_0a14 / tot.pop_dem, "pct_60mais": 100 * tot.p_60mais / tot.pop_dem,
    "ind_envelh": 100 * tot.p_60mais / tot.p_0a14, "razao_sexo": 100 * tot.homens / tot.mulheres,
    "pct_pretos_pardos": 100 * tot.pretos_pardos / tot.cor_tot,
    "tx_alfab": 100 * tot.alf15 / tot.pop15,
    "pct_agua_rede": 100 * tot.dom_agua_rede / tot.dom_agua_tot, "pct_esgoto_rede": 100 * tot.dom_esg_rede / tot.dom_esg_tot,
    "pct_lixo_coletado": 100 * tot.dom_lixo_col / tot.dom_lixo_tot, "renda_media": tot.renda_x_resp / tot.resp}.items()}

# resumo por município dos temas novos (painel do município)
def conta(g, campo="CD_MUN"):
    return g.groupby(campo).size().to_dict() if len(g) else {}
resumo = {"municipios": {}, "RMP": {}}
fav_pop = fav.groupby("CD_MUN")["pop"].sum().to_dict(); fav_n = conta(fav)
for cd in sorted(CODS):
    a = agreg.loc[cd].to_dict() if cd in agreg.index else {}
    resumo["municipios"][cd] = {
        "censo": {k: (None if pd.isna(v) else float(v)) for k, v in a.items()},
        "iprs": IPRS_MUN.get(cd, ""),
        "favelas": int(fav_n.get(cd, 0)), "pop_favelas": int(fav_pop.get(cd, 0)),
        "areas_contaminadas": int(conta(ac).get(cd, 0)), "setores_risco": int(conta(rg).get(cd, 0)),
        "processos_minerarios": int(conta(an).get(cd, 0)), "pocos": int(conta(po).get(cd, 0)),
        "focos": {a_: int(v) for a_, v in fq[fq.CD_MUN == cd].groupby("ano").size().items()},
    }
resumo["RMP"] = {"censo": rmp_ag, "favelas": int(len(fav)), "pop_favelas": int(fav["pop"].sum()),
                 "areas_contaminadas": int(len(ac)), "setores_risco": int(len(rg)), "processos_minerarios": int(len(an)),
                 "pocos": int(len(po)), "focos": {a_: int(v) for a_, v in fq.groupby("ano").size().items()}}
(DADOS / "novos_temas.json").write_text(json.dumps(resumo, ensure_ascii=False), encoding="utf-8")

# CSV para download (indicadores do Censo por município)
out = agreg.copy(); out.insert(0, "NM_MUN", out.index.map(NOME)); out.index.name = "CD_MUN"
out.to_csv(DADOS / "sociedade" / "indicadores_censo2022_municipios.csv", encoding="utf-8-sig", sep=";", decimal=",")
print("novos_temas.json e CSV gravados")
