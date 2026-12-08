"""
Baixa os dados brutos dos temas novos (recorte pelo retângulo envolvente da RMP).

Fontes:
  DataGEO / SEMIL-SP (WFS)  : áreas contaminadas (Cetesb), risco (IG 2014), focos de queimada (INPE),
                              sub-bacias e UGRHI, balanço hídrico, pedologia (Rossi 2017), IPVS 2010, IPRS 2018
  SGB / CPRM (WFS)          : setores de risco geológico, geologia (mapa estadual), poços SIAGAS
  MMA – CNUC (shapefile)    : unidades de conservação (federais, estaduais e municipais)
  IBGE – Censo 2022 (CSV)   : agregados por setor (idade, cor/raça, alfabetização, domicílios, renda)

Saída: dados_brutos/novos/
"""
from pathlib import Path
import json, sys, time, zipfile, io
import requests
import geopandas as gpd

RAIZ = Path(__file__).resolve().parent.parent
OUT = RAIZ / "dados_brutos" / "novos"; OUT.mkdir(parents=True, exist_ok=True)
mun = gpd.read_file(RAIZ / "dados" / "municipios_rmp.geojson")
minx, miny, maxx, maxy = mun.total_bounds
M = 0.02
BBOX = (minx - M, miny - M, maxx + M, maxy + M)
UA = {"User-Agent": "Mozilla/5.0 (geoportal-rmp)"}

def wfs(base, camada, arq, versao="2.0.0"):
    dest = OUT / arq
    if dest.exists() and dest.stat().st_size > 200:
        print("ok (cache)", arq); return
    p = {"service": "WFS", "version": versao, "request": "GetFeature",
         "typeNames" if versao.startswith("2") else "typeName": camada,
         "outputFormat": "application/json", "srsName": "EPSG:4326",
         "bbox": f"{BBOX[1]},{BBOX[0]},{BBOX[3]},{BBOX[2]},urn:ogc:def:crs:EPSG::4326"}
    for t in range(3):
        try:
            r = requests.get(base, params=p, timeout=600, headers=UA)
            if r.ok and r.text.lstrip().startswith("{"):
                d = r.json(); dest.write_text(json.dumps(d), encoding="utf-8")
                print(f"ok {arq}: {len(d.get('features', []))} feições"); return
            print("falha", arq, r.status_code, r.text[:300].replace("\n", " "))
        except Exception as e:
            print("erro", arq, e)
        time.sleep(5)

def baixa(url, arq):
    dest = OUT / arq
    if dest.exists() and dest.stat().st_size > 1000:
        print("ok (cache)", arq); return dest
    with requests.get(url, stream=True, timeout=900, headers=UA) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            for c in r.iter_content(1 << 20): f.write(c)
    print("ok", arq, dest.stat().st_size // 1024, "KB"); return dest

DG = "https://datageo.ambiente.sp.gov.br/geoserver/datageo/wfs"
SGB = "https://geoservicos.sgb.gov.br/geoserver/ows"

if "wfs" in sys.argv or len(sys.argv) == 1:
    camadas = {
        "VWM_AREAS_CONTAMINADAS_GEODADOS_CETESB_PTO": "dg_areas_contaminadas.json",
        "VWM_AREA_RISCO_EROSAO_IG_2014_POL": "dg_risco_erosao.json",
        "VWM_AREA_RISCO_ESCORREGAMENTO_IG_2014_POL": "dg_risco_escorregamento.json",
        "VWM_AREA_RISCO_INUNDACAO_IG_2014_POL": "dg_risco_inundacao.json",
        "VWM_AREA_RISCO_SOLAPAMENTO_IG_2014_POL": "dg_risco_solapamento.json",
        "LimiteSubBacias2013": "dg_subbacias.json",
        "LimiteUgrhiDAEE": "dg_ugrhi.json",
        "VWM_BALANCO_Q95_SUBUGRHI_CRHI_2024_POL": "dg_balanco_hidrico_2024.json",
        "PEDOLOGICO_ROSSI_2017_POL": "dg_pedologia.json",
        "IPVS2010": "dg_ipvs2010.json",
        "IPRS2018": "dg_iprs2018.json",
    }
    for a in range(2015, 2026):
        camadas[f"VWM_FOCOS_QUEIMADAS_INPE_AQUA_M_T_{a}_PTO"] = f"dg_focos_{a}.json"
    for c, arq in camadas.items():
        wfs(DG, "datageo:" + c, arq)
    for c, arq in {"gestao-territorial:risco_geologico": "sgb_risco_geologico.json",
                   "geosgb:litoestratigrafia_estados": "sgb_geologia.json",
                   "hidrogeologia:siagas": "sgb_siagas.json"}.items():
        wfs(SGB, c, arq)

if "cnuc" in sys.argv or len(sys.argv) == 1:
    baixa("https://dados.mma.gov.br/dataset/44b6dc8a-dc82-4a84-8d95-1b0da7c85dac/resource/"
          "6ba9a557-87e8-4882-acb7-b3e0f0ea192d/download/shp_cnuc_2025_08.zip", "cnuc_2025_08.zip")

if "censo" in sys.argv or len(sys.argv) == 1:
    B = "https://ftp.ibge.gov.br/Censos/Censo_Demografico_2022/"
    for nome in ["Agregados_por_Setores_Censitarios/Agregados_por_Setor_csv/Agregados_por_setores_demografia_BR.zip",
                 "Agregados_por_Setores_Censitarios/Agregados_por_Setor_csv/Agregados_por_setores_cor_ou_raca_BR.zip",
                 "Agregados_por_Setores_Censitarios/Agregados_por_Setor_csv/Agregados_por_setores_alfabetizacao_BR.zip",
                 "Agregados_por_Setores_Censitarios/Agregados_por_Setor_csv/Agregados_por_setores_caracteristicas_domicilio2_BR_20250417.zip",
                 "Agregados_por_Setores_Censitarios_Rendimento_do_Responsavel/Agregados_por_setores_renda_responsavel_BR_20260508_csv.zip",
                 "Agregados_por_Setores_Censitarios_Rendimento_do_Responsavel/dicionario_de_dados_renda_responsavel_20260508.xlsx"]:
        baixa(B + nome, nome.split("/")[-1])
