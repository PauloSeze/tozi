import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "relatorios" / "retomada"))
import retomada as r  # noqa: E402


def ag(total=100, hand=50, missing=10, h2=20, h24=35, score=8.0, evaluated=90, high=45, median=30.0,
       fast=80, timed=95, returned=70, due=90, medianH=60.0):
    return dict(total=total, hand=hand, missing=missing, h2=h2, h24=h24, score=score, evaluated=evaluated,
                high=high, median=median, fast=fast, timed=timed, returned=returned, due=due, medianH=medianH)


def area(people=100, linked=20, opened=10, visit=2, proposal=1, won=1, lost=5, within=8, mature=80):
    return dict(people=people, linked=linked, opened=opened, visit=visit, proposal=proposal, won=won,
                lost=lost, within=within, mature=mature)


def atual():
    casos = [
        dict(id=1, area="Locação", topic="a", group="Retomada", changes={}, blocked=False),
        dict(id=2, area="Vendas", topic="b", group="Retomada", changes={}, blocked=False),
        dict(id=3, area="Vendas", topic="c", group="Retomada", changes={"Contact": "x"}, blocked=False),
        dict(id=4, area="Vendas", topic="d", group="Retomada", changes={"User": "x", "Contact": "y"}, blocked=False),
        dict(id=5, area="Vendas", topic="e", group="Retomada", changes={}, blocked=True),
        dict(id=6, area="Operação", topic="f", group="Excluído", changes={}, blocked=False),
        dict(id=7, area="Administrativo", topic="g", group="Conferência", changes={}, blocked=False),
        dict(id=8, area="Captação", topic="h", group="Retomada", changes={}, blocked=False),
    ]
    return dict(stamp="2026-12-15T22:07", cases=casos, current=dict(
        start="2026-11-14T22:41:00", end="2026-12-14T22:41:00",
        agents={"Júlia": ag(), "Bruna": ag(score=7.5), "Clara": ag()},
        areas={"Vendas": area(), "Locação": area(people=200)},
        campaigns=[dict(source="Facebook", people=10, linked=3, opened=1),
                   dict(source="Facebook", people=5, linked=1, opened=0),
                   dict(source="Site", people=7, linked=2, opened=2)]))


class Priorizacao(unittest.TestCase):
    def test_bloqueado_e_excluido_ficam_fora(self):
        ids = [c["id"] for c in r.priorizar(atual()["cases"])]
        self.assertNotIn(5, ids)
        self.assertNotIn(6, ids)
        self.assertEqual(len(ids), 6)

    def test_cliente_que_voltou_sem_resposta_e_o_primeiro(self):
        fila = r.priorizar(atual()["cases"])
        self.assertEqual(fila[0]["id"], 3)
        self.assertEqual(fila[0]["tier"], "Urgente")

    def test_equipe_ja_falou_desce_para_o_fim_com_conferencia(self):
        fila = r.priorizar(atual()["cases"])
        self.assertEqual({c["id"] for c in fila[-2:]}, {4, 7})
        self.assertTrue(all(c["tier"] == "Em andamento ou conferência" for c in fila[-2:]))

    def test_vendas_e_captacao_antes_de_locacao_e_empate_pela_conversa_mais_recente(self):
        ordem = [c["id"] for c in r.priorizar(atual()["cases"])]
        self.assertEqual(ordem[:4], [3, 8, 2, 1])

    def test_ordem_nao_depende_da_ordem_de_entrada(self):
        casos = atual()["cases"]
        self.assertEqual(r.priorizar(casos), r.priorizar(list(reversed(casos))))


class Responsabilidade(unittest.TestCase):
    def test_ia_e_equipe_ficam_em_blocos_separados(self):
        v = r.por_responsabilidade(atual())["Vendas"]
        self.assertEqual(v["ia"]["nome"], "Júlia")
        self.assertEqual(v["ia"]["nota_alta"], 50.0)
        self.assertEqual(v["ia"]["ate_60s"], round(100 * 80 / 95, 1))
        self.assertEqual(v["repasse"]["sem_resposta_pct"], 20.0)
        self.assertEqual(v["repasse"]["ate_24h"], 70.0)
        self.assertEqual(v["negocios"]["com_negocio"], 20)
        self.assertNotIn("sem_resposta", v["ia"])

    def test_locacao_usa_a_bruna(self):
        self.assertEqual(r.por_responsabilidade(atual())["Locação"]["ia"]["nota"], 7.5)

    def test_marketing_soma_campanhas_por_origem(self):
        o = r.por_responsabilidade(atual())["Marketing"]["origens"]
        self.assertEqual(o["Facebook"], dict(contatos=15, com_negocio=4, abertos=1))
        self.assertEqual(o["Site"]["contatos"], 7)

    def test_base_zero_nao_quebra(self):
        self.assertIsNone(r.pct(3, 0))


class Painel(unittest.TestCase):
    def test_html_tem_as_duas_secoes_e_links(self):
        h = r.renderizar(atual())
        self.assertIn("1. Oportunidades de retomada", h)
        self.assertIn("2. Desempenho por responsabilidade", h)
        self.assertIn("conversations/3\"", h)
        self.assertIn("2 caso(s) fora da fila", h)
        self.assertNotIn("conversations/5\"", h)

    def test_datas_em_formato_brasileiro(self):
        h = r.renderizar(atual())
        self.assertIn("15/12/2026 22:07", h)
        self.assertIn("14/11/2026 a 14/12/2026", h)

    def test_texto_do_caso_e_escapado(self):
        a = atual()
        a["cases"][0]["topic"] = "<script>x</script>"
        self.assertNotIn("<script>x", r.renderizar(a))


if __name__ == "__main__":
    unittest.main()
