"""Gera os SVGs do perfil: varredura de contribuições e painel."""
import datetime as dt, json, os, urllib.request
from html import escape

USER = "tatucode"
BG, CARD, LINE, TXT, MUTED = "#0d0914", "#150f22", "#2e2148", "#ede7f6", "#9d8cbd"
ROXO, LILAS, ALERTA = "#8b5cf6", "#d8b4fe", "#f0abfc"
NIVEL = ["#1c1530", "#3b2670", "#5b34a8", "#8b5cf6", "#c4a1ff"]
MONO = "font-family=\"ui-monospace,SFMono-Regular,Consolas,monospace\""

QUERY = """query($u:String!){user(login:$u){
 contributionsCollection{contributionCalendar{totalContributions
  weeks{contributionDays{date contributionCount weekday}}}}
 repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){totalCount
  nodes{name languages(first:10){edges{size node{name}}}}}}}"""

def buscar():
    token = os.getenv("GH_TOKEN")
    if not token:
        return None
    req = urllib.request.Request("https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"u": USER}}).encode(),
        {"Authorization": f"bearer {token}"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(data["errors"])
    return data["data"]["user"]

def texto(x, y, t, cor=TXT, tam=13, extra=""):
    return f'<text x="{x}" y="{y}" fill="{cor}" font-size="{tam}" {MONO} {extra}>{escape(str(t))}</text>'

def janela(w, h, titulo, corpo):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}">'
            f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="12" fill="{BG}" stroke="{LINE}"/>'
            f'<circle cx="20" cy="20" r="5" fill="{ALERTA}"/><circle cx="36" cy="20" r="5" fill="{ROXO}"/>'
            f'<circle cx="52" cy="20" r="5" fill="{LINE}"/>{texto(70, 24, titulo, MUTED, 12)}'
            f'<line x1="1" y1="38" x2="{w-1}" y2="38" stroke="{LINE}"/>{corpo}</svg>')

def varredura(user):
    W, H, X0, Y0, P, DUR = 860, 210, 34, 56, 15, 8
    if user:
        cal = user["contributionsCollection"]["contributionCalendar"]
        semanas = cal["weeks"][-53:]
        dias = [d for s in semanas for d in s["contributionDays"]]
        ativos = sum(d["contributionCount"] > 0 for d in dias)
        rodape = f'[+] {len(dias)} hosts varridos | {ativos} ativos | {cal["totalContributions"]} eventos detectados'
    else:
        semanas = [{"contributionDays": [{"weekday": d, "contributionCount": 0} for d in range(7)]} for _ in range(53)]
        rodape = "[*] aguardando o primeiro scan..."
    maior = max([d["contributionCount"] for s in semanas for d in s["contributionDays"]] + [1])
    largura = len(semanas) * P
    out = []
    for i, s in enumerate(semanas):
        atraso = DUR * i / len(semanas)
        for d in s["contributionDays"]:
            n = d["contributionCount"]
            nivel = 0 if n == 0 else min(4, 1 + int(3 * n / maior))
            x, y = X0 + i * P, Y0 + d["weekday"] * P
            anim = ""
            if n:
                anim = (f'<animate attributeName="fill" values="#ffffff;{ALERTA};{NIVEL[nivel]};{NIVEL[nivel]}" '
                        f'keyTimes="0;0.05;0.15;1" dur="{DUR}s" begin="{atraso:.2f}s" repeatCount="indefinite"/>')
            out.append(f'<rect x="{x}" y="{y}" width="12" height="12" rx="3" fill="{NIVEL[nivel]}">{anim}</rect>')
    out.append(f'<rect y="{Y0-6}" width="2" height="{7*P+9}" fill="{LILAS}">'
               f'<animate attributeName="x" from="{X0}" to="{X0+largura}" dur="{DUR}s" repeatCount="indefinite"/></rect>')
    out.append(texto(X0, H - 20, rodape, LILAS))
    return janela(W, H, "tatucode@kali: ~/threat-scan --alvo contribuicoes --periodo 1ano", "".join(out))

def sequencia(dias):
    atual = melhor = corrida = 0
    for d in dias:
        corrida = corrida + 1 if d["contributionCount"] else 0
        melhor = max(melhor, corrida)
    # o dia de hoje ainda pode estar vazio sem quebrar a sequência
    lista = dias if dias and dias[-1]["contributionCount"] else dias[:-1]
    for d in reversed(lista):
        if not d["contributionCount"]:
            break
        atual += 1
    return atual, melhor

def painel(user):
    W, H = 860, 250
    metricas, linguagens = [("eventos / ano", "--"), ("sequência atual", "--"), ("maior sequência", "--"), ("repos públicos", "--")], []
    if user:
        cal = user["contributionsCollection"]["contributionCalendar"]
        atual, melhor = sequencia([d for s in cal["weeks"] for d in s["contributionDays"]])
        repos = user["repositories"]
        metricas = [("eventos / ano", cal["totalContributions"]), ("sequência atual", f"{atual}d"),
                    ("maior sequência", f"{melhor}d"), ("repos públicos", repos["totalCount"])]
        soma = {}
        for r in repos["nodes"]:
            if r["name"].lower() == USER:
                continue
            for e in r["languages"]["edges"]:
                soma[e["node"]["name"]] = soma.get(e["node"]["name"], 0) + e["size"]
        total = sum(soma.values()) or 1
        linguagens = [(n, v / total) for n, v in sorted(soma.items(), key=lambda i: -i[1])[:4]]
    out = []
    for i, (rotulo, valor) in enumerate(metricas):
        x = 24 + i * 207
        out.append(f'<rect x="{x}" y="54" width="190" height="72" rx="8" fill="{CARD}" stroke="{LINE}"/>')
        out.append(texto(x + 95, 90, valor, LILAS, 26, 'text-anchor="middle" font-weight="bold"'))
        out.append(texto(x + 95, 112, rotulo, MUTED, 12, 'text-anchor="middle"'))
    out.append(texto(24, 150, "$ linguagens --top 4", MUTED, 12))
    for i, (nome, pct) in enumerate(linguagens):
        y = 168 + i * 19
        out.append(texto(24, y + 9, nome, TXT, 12))
        out.append(f'<rect x="150" y="{y}" width="610" height="10" rx="5" fill="{CARD}"/>')
        out.append(f'<rect x="150" y="{y}" width="{max(6, 610*pct):.0f}" height="10" rx="5" fill="{ROXO}"/>')
        out.append(texto(836, y + 9, f"{pct:.0%}", MUTED, 12, 'text-anchor="end"'))
    if not linguagens:
        out.append(texto(24, 182, "[*] aguardando dados", LILAS, 12))
    return janela(W, H, "tatucode@kali: ~/dashboard", "".join(out))

def banner():
    linhas = [("└─$ whoami", LILAS), ("pedro victor pereira alves  (tatucode)", TXT),
              ("└─$ cat missao.txt", LILAS), ("ethical hacking, red team e aplicações seguras", TXT),
              ("└─$ cat status.txt", LILAS), ("estudando engenharia de software | buscando a 1ª vaga em cyber", TXT)]
    out = []
    for i, (t, cor) in enumerate(linhas):
        y = 78 + i * 30
        out.append(f'<g opacity="0">{texto(40, y, t, cor, 18)}<animate attributeName="opacity" from="0" to="1" '
                   f'begin="{0.4+i*0.7:.1f}s" dur="0.3s" fill="freeze"/></g>')
    out.append(f'<rect x="40" y="248" width="11" height="20" fill="{ROXO}"><animate attributeName="opacity" '
               f'values="1;0;1" dur="1s" repeatCount="indefinite"/></rect>')
    return janela(860, 290, "tatucode@kali: ~", "".join(out))

if __name__ == "__main__":
    user = buscar()
    os.makedirs("assets", exist_ok=True)
    for nome, svg in [("banner", banner()), ("scan", varredura(user)), ("dashboard", painel(user))]:
        with open(f"assets/{nome}.svg", "w", encoding="utf-8") as f:
            f.write(svg)
