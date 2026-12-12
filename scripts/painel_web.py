"""Gera um painel somente com agregados públicos da simulação."""
from pathlib import Path
import csv
from html import escape
from datetime import date
from limpar_dados import ler_data, DataInvalida

ROOT = Path(__file__).resolve().parents[1]


def rows(name):
    with (ROOT / "sql/gabarito" / name).open(encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def ranking(file, field):
    items = sorted(rows(file), key=lambda r: -int(r["pendentes"]))
    peak = max(int(r["pendentes"]) for r in items) or 1
    return "".join(f"""<li><span>{escape(r[field].capitalize() if field == 'funcao' else r[field])}</span>
    <b>{r['pendentes']} de {r['itens_obrigatorios']}</b>
    <div class="track"><i style="width:{100*int(r['sem_registro'])/peak:.4f}%"></i>
    <i style="width:{100*int(r['vencidos'])/peak:.4f}%"></i></div>
    <small>{r['sem_registro']} sem registro · {r['vencidos']} vencidos</small></li>""" for r in items)


def exemplos():
    out = []
    for value in [45000, " 15/03/2023 ", "31/02/2025", "45000", 60, 45000.5, None]:
        try:
            d = ler_data(value)
            result = d.strftime("%d/%m/%Y") if d else "Sem registro"
        except DataInvalida:
            result = "Rejeitar · data inválida"
        out.append(f"<tr><td>{escape(repr(value)) if value is not None else 'Vazio'}</td><td>{result}</td></tr>")
    return "".join(out)


def montar():
    d = rows("01_visao_geral.csv")[0]
    agenda = rows("03_vencimentos_30_60_90.csv")
    with (ROOT / "data/limpa/qualidade_rejeicoes.csv").open(encoding="utf-8-sig") as f:
        rejeicoes = list(csv.DictReader(f))
    motivo = "".join(f"<li>{escape(r['motivo'])} · {escape(r['acao'])}</li>" for r in rejeicoes)
    return f"""<!doctype html>
<html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Certificações SST · Rafael Balchuna</title>
<style>{Path(__file__).with_name("painel.css").read_text(encoding="utf-8")}</style>
<header><strong>RB. &nbsp; Certificações SST</strong><a href="https://github.com/Balchuna/painel-certificacoes-sst">Power BI e SQL</a></header>
<main><p>Dados sintéticos · {date.fromisoformat(d['data_referencia']).strftime('%d/%m/%Y')}</p>
<h1>{d['pendentes_obrigatorios']} pendências em {d['itens_obrigatorios']} registros obrigatórios</h1>
<p>{d['funcionarios_irregulares']} de {d['funcionarios_ativos']} pessoas ativas têm pelo menos uma pendência no cenário simulado.</p>
<div class="facts"><div><b>{d['pct_conformidade'].replace('.',',')}%</b>Conformidade</div>
<div><b>{d['obrigatorios_sem_registro']}</b>Sem registro</div><div><b>{d['obrigatorios_vencidos']}</b>Vencidos</div></div>
<div class="layout"><section>
<h2>Onde estão as pendências?</h2>
<input type="radio" name="f" id="funcao" checked><label for="funcao">Por função</label>
<input type="radio" name="f" id="curso"><label for="curso">Por treinamento</label>
<ul class="funcao">{ranking('05_pendencias_por_funcao.csv','funcao')}</ul>
<ul class="curso">{ranking('06_pendencias_por_treinamento.csv','treinamento')}</ul>
</section><aside><h2>Próximos vencimentos</h2><p>Itens obrigatórios em janelas cumulativas. Não some as linhas.</p>
{''.join(f"<div class='window'>Até {r['janela_dias']} dias <b>{r['itens_obrigatorios']}</b></div>" for r in agenda)}
<h2>Antes e depois da limpeza</h2><p>{len(rejeicoes)} exceções na importação</p><ul>{motivo}</ul>
<p>Na simulação, descartar uma data impossível acrescentou uma pendência sem registro.</p>
</aside></div>
<details open><summary>Como o painel interpreta datas?</summary>
<p>Exemplos calculados em Python. A função M adota a mesma regra para seriais com ou sem horário no calendário 1900 do Excel. Aspas indicam texto.</p>
<table><thead><tr><th>Entrada</th><th>Resultado</th></tr></thead><tbody>{exemplos()}</tbody></table></details>
<footer>Rafael Balchuna · Simulação de gestão documental com dados sintéticos.</footer></main></html>"""


if __name__ == "__main__":
    (ROOT / "docs/index.html").write_text(montar(), encoding="utf-8", newline="\n")
