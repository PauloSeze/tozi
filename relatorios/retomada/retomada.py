"""Oportunidades de retomada priorizadas e desempenho por responsabilidade (Tozi).

Lê o `dados/atual.json` do monitoramento diário (spx-os) e gera um painel HTML autocontido.
O PDF sai do mesmo HTML (ver `gerar_pdf.js`). Nada de cliente fica neste repositório: a entrada
e a saída ficam fora dele e os testes usam dados sintéticos. Nenhum envio, nenhuma chamada de rede.

Uso:
    python -X utf8 retomada.py <atual.json> <saida.html>
"""
import html
import json
import sys

LINK = "https://tozi.chatspx.app/app/accounts/6/conversations/{}"

# Quem responde por cada frente. Pessoas não entram: o repositório é público.
RESPONSABILIDADES = ["Vendas", "Locação", "Captação", "Administrativo", "Marketing"]

# Que IA atende qual frente. Clara faz o pré-atendimento e não pertence a uma só.
IA_POR_FRENTE = {"Júlia": "Vendas", "Bruna": "Locação", "Clara": "Pré-atendimento"}

PESO_AREA = {"Vendas": 3, "Captação": 3, "Misto": 3, "Locação": 2, "Administrativo": 1}
TIERS = [(5, "Urgente", "cliente voltou a falar e a equipe não respondeu"),
         (3, "Alta", "frente de maior valor, sem movimento da equipe"),
         (2, "Média", "locação, sem movimento da equipe"),
         (0, "Em andamento ou conferência", "a equipe já falou, ou é só conferir cadastro e contrato")]


def classificar(caso):
    """Devolve (pontos, motivo) ou None quando o caso não deve ser contatado."""
    if caso.get("blocked") or caso.get("group") == "Excluído":
        return None
    mudancas = caso.get("changes") or {}
    pontos = PESO_AREA.get(caso.get("area"), 1)
    if caso.get("group") == "Conferência":
        return 0, "conferir cadastro ou contrato antes de qualquer contato"
    if mudancas.get("User"):
        return 0, "a equipe já falou depois do envio de 15/12"
    if mudancas.get("Contact"):
        return pontos + 2, "o cliente voltou a falar e ninguém respondeu"
    return pontos, "sem fala nova desde o envio de 15/12"


def priorizar(casos):
    """Lista ordenada (mais urgente primeiro). Empate: conversa mais recente (id maior) vem antes."""
    fila = []
    for c in casos:
        r = classificar(c)
        if r is None:
            continue
        pontos, motivo = r
        tier = next(nome for minimo, nome, _ in TIERS if pontos >= minimo)
        fila.append(dict(c, pontos=pontos, tier=tier, motivo=motivo))
    fila.sort(key=lambda x: (-x["pontos"], -x["id"]))
    return fila


def pct(parte, base):
    return None if not base else round(100 * parte / base, 1)


def bloco_ia(ag):
    """Só o que a IA controla: nota, velocidade da primeira resposta, retorno do cliente."""
    return dict(conversas=ag["total"], nota=ag["score"], nota_alta=pct(ag["high"], ag["evaluated"]),
                mediana_s=ag["median"], ate_60s=pct(ag["fast"], ag["timed"]),
                cliente_voltou=pct(ag["returned"], ag["due"]))


def bloco_equipe_repasse(ag):
    """O que acontece depois que a IA passa a conversa: resposta humana ao repasse."""
    return dict(repasses=ag["hand"], sem_resposta=ag["missing"], sem_resposta_pct=pct(ag["missing"], ag["hand"]),
                ate_2h=pct(ag["h2"], ag["hand"]), ate_24h=pct(ag["h24"], ag["hand"]),
                mediana_h=ag["medianH"])


def por_responsabilidade(atual):
    """Uma linha por responsabilidade, com IA e operação em colunas separadas."""
    atual_p = atual["current"]
    agentes = atual_p["agents"]
    areas = atual_p["areas"]
    saida = {}
    for frente in ("Vendas", "Locação"):
        ia_nome = next(n for n, f in IA_POR_FRENTE.items() if f == frente)
        ag = agentes.get(ia_nome)
        a = areas.get(frente)
        saida[frente] = dict(
            ia=dict(nome=ia_nome, **bloco_ia(ag)) if ag else None,
            repasse=bloco_equipe_repasse(ag) if ag else None,
            negocios=dict(contatos=a["people"], com_negocio=a["linked"], abertos=a["opened"], visitas=a["visit"],
                          propostas=a["proposal"], ganhos=a["won"], perdidos=a["lost"],
                          negocio_em_7d=pct(a["within"], a["mature"])) if a else None)
    origens = {}
    for c in atual_p["campaigns"]:
        o = origens.setdefault(c["source"], dict(contatos=0, com_negocio=0, abertos=0))
        o["contatos"] += c["people"]
        o["com_negocio"] += c["linked"]
        o["abertos"] += c["opened"]
    saida["Marketing"] = dict(origens=origens)
    return saida


def data_br(iso):
    """'2026-12-15T22:07' -> '15/12/2026 22:07'; só a data quando não há hora."""
    d, _, h = iso.partition("T")
    a, m, dia = d.split("-")
    return f"{dia}/{m}/{a}" + (f" {h[:5]}" if h else "")


def esc(x):
    return html.escape("" if x is None else str(x))


def num(x, suf=""):
    return "—" if x is None else f"{x:g}".replace(".", ",") + suf


CSS = """body{font:14px/1.45 system-ui,sans-serif;margin:24px;color:#1c1c1c}h1{font-size:22px;margin:0}h2{font-size:17px;margin:28px 0 6px;
border-bottom:2px solid #d89a1b;padding-bottom:3px}table{border-collapse:collapse;width:100%;margin:8px 0}th,td{border:1px solid #ccc;
padding:4px 7px;text-align:left;vertical-align:top}th{background:#f3efe6}.muted{color:#555;font-size:12px}.urg{background:#fde7e4}
.alta{background:#fff3d6}.nota{background:#eef5ff;padding:8px;border-radius:4px;margin:8px 0}@media print{.nova-pagina{break-before:page}body{margin:0}h2{break-after:avoid}tr{break-inside:avoid}}"""


def tabela(cabecalho, linhas):
    cab = "".join(f"<th>{esc(c)}</th>" for c in cabecalho)
    corpo = "".join("<tr" + (f' class="{cls}"' if cls else "") + ">" + "".join(f"<td>{c}</td>" for c in cels) + "</tr>"
                    for cls, cels in linhas)
    return f"<table><tr>{cab}</tr>{corpo}</table>"


def renderizar(atual):
    fila = priorizar(atual["cases"])
    resp = por_responsabilidade(atual)
    periodo = f'{data_br(atual["current"]["start"][:10])} a {data_br(atual["current"]["end"][:10])}'
    partes = [f"<!doctype html><html lang='pt-BR'><meta charset='utf-8'><title>Tozi — retomadas e desempenho</title><style>{CSS}</style><body>",
              "<h1>Tozi — oportunidades de retomada e desempenho por responsabilidade</h1>",
              f'<p class="muted">Consulta de {esc(data_br(atual["stamp"]))} · período de desempenho {esc(periodo)}. Só leitura: nada foi enviado a ninguém.</p>']

    partes.append("<h2>1. Oportunidades de retomada, da mais urgente para a menos</h2>")
    legenda = "".join(f"<li><b>{n}</b>: {esc(d)}</li>" for _, n, d in TIERS)
    partes.append(f'<div class="nota">Critério (sem ler o texto das conversas): frente de maior valor sobe; cliente que voltou e '
                  f'ficou sem resposta sobe mais; quem a equipe já atendeu desce. Dentro do mesmo nível vem antes a conversa mais recente (cliente mais quente). Quem pediu para não ser contatado fica de fora.<ul>{legenda}</ul></div>')
    linhas = []
    for i, c in enumerate(fila, 1):
        cls = "urg" if c["tier"] == "Urgente" else "alta" if c["tier"] == "Alta" else ""
        linhas.append((cls, [i, esc(c["tier"]), esc(c["area"]), esc(c["topic"]), esc(c["motivo"]),
                             f'<a href="{LINK.format(c["id"])}">#{c["id"]}</a>']))
    partes.append(tabela(["#", "Prioridade", "Frente", "O que fazer", "Por quê", "Conversa"], linhas))
    fora = len(atual["cases"]) - len(fila)
    if fora:
        partes.append(f'<p class="muted">{fora} caso(s) fora da fila: pediram para não ser contatados ou foram excluídos na conferência.</p>')

    partes.append('<h2 class="nova-pagina">2. Desempenho por responsabilidade</h2>')
    partes.append('<p class="muted">A IA e a operação aparecem separadas de propósito: a nota e a velocidade da primeira resposta são da IA; '
                  'o que acontece depois do repasse e o andamento do negócio no Vista são da equipe. Negócio aberto depois da IA não prova '
                  'que a IA vendeu: é avanço comercial observado.</p>')
    linhas = []
    for f in ("Vendas", "Locação"):
        r = resp[f]
        ia, rp, ng = r["ia"], r["repasse"], r["negocios"]
        linhas.append(("", [f"<b>{f}</b>", f'{esc(ia["nome"])}: nota {num(ia["nota"])}, {num(ia["nota_alta"], "%")} com 9 ou 10; '
                            f'primeira resposta mediana {num(ia["mediana_s"], " s")}, {num(ia["ate_60s"], "%")} em até 60 s' if ia else "—",
                            f'{rp["repasses"]} repasses · {rp["sem_resposta"]} sem resposta ({num(rp["sem_resposta_pct"], "%")}) · '
                            f'{num(rp["ate_2h"], "%")} em até 2 h · {num(rp["ate_24h"], "%")} em até 24 h' if rp else "—",
                            f'{ng["contatos"]} contatos · {ng["com_negocio"]} com negócio · {ng["abertos"]} abertos · {ng["visitas"]} visitas · '
                            f'{ng["propostas"]} propostas · {ng["ganhos"]} ganhos' if ng else "—"]))
    partes.append(tabela(["Responsabilidade", "IA (o que ela controla)", "Equipe: resposta ao repasse", "Equipe: negócio no Vista"], linhas))

    mk = resp["Marketing"]["origens"]
    partes.append("<h3>Marketing: por origem do contato</h3>")
    partes.append(tabela(["Origem", "Contatos", "Com negócio no Vista", "Negócios abertos"],
                         [("", [esc(o), v["contatos"], v["com_negocio"], v["abertos"]])
                          for o, v in sorted(mk.items(), key=lambda kv: -kv[1]["contatos"])]))
    partes.append('<p class="muted">Captação e Administrativo entram só na lista de oportunidades: o Vista não separa esses negócios por carteira '
                  'neste levantamento, então não há indicador de desempenho para eles.</p>')
    partes.append("</body></html>")
    return "".join(partes)


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    with open(argv[1], encoding="utf-8") as f:
        atual = json.load(f)
    with open(argv[2], "w", encoding="utf-8") as f:
        f.write(renderizar(atual))
    print(f"painel gerado: {argv[2]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
