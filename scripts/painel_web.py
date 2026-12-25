"""Gera a página interativa docs/index.html a partir do mesmo SQL do gabarito.

A página recebe um item por pessoa e treinamento obrigatório, sem nomes.
Se a contagem dela não bater com sql/gabarito, a geração para.
"""
import csv
import json
import sqlite3
from datetime import date
from html import escape
from pathlib import Path

from gerar_gabarito import ORDEM_DE_CARGA, carregar_csv
from limpar_dados import DataInvalida, ler_data

ROOT = Path(__file__).resolve().parents[1]
AQUI = Path(__file__).parent
ORDEM = ["NR01", "NR06", "NR18", "NR35", "ASO"]


def rows(name):
    with (ROOT / "sql/gabarito" / name).open(encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def consultar():
    """Itens obrigatórios das pessoas ativas, direto da view do gabarito."""
    banco = sqlite3.connect(":memory:")
    banco.executescript((ROOT / "sql/01_tabelas.sql").read_text(encoding="utf-8"))
    for tabela in ORDEM_DE_CARGA:
        carregar_csv(banco, tabela, ROOT / "data/limpa" / f"{tabela}.csv")
    banco.executescript((ROOT / "sql/02_views.sql").read_text(encoding="utf-8"))
    itens = banco.execute(
        """SELECT matricula, funcao, equipe, treinamento, data_emissao IS NOT NULL,
                  dias_para_vencer, pendente
           FROM vw_status_item WHERE obrigatorio = 1 ORDER BY matricula, treinamento"""
    ).fetchall()
    cursos = {c: (n, v) for c, n, v in banco.execute("SELECT codigo, nome, validade_meses FROM dim_treinamento")}
    banco.close()
    return itens, cursos


def funcao_legivel(nome):
    return nome.capitalize().replace("Aj. de", "Ajudante de").replace("Tec. de", "Técnico de")


def montar_dados():
    itens, cursos = consultar()
    geral = rows("01_visao_geral.csv")[0]
    assert len(itens) == int(geral["itens_obrigatorios"]), "itens não batem com o gabarito"
    assert sum(i[6] for i in itens) == int(geral["pendentes_obrigatorios"]), "pendências não batem com o gabarito"
    usados = [c for c in ORDEM if any(i[3] == c for i in itens)]
    assert {i[3] for i in itens} == set(usados), "treinamento novo sem posição em ORDEM"
    funcoes = sorted({i[1] for i in itens})
    pessoas, posicao = [], {}
    for matricula, funcao, equipe, *_ in itens:
        if matricula not in posicao:
            posicao[matricula] = len(pessoas)
            pessoas.append([matricula, funcoes.index(funcao), equipe])
    assert len(pessoas) == int(geral["funcionarios_ativos"]), "pessoas não batem com o gabarito"
    return {
        "ref": geral["data_referencia"],
        "funcoes": [funcao_legivel(f) for f in funcoes],
        "cursos": [[c, *cursos[c]] for c in usados],
        "pessoas": pessoas,
        "itens": [[posicao[m], usados.index(c), dias, emissao] for m, _, _, c, emissao, dias, _ in itens],
    }


def conformidade(dados, dia):
    pendentes = sum(1 for _, _, vence, emissao in dados["itens"] if not emissao or (vence is not None and vence < dia))
    return 100 * (len(dados["itens"]) - pendentes) / len(dados["itens"])


def exemplos():
    out = []
    for value in [45000, " 15/03/2023 ", "31/02/2025", "45000", 60, 45000.5, None]:
        try:
            d = ler_data(value)
            pt, en = (d.strftime("%d/%m/%Y"), d.isoformat()) if d else ("Sem registro", "Not recorded")
        except DataInvalida:
            pt, en = "Rejeitada", "Rejected"
        entrada = f"<td>{escape(repr(value))}</td>" if value is not None else '<td data-en="Empty">Vazia</td>'
        out.append(f'<tr>{entrada}<td data-en="{en}">{pt}</td></tr>')
    return "".join(out)


def tabela():
    linhas = "".join(
        f"<tr><td>{escape(funcao_legivel(r['funcao']))}</td><td>{r['itens_obrigatorios']}</td><td>{r['sem_registro']}</td>"
        f"<td>{r['vencidos']}</td><td>{r['pendentes']}</td></tr>"
        for r in sorted(rows("05_pendencias_por_funcao.csv"), key=lambda r: -int(r["pendentes"])))
    return ('<table><thead><tr><th data-en="Role">Função</th><th data-en="Mandatory items">Itens obrigatórios</th>'
            '<th data-en="Never recorded">Sem registro</th><th data-en="Expired">Vencidos</th>'
            f'<th data-en="Gaps">Pendências</th></tr></thead><tbody>{linhas}</tbody></table>')


def montar():
    dados = montar_dados()
    geral = rows("01_visao_geral.csv")[0]
    ref = date.fromisoformat(dados["ref"])
    hoje, fim = conformidade(dados, 0), conformidade(dados, 365)
    assert f"{hoje:.1f}" == geral["pct_conformidade"], "conformidade não bate com o gabarito"
    with (ROOT / "data/limpa/qualidade_rejeicoes.csv").open(encoding="utf-8-sig") as f:
        rejeicoes = len(list(csv.DictReader(f)))
    pagina = (AQUI / "painel.html").read_text(encoding="utf-8")
    topo = """<header class="topo"><a class="rb" href="https://balchuna.github.io/" aria-label="Rafael Balchuna">RB<i></i></a><span data-en="Safety certifications">Certificações de segurança</span>
<div class="fim"><a href="https://github.com/Balchuna/painel-certificacoes-sst" data-en="Code">Código</a><span><button data-idioma="pt">PT</button><button data-idioma="en">EN</button></span><button id="tema">Escuro</button></div></header>"""
    trocas = {
        "/*CSS*/": (AQUI / "pagina.css").read_text(encoding="utf-8"),
        "/*JS*/": (AQUI / "pagina.js").read_text(encoding="utf-8"),
        "/*DADOS*/": json.dumps(dados, ensure_ascii=False, separators=(",", ":")),
        "<!--TOPO-->": topo,
        "{{HOJE}}": f"{hoje:.0f}",
        "{{REF_PT}}": ref.strftime("%d/%m/%Y"), "{{REF_EN}}": ref.isoformat(),
        "{{N_PESSOAS}}": str(len(dados["pessoas"])),
        "{{FIM_PT}}": f"{fim:.0f}", "{{FIM_EN}}": f"{fim:.0f}",
        "{{PEND}}": geral["pendentes_obrigatorios"], "{{ITENS}}": geral["itens_obrigatorios"],
        "{{TABELA}}": tabela(), "{{EXEMPLOS}}": exemplos(), "{{N_REJ}}": str(rejeicoes),
    }
    for marca, valor in trocas.items():
        assert marca in pagina, f"marca {marca} não está no modelo"
        pagina = pagina.replace(marca, valor)
    return pagina


if __name__ == "__main__":
    (ROOT / "docs/index.html").write_text(montar(), encoding="utf-8", newline="\n")
