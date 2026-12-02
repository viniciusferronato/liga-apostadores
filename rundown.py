"""TheRundown (plano grátis): UMA busca por dia, na atualização da meia-noite.
Só pede os esportes/datas que têm jogo em aberto nas próximas 36h e só a linha principal
(main_line=true), o que custa ~200 pontos/dia dos 20.000 diários e 200.000 mensais.
Guarda o gasto em rundown_uso.json e as odds normalizadas em rundown.json (cache usado pelo engine).
Sem a chave (variável RUNDOWN_KEY) ou em qualquer erro, não faz nada e a liga segue como antes."""
import os, json, time, datetime, urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
ESPORTE = {"nba": 4, "nhl": 6, "nfl": 2, "epl": 11, "ligue_1": 12, "bundesliga": 13, "la_liga": 14, "serie_a": 15,
           "champions_league": 16, "europa_league": 33, "mls": 10, "liga_mx": 34}
BOOKS = (19, 23, 3)            # DraftKings, FanDuel, BetMGM (ordem de preferência)
TETO_DIA, TETO_MES = 3000, 120000   # freios bem abaixo dos limites do plano (20.000 / 200.000)
J = lambda n: os.path.join(HERE, n)

def dec(a):
    a = float(a)
    return round(1 + a / 100, 3) if a > 0 else round(1 + 100 / abs(a), 3)

def preco(prices):
    for b in BOOKS:
        p = prices.get(str(b))
        if p and p.get("price") not in (None, 0): return dec(p["price"]), b
    return None, None

def tokens(s): return {w for w in "".join(c.lower() if c.isalnum() else " " for c in (s or "")).split() if len(w) >= 4}

def parse_evento(e):
    ts = e.get("teams") or []
    casa = next((t for t in ts if t.get("is_home")), ts[1] if len(ts) > 1 else None)
    fora = next((t for t in ts if t.get("is_away")), ts[0] if ts else None)
    if not casa or not fora: return None
    full = lambda t: f"{t.get('name', '')} {t.get('mascot', '')}".strip()
    out = {"id": e.get("event_id"), "kickoff": e.get("event_date"), "casa": full(casa), "fora": full(fora)}
    def lado(p):
        if str(p.get("id")) in (str(casa.get("team_id")),) or tokens(p.get("name")) & tokens(full(casa)): return "casa"
        if str(p.get("id")) in (str(fora.get("team_id")),) or tokens(p.get("name")) & tokens(full(fora)): return "fora"
        return None
    for m in e.get("markets") or []:
        if m.get("period_id", 0) != 0: continue
        mid = m.get("market_id"); parts = m.get("participants") or []
        if mid == 1:     # vencedor (1X2 no futebol, 2 vias nos outros)
            for p in parts:
                for l in p.get("lines") or []:
                    o, b = preco(l.get("prices") or {})
                    if not o: continue
                    k = "empate" if (p.get("name") or "").lower() in ("draw", "tie", "empate") else lado(p)
                    if k: out["ml_" + k] = o; out["book"] = b
        elif mid == 3:   # total: escolhe a linha mais equilibrada
            pares = {}
            for p in parts:
                n = (p.get("name") or "").lower()
                for l in p.get("lines") or []:
                    o, _ = preco(l.get("prices") or {})
                    if o and l.get("value") is not None: pares.setdefault(str(l["value"]), {})["over" if n.startswith("over") else "under"] = o
            ok = {v: d for v, d in pares.items() if "over" in d and "under" in d}
            if ok:
                v = min(ok, key=lambda v: abs(ok[v]["over"] - ok[v]["under"]))
                out["total"] = {"linha": float(v.replace("+", "")), "over": ok[v]["over"], "under": ok[v]["under"]}
        elif mid == 2:   # handicap: linha do mandante mais equilibrada
            h, a = {}, {}
            for p in parts:
                alvo = {"casa": h, "fora": a}.get(lado(p))
                if alvo is None: continue
                for l in p.get("lines") or []:
                    o, _ = preco(l.get("prices") or {})
                    if o and l.get("value") is not None: alvo[round(float(str(l["value"]).replace("+", "")), 2)] = o
            comuns = [v for v in h if -v in a]
            if comuns:
                v = min(comuns, key=lambda v: abs(h[v] - a[-v]))
                out["hcp"] = {"linha": v, "casa": h[v], "fora": a[-v]}
    return out if any(k in out for k in ("ml_casa", "total", "hcp")) else None

def pedir(esporte, dia, key):
    url = f"https://therundown.io/api/v2/sports/{esporte}/events/{dia}?key={key}&affiliate_ids=3,19,23&market_ids=1,2,3&main_line=true"
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "liga-apostadores"}), timeout=40)
        return json.load(r), dict(r.headers), r.status
    except urllib.error.HTTPError as e:
        return None, dict(e.headers), e.code

def run(state_path=None):
    key = os.environ.get("RUNDOWN_KEY", "").strip()
    if not key:
        print("rundown: sem chave (RUNDOWN_KEY), pulando"); return
    hoje = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    uso = json.load(open(J("rundown_uso.json"))) if os.path.exists(J("rundown_uso.json")) else {"ultimo_dia": None, "log": []}
    if uso.get("ultimo_dia") == hoje and not os.environ.get("RUNDOWN_FORCE"):
        print("rundown: já buscou hoje, usando o cache"); return
    st = json.load(open(state_path or J("state.json")))
    agora = datetime.datetime.now(datetime.timezone.utc); lim = agora + datetime.timedelta(hours=36)
    precisa = {}
    for g in st["games"].values():
        sid = ESPORTE.get(g["league"])
        if not sid: continue
        k = datetime.datetime.fromisoformat(g["kickoff"])
        if agora < k <= lim: precisa.setdefault(sid, set()).add(k.astimezone(datetime.timezone.utc).date().isoformat())
    if not precisa:
        print("rundown: nenhum jogo coberto nas próximas 36h"); return
    cache = json.load(open(J("rundown.json"))) if os.path.exists(J("rundown.json")) else {"eventos": []}
    cache["eventos"] = [e for e in cache["eventos"] if e.get("kickoff", "") >= (agora - datetime.timedelta(days=2)).isoformat()]
    gasto = {}; ult = {}; erro = None
    # futebol primeiro (mais valor), NBA/NHL/NFL depois
    for sid in sorted(precisa, key=lambda s: (s in (4, 6, 2), s)):
        for dia in sorted(precisa[sid]):
            time.sleep(1.3)        # limite do plano: 1 chamada por segundo
            d, h, code = pedir(sid, dia, key)
            h = {k.lower(): v for k, v in h.items()}
            if h.get("x-datapoints-used"): ult = h
            if code != 200 or d is None:
                erro = f"HTTP {code} no esporte {sid} dia {dia}"; print("rundown:", erro); break
            gasto[f"{sid}|{dia}"] = int(h.get("x-datapoints", 0))
            novos = [x for x in (parse_evento(e) for e in d.get("events", [])) if x]
            ids = {x["id"] for x in novos}
            cache["eventos"] = [e for e in cache["eventos"] if e["id"] not in ids] + novos
            print(f"rundown: esporte {sid} {dia}: {len(d.get('events', []))} jogos, {len(novos)} com odds, {gasto[f'{sid}|{dia}']} pontos")
            if int(h.get("x-datapoints-used", 0)) >= TETO_DIA or int(h.get("x-datapoints-monthly-used", 0)) >= TETO_MES:
                erro = "freio de gasto atingido"; break
        if erro: break
    json.dump(cache, open(J("rundown.json"), "w"), ensure_ascii=False)
    if gasto:
        uso["ultimo_dia"] = hoje
    uso["log"] = (uso["log"] + [{"dia": hoje, "pontos": sum(gasto.values()), "chamadas": len(gasto), "detalhe": gasto,
                                  "dia_usado": ult.get("x-datapoints-used"), "mes_usado": ult.get("x-datapoints-monthly-used"),
                                  "mes_restante": ult.get("x-datapoints-monthly-remaining"), "erro": erro}])[-60:]
    json.dump(uso, open(J("rundown_uso.json"), "w"), ensure_ascii=False, indent=1)
    print("rundown: total", sum(gasto.values()), "pontos em", len(gasto), "chamadas; mês usado:", ult.get("x-datapoints-monthly-used"))

if __name__ == "__main__":
    run()
