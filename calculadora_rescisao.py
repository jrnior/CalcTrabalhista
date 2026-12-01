from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import Iterable
import argparse


CENT = Decimal("0.01")


def dinheiro(valor: Decimal) -> Decimal:
    return valor.quantize(CENT, rounding=ROUND_HALF_UP)


def dividir(valor: Decimal, divisor: int) -> Decimal:
    if divisor <= 0:
        raise ValueError("O divisor deve ser maior que zero.")
    return valor / Decimal(divisor)


@dataclass(frozen=True)
class DadosDemissao:
    salario: Decimal
    data_admissao: date
    data_demissao: date
    dias_trabalhados_mes: int
    saldo_fgts: Decimal = Decimal("0")
    aviso_previsto: str = "nenhum"
    periodo_vacacoes_vencidas: int = 0
    ferias_proporcionais_meses: int = 0
    horas_extras_medias_mensais: Decimal = Decimal("0")


def mes_referencia(data: date) -> int:
    if data.day == 31:
        return 31
    if data.month == 2:
        return 28
    if data.month in (4, 6, 9, 11):
        return 30
    return 31


def calcular_aviso_previo(dados: DadosDemissao) -> tuple[int, Decimal]:
    if dados.aviso_previsto == "nenhum":
        return 0, Decimal("0")

    tempo_dias = (dados.data_demissao - dados.data_admissao).days
    anos_completos = tempo_dias // 365
    dias = min(30 + (3 * anos_completos), 90)
    valor = dados.salario * Decimal(dias) / Decimal(30)
    return dias, dinheiro(valor)


def calcular_13_proporcional(dados: DadosDemissao) -> Decimal:
    meses = dados.data_demissao.month
    if dados.data_demissao.month == 12:
        meses = 12
    meses = min(meses, 12)
    return dividir(dados.salario, 12) * Decimal(meses)


def calcular_ferias(dados: DadosDemissao) -> tuple[Decimal, Decimal]:
    vencidas = dividir(dados.salario, 12) * Decimal(dados.periodo_vacacoes_vencidas)
    proporcional_meses = min(dados.ferias_proporcionais_meses, 12)
    proporcionais = dividir(dados.salario, 12) * Decimal(proporcional_meses)
    valor = vencidas + proporcionais
    um_terco = dividir(valor, 3)
    return dinheiro(valor), dinheiro(um_terco)


def calcular_rescisao(dados: DadosDemissao) -> dict[str, Decimal]:
    if dados.data_demissao <= dados.data_admissao:
        raise ValueError("A data da demissão deve ser posterior à admissão.")
    if dados.salario <= 0:
        raise ValueError("O salário deve ser maior que zero.")
    if not 1 <= dados.dias_trabalhados_mes <= mes_referencia(dados.data_demissao):
        raise ValueError("Os dias trabalhados no mês são inválidos.")
    if dados.aviso_previsto not in ("nenhum", "trabalhado", "indenizado"):
        raise ValueError("Tipo de aviso prévio inválido.")

    saldo = dividir(dados.salario, 30) * Decimal(dados.dias_trabalhados_mes)
    saldo = dinheiro(saldo)

    horas_extras = dinheiro(dados.horas_extras_medias_mensais)

    decimo_terceiro = dinheiro(calcular_13_proporcional(dados))
    ferias, um_terco_ferias = calcular_ferias(dados)
    aviso_dias, aviso_valor = calcular_aviso_previo(dados)
    multa_fgts = dinheiro(dados.saldo_fgts * Decimal("0.40"))

    aviso_sem_desconto = dados.aviso_previsto != "trabalhado"
    aviso_total = aviso_valor if aviso_sem_desconto else Decimal("0")

    total = (
        saldo
        + horas_extras
        + decimo_terceiro
        + ferias
        + um_terco_ferias
        + aviso_total
        + multa_fgts
    )

    return {
        "saldo_salario": saldo,
        "horas_extras": horas_extras,
        "decimo_terceiro": decimo_terceiro,
        "ferias": ferias,
        "um_terco_ferias": um_terco_ferias,
        "aviso_dias": Decimal(aviso_dias),
        "aviso_previo": aviso_total,
        "multa_fgts_40": multa_fgts,
        "total_estimated": dinheiro(total),
    }


def input_decimal(prompt: str, default: str = "0") -> Decimal:
    texto = input(f"{prompt} [{default}]: ").strip() or default
    texto = texto.replace("R$", "").replace(".", "").replace(",", ".").strip()
    return Decimal(texto)


def input_data(prompt: str) -> date:
    texto = input(f"{prompt} (DD/MM/AAAA): ").strip()
    partes = texto.split("/")
    if len(partes) != 3:
        raise ValueError("Data inválida.")
    dia, mes, ano = (int(parte) for parte in partes)
    return date(ano, mes, dia)


def parse_decimal(valor: str) -> Decimal:
    valor = valor.replace("R$", "").replace(".", "").replace(",", ".").strip()
    return Decimal(valor)


def parse_data(valor: str) -> date:
    dia, mes, ano = (int(parte) for parte in valor.split("/"))
    return date(ano, mes, dia)


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Calcula uma estimativa de rescisão por demissão sem justa causa."
    )
    parser.add_argument("--salario", type=parse_decimal)
    parser.add_argument("--admissao", type=parse_data)
    parser.add_argument("--demissao", type=parse_data)
    parser.add_argument("--dias-mes", type=int)
    parser.add_argument("--fgts", type=parse_decimal, default=Decimal("0"))
    parser.add_argument(
        "--aviso",
        choices=("nenhum", "trabalhado", "indenizado"),
        default="nenhum",
    )
    parser.add_argument("--ferias-vencidas", type=int, default=0)
    parser.add_argument("--ferias-proporcionais", type=int, default=0)
    parser.add_argument("--horas-extras", type=parse_decimal, default=Decimal("0"))
    return parser


def dados_interativos() -> DadosDemissao:
    print("Calculadora de rescisão - demissão sem justa causa\n")
    salario = input_decimal("Salário bruto mensal")
    admissao = input_data("Data de admissão")
    demissao = input_data("Data da demissão")
    dias_mes = int(input("Dias trabalhados no mês da demissão [0]: ").strip() or "0")
    fgts = input_decimal("Saldo total do FGTS", "0")
    print("Aviso prévio: nenhum, trabalhado ou indenizado")
    aviso = input("Tipo de aviso prévio [nenhum]: ").strip().lower() or "nenhum"
    ferias_vencidas = int(
        input("Quantos períodos de férias vencidas foram vendidos? [0]: ").strip() or "0"
    )
    ferias_proporcionais = int(
        input("Meses de férias proporcionais [0]: ").strip() or "0"
    )
    horas_extras = input_decimal("Valor médio mensal de horas extras", "0")
    return DadosDemissao(
        salario=salario,
        data_admissao=admissao,
        data_demissao=demissao,
        dias_trabalhados_mes=dias_mes,
        saldo_fgts=fgts,
        aviso_previsto=aviso,
        periodo_vacacoes_vencidas=ferias_vencidas,
        ferias_proporcionais_meses=ferias_proporcionais,
        horas_extras_medias_mensais=horas_extras,
    )


def mostrar_resultado(dados: DadosDemissao, valores: dict[str, Decimal]) -> None:
    print("\nDetalhamento da estimativa")
    etiquetas = (
        ("saldo_salario", "Saldo de salário"),
        ("horas_extras", "Horas extras"),
        ("decimo_terceiro", "13º salário proporcional"),
        ("ferias", "Férias vencidas/proporcionais"),
        ("um_terco_ferias", "Adicional de 1/3 sobre férias"),
        ("aviso_previo", "Aviso prévio"),
        ("multa_fgts_40", "Multa rescisória do FGTS (40%)"),
    )
    for chave, etiqueta in etiquetas:
        print(f"{etiqueta}: R$ {dinheiro(valores[chave])}")
    if valores["aviso_dias"] > 0:
        print(f"Dias de aviso prévio calculados: {int(valores['aviso_dias'])}")
    print("-" * 45)
    print(f"Total estimado: R$ {dinheiro(valores['total_estimated'])}")
    print("\nObservação: estimativa. Descontos como INSS e IRRF")
    print("devem ser aplicados conforme a folha de pagamento.")


def executar(args: argparse.Namespace) -> None:
    if args.salario is None:
        dados = dados_interativos()
    else:
        obrigatorios = (args.admissao, args.demissao, args.dias_mes)
        if any(valor is None for valor in obrigatorios):
            raise ValueError("No modo --salario, informe admissão, demissão e dias-mes.")
        dados = DadosDemissao(
            salario=args.salario,
            data_admissao=args.admissao,
            data_demissao=args.demissao,
            dias_trabalhados_mes=args.dias_mes,
            saldo_fgts=args.fgts,
            aviso_previsto=args.aviso,
            periodo_vacacoes_vencidas=args.ferias_vencidas,
            ferias_proporcionais_meses=args.ferias_proporcionais,
            horas_extras_medias_mensais=args.horas_extras,
        )

    resultado = calcular_rescisao(dados)
    mostrar_resultado(dados, resultado)


def main() -> None:
    parser = construir_parser()
    args = parser.parse_args()
    try:
        executar(args)
    except (ValueError, ArithmeticError) as erro:
        parser.exit(1, f"Erro: {erro}\n")


if __name__ == "__main__":
    main()
