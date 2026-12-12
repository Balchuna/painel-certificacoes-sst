from datetime import date
from pathlib import Path
import pytest
from scripts.limpar_dados import ler_data, DataInvalida


@pytest.mark.parametrize("numero,esperado", [(46037.60416666666,date(2026,1,15)),(61,date(1900,3,1)),(45000,date(2023,3,15)),(2958465,date.max)])
def test_serial_excel(numero, esperado):
    assert ler_data(numero) == esperado


@pytest.mark.parametrize("valor", [60, 0, "45000", 2958466, True])
def test_serial_invalido(valor):
    with pytest.raises(DataInvalida):
        ler_data(valor)


def test_contrato_m_publicado():
    raiz=Path(__file__).resolve().parents[1]
    for f in ["powerquery/fn_LerData.m","powerbi/PainelSST.SemanticModel/definition/expressions.tmdl"]:
        codigo=(raiz/f).read_text(encoding="utf8")
        assert "valor >= 61 and valor < 2958466" in codigo
        assert "Date.AddDays(#date(1899, 12, 30), Number.RoundDown(valor))" in codigo
