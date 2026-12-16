"""Confere a consistência interna dos indicadores do relatório de desempenho da IA (edição 01)."""
import csv
import unittest
from pathlib import Path

CSV = Path(__file__).parent.parent / "relatorios" / "desempenho-ia" / "2026-12-15-indicadores.csv"


def carregar():
    dados = {}
    with CSV.open(encoding="utf-8-sig", newline="") as f:
        for linha in csv.DictReader(f, delimiter=";"):
            chave = (linha["Período de 2026"], linha["Grupo"], linha["Indicador"])
            num = lambda s: float(s.replace(",", ".")) if s else None
            dados[chave] = (num(linha["Valor"]), num(linha["Base para percentual"]), num(linha["Percentual (%)"]))
    return dados


class IndicadoresIA(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = carregar()

    def test_dois_periodos_e_total(self):
        periodos = {k[0] for k in self.d}
        self.assertEqual(periodos, {"14/11 a 14/12", "15/10 a 14/11"})
        self.assertIn(("14/11 a 14/12", "Total", "Conversas com IA principal"), self.d)

    def test_percentual_e_valor_sobre_base(self):
        conferidos = 0
        for chave, (valor, base, pct) in self.d.items():
            if base and pct is not None:
                self.assertAlmostEqual(valor / base * 100, pct, delta=0.01, msg=str(chave))
                conferidos += 1
        self.assertGreater(conferidos, 200)

    def test_faixas_de_nota_somam_as_avaliacoes_elegiveis(self):
        faixas = ["0 a 4", "5 a 6", "7 a 8", "9 a 10"]
        checados = 0
        for (p, g, i), (elegiveis, _, _) in self.d.items():
            if i != "Conversas com avaliação elegível":
                continue
            soma = sum(self.d[(p, g, f"Nota de {f}")][0] for f in faixas)
            self.assertEqual(soma, elegiveis, msg=f"{p} {g}")
            checados += 1
        self.assertGreaterEqual(checados, 14)

    def test_repasses_se_dividem_em_tres_desfechos(self):
        desfechos = [
            "Resposta humana em até 24 horas após repasse",
            "Resposta humana após 24 horas até o corte",
            "Sem resposta humana até o corte após repasse",
        ]
        checados = 0
        for (p, g, i), (repasses, _, _) in self.d.items():
            if i != "Repasses com 24 horas de observação":
                continue
            soma = sum(self.d[(p, g, x)][0] for x in desfechos)
            self.assertEqual(soma, repasses, msg=f"{p} {g}")
            checados += 1
        self.assertGreaterEqual(checados, 14)

    def test_nota_media_dentro_da_escala(self):
        for (p, g, i), (valor, _, _) in self.d.items():
            if i == "Nota automática média":
                self.assertTrue(0 <= valor <= 10, msg=f"{p} {g}")


if __name__ == "__main__":
    unittest.main()
