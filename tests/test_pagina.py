"""A página publicada precisa ser a que o código gera, com os números do gabarito."""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

import painel_web  # noqa: E402


def test_pagina_publicada_esta_atualizada():
    assert (RAIZ / "docs/index.html").read_text(encoding="utf-8") == painel_web.montar()


def test_pagina_nao_publica_nomes():
    html = painel_web.montar()
    with (RAIZ / "data/limpa/dim_funcionario.csv").open(encoding="utf-8") as arquivo:
        nomes = [linha.split(",")[1] for linha in arquivo][1:]
    assert not [n for n in nomes if n in html]


def test_conformidade_so_cai_sem_renovacao():
    dados = painel_web.montar_dados()
    curva = [painel_web.conformidade(dados, d) for d in range(0, 366, 5)]
    assert curva == sorted(curva, reverse=True)
