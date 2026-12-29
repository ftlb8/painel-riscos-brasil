#!/usr/bin/env python3
"""Coleta os dados automáticos do Risk Signal público e grava data.json.
Uso: python3 coletar.py [saida.json]   (só biblioteca padrão)
Cada fonte falha sozinha: se uma cair, a última leitura boa é mantida, com a data dela.
As leituras de notícia vêm de noticias.json, que é editado à parte."""
import csv, datetime as dt, io, json, os, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = sys.argv[1] if len(sys.argv) > 1 else os.path.join(AQUI, "data.json")
BRT = dt.timezone(dt.timedelta(hours=-3))
AGORA = dt.datetime.now(BRT)
ONS = "https://ons-aws-prod-opendata.s3.amazonaws.com/dataset/"
CAPITAIS = {  # UF: (capital, código IBGE)
"AC":("Rio Branco",1200401),"AL":("Maceió",2704302),"AM":("Manaus",1302603),"AP":("Macapá",1600303),
"BA":("Salvador",2927408),"CE":("Fortaleza",2304400),"DF":("Brasília",5300108),"ES":("Vitória",3205309),
"GO":("Goiânia",5208707),"MA":("São Luís",2111300),"MG":("Belo Horizonte",3106200),"MS":("Campo Grande",5002704),
"MT":("Cuiabá",5103403),"PA":("Belém",1501402),"PB":("João Pessoa",2507507),"PE":("Recife",2611606),
"PI":("Teresina",2211001),"PR":("Curitiba",4106902),"RJ":("Rio de Janeiro",3304557),"RN":("Natal",2408102),
"RO":("Porto Velho",1100205),"RR":("Boa Vista",1400100),"RS":("Porto Alegre",4314902),"SC":("Florianópolis",4205407),
"SE":("Aracaju",2800308),"SP":("São Paulo",3550308),"TO":("Palmas",1721000)}
MUNICIPIOS = dict(AC=22,AL=102,AM=62,AP=16,BA=417,CE=184,DF=1,ES=78,GO=246,MA=217,MG=853,MS=79,MT=142,PA=144,PB=223,PE=185,
    PI=224,PR=399,RJ=92,RN=167,RO=52,RR=15,RS=497,SC=295,SE=75,SP=645,TO=139)  # total por estado, IBGE
UF_IBGE = {str(c)[:2]: uf for uf, (_, c) in CAPITAIS.items()}

def baixar(url, tent=3):
    for k in range(tent):
        try:
            r = urllib.request.Request(url, headers={"User-Agent": "risk-signal/1.0", "Accept": "*/*"})
            with urllib.request.urlopen(r, timeout=60) as f:
                return f.read()
        except Exception:
            if k == tent - 1: raise
            time.sleep(2 * (k + 1))
def js(url): return json.loads(baixar(url))
def tabela(url): return csv.DictReader(io.StringIO(baixar(url).decode("utf-8-sig")), delimiter=";")
def num(x):
    try: return float(x)
    except (TypeError, ValueError): return None

def avisos():
    # a lista "ativos" do Inmet omite parte dos avisos em vigor; o RSS completa
    base = "https://apiprevmet3.inmet.gov.br/"
    d = js(base + "avisos/ativos")
    todos = {a["id"]: a for a in (d.get("hoje") or []) + (d.get("futuro") or []) if not a.get("encerrado")}
    encerrados = {a["id"] for a in (d.get("hoje") or []) + (d.get("futuro") or []) if a.get("encerrado")}
    rss = baixar(base + "avisos/rss").decode("utf-8", "replace")
    faltam, itens = [], re.findall(r"<item>.*?</item>", rss, re.S)
    if not itens: raise ValueError("RSS do Inmet sem itens")
    for i in itens:
        n = int(re.search(r"rss/(\d+)", i)[1])
        fim = re.search(r"Fim</th><td>([\d-]+ [\d:]+)", i)[1]
        if fim >= AGORA.strftime("%Y-%m-%d %H:%M") and n not in todos and n not in encerrados: faltam.append(n)
    for n in faltam:
        a = js(f"{base}aviso/getByID/{n}")
        todos[n] = {**(a[0] if isinstance(a, list) else a), "id": n}
    out = []
    for a in todos.values():
        geo = {g.strip() for g in str(a.get("geocodes") or "").split(",") if g.strip()}
        conta = {}
        for g in geo:
            uf = UF_IBGE.get(g[:2])
            if uf: conta[uf] = conta.get(uf, 0) + 1
        s = a["severidade"].lower()
        sev = 1 if "potencial" in s else 3 if "grande" in s else 2
        lista = lambda v: v if isinstance(v, list) else [v] if v else []
        out.append({"id": a["id"], "tipo": a["descricao"], "sev": sev,
            "ini": a["data_inicio"][:10] + "T" + a["hora_inicio"][:5] + ":00-03:00",
            "fim": a["data_fim"][:10] + "T" + a["hora_fim"][:5] + ":00-03:00",
            "ufs": conta, "capitais": [uf for uf, (_, c) in CAPITAIS.items() if str(c) in geo],
            "riscos": lista(a.get("riscos"))[:3], "instrucoes": lista(a.get("instrucoes"))[:4]})
    return sorted(out, key=lambda x: (-x["sev"], x["ini"]))

def dengue():
    ano = AGORA.year
    def uma(uf):
        nome, cod = CAPITAIS[uf]
        linhas = []
        for a in (ano, ano - 1):
            linhas += js(f"https://info.dengue.mat.br/api/alertcity?geocode={cod}&disease=dengue&format=json&ew_start=1&ew_end=53&ey_start={a}&ey_end={a}")
            if len(linhas) >= 6: break
        linhas.sort(key=lambda r: -r["SE"])
        n = linhas[0]
        dia = dt.datetime.fromtimestamp(n["data_iniSE"] / 1000, dt.timezone.utc).date().isoformat()
        return uf, {"nivel": n["nivel"], "inc": round(n["p_inc100k"], 1), "casos": round(n["casos_est"]), "semana": dia,
                    "antes": round(linhas[5]["p_inc100k"], 1) if len(linhas) > 5 else None}
    with ThreadPoolExecutor(5) as ex: return dict(ex.map(uma, CAPITAIS))

def reservatorios():
    def ano(a): return list(tabela(f"{ONS}ear_subsistema_di/EAR_DIARIO_SUBSISTEMA_{a}.csv"))
    try: linhas = ano(AGORA.year)
    except Exception: linhas = []
    if not linhas: linhas = ano(AGORA.year - 1)
    out = {}
    for r in linhas:
        k, p = r["id_subsistema"].strip(), num(r["ear_verif_subsistema_percentual"])
        if p is not None and (k not in out or r["ear_data"] > out[k]["data"]): out[k] = {"pct": round(p, 1), "data": r["ear_data"]}
    return out

def cortes():
    lim = (AGORA - dt.timedelta(days=14)).strftime("%Y-%m-%d")
    out = []
    for r in tabela(ONS + "interrupcao_carga/INTERRUPCAO_CARGA.csv"):
        if r["din_interrupcaocarga"] < lim: continue
        out.append({"quando": r["din_interrupcaocarga"][:16], "uf": r["id_estado"], "empresa": r["nom_agente"].strip(),
                    "mw": round(num(r["val_cargainterrompida_mw"]) or 0), "min": round(num(r["val_tempomedio_minutos"]) or 0)})
    return sorted(out, key=lambda x: x["quando"], reverse=True)

def paraiba():
    # média dos quatro reservatórios, pesada pelo volume útil (hm3) do cadastro do ONS
    cad = {r["nom_reservatorio"].strip(): num(r["val_volutiltot"])
           for r in tabela(ONS + "reservatorio/RESERVATORIOS.csv") if r["nom_reservatorio"].strip() in NOMES}
    dias = {}
    for r in tabela(f"{ONS}dados_hidrologicos_di/DADOS_HIDROLOGICOS_RES_{AGORA.year}.csv"):
        n = r["nom_reservatorio"].strip()
        if n in cad and num(r["val_volumeutilcon"]) is not None: dias.setdefault(r["din_instante"][:10], {})[n] = num(r["val_volumeutilcon"])
    dia = max(d for d, v in dias.items() if len(v) == len(cad))
    return {"pct": round(sum(dias[dia][n] * cad[n] for n in cad) / sum(cad.values()), 1), "data": dia}
NOMES = {"PARAIBUNA", "SANTA BRANCA", "JAGUARI", "FUNIL"}

def sabesp():
    base = "https://mananciais.sabesp.com.br/api/v4/"
    for k in range(4):
        dia = (AGORA - dt.timedelta(days=k)).date().isoformat()
        try: b = js(f"{base}boletins/mananciais/{dia}")
        except Exception: continue
        b = b.get("data", b) or {}
        v = {r["idSistema"]: r["volumeUtilArmazenadoPorcentagem"] for r in b.get("sistemasData") or [] if r.get("volumeUtilArmazenadoPorcentagem") is not None}
        if 75 in v: return {"pct": round(v[75], 1), "cantareira": round(v[64], 1) if 64 in v else None, "data": (b.get("date") or dia)[:10]}
    raise ValueError("sem boletim da Sabesp nos últimos 4 dias")

def comida():
    ini = (AGORA - dt.timedelta(days=520)).strftime("%d/%m/%Y")
    s = js(f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.1635/dados?formato=json&dataInicial={ini}&dataFinal={AGORA:%d/%m/%Y}")
    v = [float(x["valor"]) for x in s]
    def acum(w):
        p = 1.0
        for x in w: p *= 1 + x / 100
        return p
    d, m, a = s[-1]["data"].split("/")
    return {"mes": f"{a}-{m}", "a12": round((acum(v[-12:]) - 1) * 100, 1), "ritmo3": round((acum(v[-3:]) ** 4 - 1) * 100, 1), "ultimos": v[-3:]}

FONTES = {"avisos": avisos, "dengue": dengue, "reservatorios": reservatorios, "cortes": cortes, "paraiba": paraiba, "sabesp": sabesp, "comida": comida}
def main():
    try: velho = json.load(open(SAIDA, encoding="utf-8"))
    except Exception: velho = {}
    d = {"gerado": AGORA.isoformat(timespec="minutes"), "lido": dict(velho.get("lido", {}))}
    for nome, f in FONTES.items():
        try:
            d[nome] = f(); d["lido"][nome] = AGORA.isoformat(timespec="minutes"); print("ok   ", nome)
        except Exception as e:
            d[nome] = velho.get(nome); print("FALHA", nome, type(e).__name__, str(e)[:90])
    d["municipios"] = MUNICIPIOS
    d["capitais"] = {uf: c[0] for uf, c in CAPITAIS.items()}
    d["noticias"] = json.load(open(os.path.join(AQUI, "noticias.json"), encoding="utf-8"))
    with open(SAIDA, "w", encoding="utf-8") as fo: json.dump(d, fo, ensure_ascii=False, separators=(",", ":"))
if __name__ == "__main__": main()
