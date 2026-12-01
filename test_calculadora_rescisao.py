import unittest
from datetime import date
from decimal import Decimal

from calculadora_rescisao import DadosDemissao, calcular_rescisao


class TestCalculadoraRescisao(unittest.TestCase):
    def dados_base(self) -> DadosDemissao:
        return DadosDemissao(
            salario=Decimal("3000"),
            data_admissao=date(2024, 1, 1),
            data_demissao=date(2026, 6, 15),
            dias_trabalhados_mes=15,
        )

    def test_calcula_componentes_basicos(self) -> None:
        resultado = calcular_rescisao(self.dados_base())
        self.assertEqual(resultado["saldo_salario"], Decimal("1500.00"))
        self.assertEqual(resultado["decimo_terceiro"], Decimal("1500.00"))

    def test_calcula_ferias_e_um_terco(self) -> None:
        dados = DadosDemissao(
            salario=Decimal("1200"),
            data_admissao=date(2025, 1, 1),
            data_demissao=date(2026, 1, 1),
            dias_trabalhados_mes=1,
            periodo_vacacoes_vencidas=1,
            ferias_proporcionais_meses=12,
        )
        resultado = calcular_rescisao(dados)
        self.assertEqual(resultado["ferias"], Decimal("1300.00"))
        self.assertEqual(resultado["um_terco_ferias"], Decimal("433.33"))

    def test_calcula_multa_fgts(self) -> None:
        dados = DadosDemissao(
            salario=Decimal("2000"),
            data_admissao=date(2025, 1, 1),
            data_demissao=date(2025, 12, 31),
            dias_trabalhados_mes=10,
            saldo_fgts=Decimal("10000"),
        )
        resultado = calcular_rescisao(dados)
        self.assertEqual(resultado["multa_fgts_40"], Decimal("4000.00"))

    def test_aviso_indenizado(self) -> None:
        dados = DadosDemissao(
            salario=Decimal("3000"),
            data_admissao=date(2024, 1, 1),
            data_demissao=date(2026, 1, 1),
            dias_trabalhados_mes=10,
            aviso_previsto="indenizado",
        )
        resultado = calcular_rescisao(dados)
        self.assertEqual(resultado["aviso_dias"], Decimal("36"))
        self.assertEqual(resultado["aviso_previo"], Decimal("3600.00"))

    def test_rejeita_data_invalida(self) -> None:
        dados = DadosDemissao(
            salario=Decimal("3000"),
            data_admissao=date(2026, 1, 1),
            data_demissao=date(2025, 1, 1),
            dias_trabalhados_mes=10,
        )
        with self.assertRaises(ValueError):
            calcular_rescisao(dados)


if __name__ == "__main__":
    unittest.main()
