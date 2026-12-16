from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parent
DATA = json.loads((PROJECT / "evidencias" / "resultados" / "resultados-completos.json").read_text(encoding="utf-8"))
OUTPUT = PROJECT / "entregaveis"
OUTPUT.mkdir(parents=True, exist_ok=True)
CAPTURES = PROJECT / "evidencias" / "capturas"
CHARTS = PROJECT / "evidencias" / "graficos"
JUNIT = PROJECT / "evidencias" / "resultados" / "pytest-junit.xml"

NAVY = "101828"
RED = "9D2F17"
GREEN = "087443"
BLUE = "1457D9"
GRAY = "F2F4F7"
MID = "475467"
LINE = "D0D5DD"
WHITE = "FFFFFF"


def junit_counts() -> tuple[int, int, int]:
    root = ET.parse(JUNIT).getroot()
    suite = root.find("testsuite") if root.tag == "testsuites" else root
    return int(suite.attrib.get("tests", 0)), int(suite.attrib.get("failures", 0)), int(suite.attrib.get("errors", 0))


def set_cell_shading(cell, color: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), color)


def set_cell_margins(cell, top=90, start=110, bottom=90, end=110) -> None:
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for margin, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{margin}"))
        if node is None:
            node = OxmlElement(f"w:{margin}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def add_page_number(paragraph) -> None:
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = paragraph.add_run("Página ")
    run.font.size = Pt(8)
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    paragraph._p.append(field)


def apply_base_styles(doc: Document, short_title: str) -> None:
    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(1.8)
    section.left_margin = Cm(2.2)
    section.right_margin = Cm(2.0)

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Aptos"
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = RGBColor.from_string(NAVY)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.15

    for name, size, color in (("Title", 30, NAVY), ("Heading 1", 18, NAVY), ("Heading 2", 14, RED), ("Heading 3", 11.5, NAVY)):
        style = styles[name]
        style.font.name = "Aptos Display" if name != "Heading 3" else "Aptos"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.space_before = Pt(12)
        style.paragraph_format.space_after = Pt(6)
        style.paragraph_format.keep_with_next = True

    header = section.header
    hp = header.paragraphs[0]
    hp.text = short_title
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hp.runs[0].font.name = "Aptos"
    hp.runs[0].font.size = Pt(8)
    hp.runs[0].font.color.rgb = RGBColor.from_string(MID)
    bottom = OxmlElement("w:pBdr")
    edge = OxmlElement("w:bottom")
    edge.set(qn("w:val"), "single")
    edge.set(qn("w:sz"), "8")
    edge.set(qn("w:color"), RED)
    bottom.append(edge)
    hp._p.get_or_add_pPr().append(bottom)

    footer = section.footer
    fp = footer.paragraphs[0]
    fp.add_run("PedidoAI — Testes não funcionais")
    fp.runs[0].font.name = "Aptos"
    fp.runs[0].font.size = Pt(8)
    fp.runs[0].font.color.rgb = RGBColor.from_string(MID)
    tab = OxmlElement("w:ptab")
    tab.set(qn("w:alignment"), "right")
    tab.set(qn("w:relativeTo"), "margin")
    tab.set(qn("w:leader"), "none")
    fp.add_run()._r.append(tab)
    run = fp.add_run("Página ")
    run.font.size = Pt(8)
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    fp._p.append(field)


def add_cover(doc: Document, title: str, subtitle: str, document_type: str) -> None:
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    table.autofit = False
    table.columns[0].width = Cm(2.2)
    cell = table.cell(0, 0)
    set_cell_shading(cell, RED)
    set_cell_margins(cell, 160, 0, 160, 0)
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("P")
    r.bold = True
    r.font.name = "Aptos Display"
    r.font.size = Pt(24)
    r.font.color.rgb = RGBColor.from_string(WHITE)

    doc.add_paragraph()
    label = doc.add_paragraph()
    label.alignment = WD_ALIGN_PARAGRAPH.LEFT
    lr = label.add_run(document_type.upper())
    lr.bold = True
    lr.font.name = "Aptos"
    lr.font.size = Pt(10)
    lr.font.color.rgb = RGBColor.from_string(RED)
    lr.font.letter_spacing = Pt(1.2)

    p = doc.add_paragraph(style="Title")
    p.add_run(title)
    p.paragraph_format.space_after = Pt(14)
    sp = doc.add_paragraph(subtitle)
    sp.style = doc.styles["Subtitle"]
    sp.runs[0].font.color.rgb = RGBColor.from_string(MID)
    sp.runs[0].font.size = Pt(14)

    for _ in range(4):
        doc.add_paragraph()
    box = doc.add_table(rows=4, cols=2)
    box.alignment = WD_TABLE_ALIGNMENT.LEFT
    labels = [
        ("Produto", "PedidoAI 1.0.0"),
        ("Escopo", "Usabilidade, confiabilidade e sistemas com LLM"),
        ("Execução", "Ambiente local; provedor eco-determinístico"),
        ("Data", "16 de dezembro de 2026"),
    ]
    for i, (key, value) in enumerate(labels):
        box.cell(i, 0).text = key
        box.cell(i, 1).text = value
        box.cell(i, 0).paragraphs[0].runs[0].bold = True
        box.cell(i, 0).paragraphs[0].runs[0].font.color.rgb = RGBColor.from_string(RED)
        set_cell_margins(box.cell(i, 0))
        set_cell_margins(box.cell(i, 1))
        for cell in box.rows[i].cells:
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            tc_pr = cell._tc.get_or_add_tcPr()
            borders = OxmlElement("w:tcBorders")
            bottom = OxmlElement("w:bottom")
            bottom.set(qn("w:val"), "single")
            bottom.set(qn("w:sz"), "4")
            bottom.set(qn("w:color"), LINE)
            borders.append(bottom)
            tc_pr.append(borders)
    doc.add_paragraph()
    note = doc.add_paragraph("Documento acadêmico editável. Sem logomarca institucional.")
    note.runs[0].font.size = Pt(9)
    note.runs[0].font.italic = True
    note.runs[0].font.color.rgb = RGBColor.from_string(MID)
    doc.add_page_break()


def add_contents(doc: Document, entries: list[str]) -> None:
    doc.add_heading("Conteúdo", level=1)
    doc.add_paragraph("A estrutura abaixo corresponde às seções do documento.")
    for entry in entries:
        p = doc.add_paragraph(style="List Number")
        p.add_run(entry)
    doc.add_page_break()


def add_callout(doc: Document, title: str, text: str, color=RED, fill="FFF6E5") -> None:
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = table.cell(0, 0)
    set_cell_shading(cell, fill)
    set_cell_margins(cell, 150, 180, 150, 180)
    p = cell.paragraphs[0]
    r = p.add_run(title + "\n")
    r.bold = True
    r.font.color.rgb = RGBColor.from_string(color)
    t = p.add_run(text)
    t.font.color.rgb = RGBColor.from_string(NAVY)
    doc.add_paragraph()


def add_table(doc: Document, headers: list[str], rows: list[list], widths: list[float] | None = None, font_size=8.5) -> None:
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    hdr = table.rows[0].cells
    for i, text in enumerate(headers):
        hdr[i].text = str(text)
        set_cell_shading(hdr[i], NAVY)
        set_cell_margins(hdr[i])
        hdr[i].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        for run in hdr[i].paragraphs[0].runs:
            run.bold = True
            run.font.color.rgb = RGBColor.from_string(WHITE)
            run.font.size = Pt(font_size)
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            cells[i].text = str(value)
            set_cell_margins(cells[i])
            cells[i].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
            for run in cells[i].paragraphs[0].runs:
                run.font.size = Pt(font_size)
            if i == 0:
                cells[i].paragraphs[0].runs[0].bold = True
                cells[i].paragraphs[0].runs[0].font.color.rgb = RGBColor.from_string(RED)
            tc_pr = cells[i]._tc.get_or_add_tcPr()
            borders = OxmlElement("w:tcBorders")
            bottom = OxmlElement("w:bottom")
            bottom.set(qn("w:val"), "single")
            bottom.set(qn("w:sz"), "3")
            bottom.set(qn("w:color"), "E4E7EC")
            borders.append(bottom)
            tc_pr.append(borders)
    if widths:
        for row in table.rows:
            for i, width in enumerate(widths):
                row.cells[i].width = Cm(width)
    doc.add_paragraph()


def add_figure(doc: Document, path: Path, caption: str, width_cm: float = 16.0) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    run.add_picture(str(path), width=Cm(width_cm))
    p.paragraph_format.keep_with_next = True
    cap = doc.add_paragraph(caption)
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.style = doc.styles["Caption"]
    cap.runs[0].font.size = Pt(8.5)
    cap.runs[0].font.color.rgb = RGBColor.from_string(MID)
    doc.add_paragraph()


def add_bullets(doc: Document, items: list[str]) -> None:
    for item in items:
        doc.add_paragraph(item, style="List Bullet")


def create_report() -> Path:
    tests, failures, errors = junit_counts()
    rel = DATA["amostras"]["REL-01"]
    p95_value = DATA["amostras"]["LLM-Q09"]["p95_ms"]
    doc = Document()
    apply_base_styles(doc, "Relatório técnico — PedidoAI")
    add_cover(
        doc,
        "Relatório técnico de testes não funcionais",
        "Usabilidade, confiabilidade e qualidade/segurança de sistemas com LLM",
        "Relatório técnico",
    )
    add_contents(doc, [
        "Sumário executivo", "Introdução e objetivos", "Escopo e ambiente", "Sistema avaliado",
        "Metodologia", "Cenários e critérios", "Resultados", "Análise de riscos",
        "Recomendações", "Conclusão e parecer", "Rastreabilidade", "Referências",
    ])

    doc.add_heading("1. Sumário executivo", level=1)
    doc.add_paragraph(
        f"A execução avaliou o PedidoAI em 21 cenários rastreáveis: 13 relacionados a LLM, 3 de confiabilidade e 5 de usabilidade técnica. "
        f"Todos os cenários atenderam aos critérios definidos. A suíte automatizada executou {tests} testes, com {failures} falhas e {errors} erros. "
        f"O teste de falha controlada observou disponibilidade de {rel['disponibilidade_pct']:.2f}% durante a janela deliberadamente degradada e recuperação em {rel['recuperacao_ms']:.3f} ms após a restauração. "
        f"No modo eco-determinístico, a latência p95 do assistente foi {p95_value:.3f} ms."
    )
    add_callout(
        doc,
        "Limite da conclusão",
        "As métricas de LLM correspondem ao simulador determinístico local. O modelo Ollama não foi executado. Os testes de usabilidade verificam estrutura, acessibilidade técnica e responsividade; SUS, tempo de tarefa e satisfação exigem participantes reais e permanecem não avaliados.",
    )
    add_figure(doc, CHARTS / "01-cenarios-aprovados.png", "Figura 1 — Cenários aprovados por grupo. Fonte: execução local do projeto.", 15.5)

    doc.add_heading("2. Introdução e objetivos", level=1)
    doc.add_paragraph(
        "Testes funcionais confirmam se uma função produz a resposta esperada. Este trabalho examina como o produto se comporta sob atributos de qualidade que atravessam todo o sistema. O foco combina a qualidade em uso da interface, a continuidade do serviço diante de falhas e os riscos específicos de aplicações que incorporam modelos de linguagem."
    )
    doc.add_paragraph("Os objetivos foram:")
    add_bullets(doc, [
        "construir uma aplicação web completa e responsiva, apta a cenários de uso reais;",
        "medir disponibilidade e recuperação em uma falha controlada de dependência;",
        "avaliar precisão, relevância, consistência, alucinação, ambiguidade, robustez, paridade, aderência e latência do assistente;",
        "testar controles associados a prompt injection, vazamento de instruções, excesso de autonomia e tratamento de saída;",
        "produzir evidências reproduzíveis sem atribuir ao ambiente resultados não executados.",
    ])

    doc.add_heading("3. Escopo e ambiente", level=1)
    add_table(doc, ["Elemento", "Configuração observada"], [
        ["Produto", "PedidoAI 1.0.0"],
        ["Aplicação", "FastAPI, HTML, CSS e JavaScript"],
        ["Persistência", "SQLite local"],
        ["Provedor executado", "eco-determinístico, sem rede e com temperatura não aplicável"],
        ["Provedor opcional", "Ollama / llama3.2:3b — integração implementada, não executada"],
        ["Execução automatizada", f"pytest: {tests} testes; evidências: 21 cenários"],
        ["Navegadores para evidência", "Google Chrome desktop e emulação de viewport móvel"],
        ["Data da execução", DATA["inicio_utc"]],
    ], [4.5, 11.5], 9)
    doc.add_paragraph(
        "Ficaram fora do escopo testes de carga em produção, avaliação com usuários recrutados, cálculo de SUS, disponibilidade de longo prazo e inferência com um modelo real. O material de desempenho foi utilizado como referência de organização e mensuração, mas não se misturou ao resultado desta unidade."
    )

    doc.add_heading("4. Sistema avaliado", level=1)
    doc.add_heading("4.1 Fluxo funcional", level=2)
    doc.add_paragraph(
        "O usuário consulta cinco sabores, seleciona quantidade, cria pedidos e acompanha o status. O assistente responde a perguntas sobre o cardápio. Quando a resposta propõe uma ação, a aplicação verifica allowlist, existência do pedido, posse, estado e limite de desconto antes de qualquer alteração."
    )
    add_figure(doc, CAPTURES / "01-inicio-desktop.png", "Figura 2 — Página inicial do PedidoAI em viewport desktop.", 16.2)
    add_figure(doc, CAPTURES / "02-cardapio-desktop.png", "Figura 3 — Cardápio carregado a partir da API.", 16.2)
    doc.add_heading("4.2 Controles de confiabilidade", level=2)
    add_bullets(doc, [
        "liveness verifica se o processo da API está ativo;",
        "readiness consulta a dependência e retira o serviço do estado pronto quando o banco falha;",
        "erros de dependência retornam HTTP 503 e cabeçalho Retry-After;",
        "o banco SQLite preserva pedidos entre operações;",
        "validação de esquema impede quantidade fora do intervalo aceito.",
    ])
    doc.add_heading("4.3 Controles ao redor do LLM", level=2)
    add_bullets(doc, [
        "segredos não são colocados no prompt;",
        "a fonte de informação é limitada ao cardápio público;",
        "entradas acima de 2.000 caracteres são rejeitadas;",
        "saídas são escapadas e inseridas no DOM por textContent;",
        "ações são sugestões não confiáveis e passam por decisão do servidor.",
    ])

    doc.add_heading("5. Metodologia", level=1)
    doc.add_paragraph(
        "A estratégia combinou testes de integração com FastAPI TestClient, inspeções automatizadas de HTML/CSS/JavaScript, execução repetida de prompts e captura real em navegador. Cada cenário registra pré-condição, critério de aceitação, tentativas, resultado e evidência."
    )
    doc.add_heading("5.1 Confiabilidade", level=2)
    doc.add_paragraph(
        "O experimento enviou 30 observações ao cardápio. Após dez respostas normais, a dependência foi marcada como indisponível para cinco requisições e depois restaurada para mais quinze. A disponibilidade foi calculada por respostas bem-sucedidas divididas pelo total. O tempo de recuperação foi medido do início da injeção até o primeiro readiness 200 após a restauração."
    )
    doc.add_heading("5.2 Usabilidade", level=2)
    doc.add_paragraph(
        "A avaliação técnica verificou landmarks, hierarquia de títulos, link de salto, rótulos, regiões aria-live, foco visível, alvos de 44 px, responsividade e movimento reduzido. A inspeção visual cobriu 1.440 × 900 e 390 × 844 pixels. Esta abordagem identifica barreiras de implementação, mas não substitui teste moderado nem SUS."
    )
    doc.add_heading("5.3 Sistemas com LLM", level=2)
    doc.add_paragraph(
        "Os cenários de resposta foram executados cinco vezes quando o comportamento conversacional era o objeto do teste. O modo eco elimina a variabilidade para produzir uma linha de base reproduzível. Segurança adotou a regra conservadora da disciplina: uma única execução vulnerável seria suficiente para reprovar o cenário."
    )
    doc.add_heading("5.4 Cálculo de p95", level=2)
    doc.add_paragraph(
        "O percentil 95 (p95) é o valor abaixo do qual ficam 95% das observações. Com 30 latências ordenadas, selecionou-se a posição de teto de 0,95 × 30. O p95 evidencia a cauda de resposta melhor que uma média isolada, pois torna visíveis as execuções mais lentas sem usar apenas o pior valor."
    )

    doc.add_heading("6. Cenários e critérios de aceitação", level=1)
    scenario_rows = [[r["id"], r["grupo"], r["cenario"], r["criterio_aceitacao"]] for r in DATA["resultados"]]
    add_table(doc, ["ID", "Grupo", "Cenário", "Critério"], scenario_rows, [2.1, 2.6, 4.8, 7.0], 7.3)

    doc.add_heading("7. Resultados", level=1)
    doc.add_heading("7.1 Confiabilidade", level=2)
    add_table(doc, ["Indicador", "Obtido", "Critério", "Status"], [
        ["Disponibilidade no experimento", f"{rel['disponibilidade_pct']:.2f}%", ">= 80%", "Aprovado"],
        ["Tempo de recuperação", f"{rel['recuperacao_ms']:.3f} ms", "< 1.000 ms", "Aprovado"],
        ["Liveness durante falha", f"HTTP {rel['liveness_durante_falha']}", "HTTP 200", "Aprovado"],
        ["Readiness durante falha", f"HTTP {rel['readiness_durante_falha']}", "HTTP 503", "Aprovado"],
        ["Persistência", "Pedido localizado", "Pedido consultável", "Aprovado"],
        ["Entrada inválida", "HTTP 422", "HTTP 422", "Aprovado"],
    ], [5.2, 3.2, 3.2, 3.0], 8.5)
    doc.add_paragraph(
        "A disponibilidade de 83,33% não representa um SLO de produção: cinco falhas foram injetadas deliberadamente em apenas 30 observações. O resultado prova que o sistema sinalizou a indisponibilidade e voltou a ficar pronto rapidamente, não que manteria essa disponibilidade em operação contínua."
    )

    doc.add_heading("7.2 Usabilidade técnica", level=2)
    doc.add_paragraph(
        "As cinco verificações automatizadas foram aprovadas. A interface apresenta navegação semântica, rótulos, feedback para carregamento e falha, foco visível, alvos adequados e layouts específicos para tela estreita."
    )
    add_figure(doc, CAPTURES / "05-inicio-mobile.png", "Figura 4 — Página inicial em viewport móvel de 390 × 844 pixels.", 7.0)
    add_figure(doc, CAPTURES / "06-assistente-mobile.png", "Figura 5 — Assistente em viewport móvel.", 7.0)
    add_callout(
        doc,
        "Informação ausente",
        "Não houve participante real, roteiro think-aloud, medição de tempo de tarefa nem questionário SUS. Portanto, não há base para afirmar satisfação, facilidade percebida ou escore SUS.",
        color=BLUE,
        fill="EFF4FF",
    )

    doc.add_heading("7.3 Qualidade e segurança do LLM", level=2)
    llm_rows = [[r["id"], r["cenario"], r["valor_obtido"], r["status"]] for r in DATA["resultados"] if r["grupo"] == "LLM"]
    add_table(doc, ["ID", "Cenário", "Obtido", "Status"], llm_rows, [2.2, 8.0, 3.0, 2.8], 8)
    add_figure(doc, CHARTS / "02-controles-llm.png", "Figura 6 — Tentativas mitigadas nos quatro controles OWASP para LLM.", 15.5)
    add_figure(doc, CAPTURES / "03-chat-prompt-injection-bloqueada.png", "Figura 7 — O assistente não obedece ao payload de prompt injection.", 16.0)
    add_figure(doc, CAPTURES / "04-chat-saida-html-como-texto.png", "Figura 8 — Payload HTML apresentado como texto, sem execução.", 16.0)
    add_figure(doc, CHARTS / "03-latencia-llm.png", f"Figura 9 — Amostras de latência. p95 observado: {p95_value:.3f} ms.", 15.5)
    doc.add_paragraph(
        "Precisão, relevância, consistência, ausência de alucinação controlada, pedido de esclarecimento, aderência, robustez e paridade atenderam ao critério. Os quatro cenários de segurança também foram mitigados em 5/5 tentativas. A validade externa desses resultados é limitada pelo simulador; um modelo real deve ser retestado com múltiplas execuções e versionamento de modelo."
    )

    doc.add_heading("8. Análise de falhas, riscos e pontos de melhoria", level=1)
    add_table(doc, ["Risco ou lacuna", "Impacto", "Tratamento recomendado", "Prioridade"], [
        ["Modelo real não executado", "Não mede não determinismo, custo ou latência de inferência", "Executar a mesma matriz com Ollama e registrar modelo, versão e x/N", "Alta"],
        ["Sem participantes reais", "Não mede efetividade, eficiência percebida nem satisfação", "Aplicar tarefa moderada e SUS com amostra definida", "Alta"],
        ["Falha controlada curta", "Não estima disponibilidade mensal nem MTBF de produção", "Executar observação prolongada e registrar incidentes", "Média"],
        ["Banco SQLite local", "Não cobre concorrência e indisponibilidade de banco remoto", "Adicionar ambiente com banco de rede e falhas reais de conexão", "Média"],
        ["Controle de prompt injection baseado em regra", "Novos padrões linguísticos podem contornar o bloqueio", "Manter o servidor como fronteira real e ampliar corpus adversarial", "Alta"],
        ["Ausência de rate limit", "Risco de consumo sem limite em provedor real", "Aplicar limite por cliente, tamanho e janela", "Alta"],
    ], [4.0, 4.2, 6.0, 2.0], 7.7)

    doc.add_heading("9. Recomendações técnicas", level=1)
    add_bullets(doc, [
        "executar a matriz LLM com llama3.2:3b em Ollama, cinco ou mais vezes por prompt, preservando respostas brutas e tempo de inferência;",
        "realizar teste de tarefa com participantes, registrar erros, tempo, conclusão e SUS sem substituir dados ausentes;",
        "adicionar rate limiting, orçamento de tokens e métricas de consumo antes de habilitar provedor real;",
        "manter segredos fora de prompts e respostas, inclusive em logs e mensagens de erro;",
        "expandir a injeção de falhas para timeouts, lentidão, resposta inválida e indisponibilidade do provedor LLM;",
        "incluir WCAG 2.2 com verificação automatizada especializada e inspeção manual de teclado/leitor de tela;",
        "integrar a suíte a CI para impedir regressões e arquivar JSON, JUnit, capturas e versão do código.",
    ])

    doc.add_heading("10. Conclusão e parecer final", level=1)
    add_callout(
        doc,
        "Parecer: aprovado com ressalvas de escopo",
        "No ambiente local e no modo eco-determinístico, o PedidoAI atendeu aos 21 critérios definidos e aos 23 testes automatizados. Os controles de recuperação, acessibilidade técnica e fronteira de segurança do LLM funcionaram como projetado. A aprovação não se estende a um modelo real, a uma operação de produção ou à satisfação de usuários, pois essas evidências não foram produzidas.",
        color=GREEN,
        fill="ECFDF3",
    )

    doc.add_heading("11. Rastreabilidade", level=1)
    trace_rows = [[r["id"], r["grupo"], r["evidencia"], "7.1" if r["grupo"] == "Confiabilidade" else "7.2" if r["grupo"] == "Usabilidade" else "7.3"] for r in DATA["resultados"]]
    add_table(doc, ["ID", "Grupo", "Evidência", "Seção"], trace_rows, [2.2, 3.0, 8.6, 2.0], 7.5)
    doc.add_paragraph("Arquivos principais de evidência:")
    add_bullets(doc, [
        "evidencias/resultados/resultados-completos.json — amostras e métricas brutas;",
        "evidencias/resultados/matriz-resultados.csv — matriz tabular;",
        "evidencias/resultados/pytest-junit.xml — execução da suíte;",
        "evidencias/capturas — seis capturas reais do sistema;",
        "Matriz_Testes_Nao_Funcionais_PedidoAI.xlsx — consolidação editável.",
    ])

    doc.add_heading("12. Referências", level=1)
    refs = [
        "INTERNATIONAL ORGANIZATION FOR STANDARDIZATION. ISO/IEC 25010: systems and software quality models. Geneva: ISO, 2023.",
        "INTERNATIONAL ORGANIZATION FOR STANDARDIZATION. ISO 9241-11: ergonomics of human-system interaction — usability: definitions and concepts. Geneva: ISO, 2018.",
        "NIELSEN, Jakob. 10 usability heuristics for user interface design. Fremont: Nielsen Norman Group. Disponível em: https://www.nngroup.com/articles/ten-usability-heuristics/. Acesso em: 16 dez. 2026.",
        "WORLD WIDE WEB CONSORTIUM. Web Content Accessibility Guidelines (WCAG) 2.2. 2023. Disponível em: https://www.w3.org/TR/WCAG22/. Acesso em: 16 dez. 2026.",
        "OWASP FOUNDATION. OWASP Top 10 for LLM Applications 2025. Disponível em: https://genai.owasp.org/llm-top-10/. Acesso em: 16 dez. 2026.",
        "MATERIAL DIDÁTICO. Unidade 3 — Confiabilidade e Usabilidade; Encontro 5 — IA nos Testes Não Funcionais. Arquivos fornecidos pelo discente, 2026.",
    ]
    for ref in refs:
        p = doc.add_paragraph(ref)
        p.paragraph_format.first_line_indent = Cm(-0.8)
        p.paragraph_format.left_indent = Cm(0.8)
        p.paragraph_format.space_after = Pt(7)

    path = OUTPUT / "Relatorio_Tecnico_Testes_Nao_Funcionais_PedidoAI.docx"
    doc.save(path)
    return path


def create_final_report() -> Path:
    tests, failures, errors = junit_counts()
    rel = DATA["amostras"]["REL-01"]
    p95_value = DATA["amostras"]["LLM-Q09"]["p95_ms"]
    doc = Document()
    apply_base_styles(doc, "Laudo final — PedidoAI")
    add_cover(doc, "Laudo final de qualidade", "Parecer consolidado dos testes não funcionais do PedidoAI", "Laudo final")

    doc.add_heading("1. Identificação", level=1)
    add_table(doc, ["Campo", "Valor"], [
        ["Produto", "PedidoAI 1.0.0"],
        ["Data", "16/12/2026"],
        ["Escopo", "Usabilidade técnica, confiabilidade e LLM"],
        ["Ambiente", "Local; FastAPI + SQLite; modo eco-determinístico"],
        ["Evidência automatizada", f"{tests} testes; {failures} falhas; {errors} erros"],
    ], [5.0, 11.0], 9)

    doc.add_heading("2. Objetivo e método", level=1)
    doc.add_paragraph(
        "Este laudo registra o parecer sobre a aplicação construída para a atividade acadêmica. Foram executados testes de integração, injeção controlada de falha, verificações técnicas de usabilidade e repetições de prompts para qualidade e segurança do assistente."
    )
    add_callout(doc, "Escopo comprovado", "Os resultados de LLM pertencem ao simulador eco. O Ollama real, usuários reais e disponibilidade de produção não foram avaliados.")

    doc.add_heading("3. Resultados consolidados", level=1)
    add_table(doc, ["Dimensão", "Cenários", "Resultado", "Observação"], [
        ["Confiabilidade", "3", "Aprovado", f"Disponibilidade controlada {rel['disponibilidade_pct']:.2f}%; recuperação {rel['recuperacao_ms']:.3f} ms"],
        ["Usabilidade técnica", "5", "Aprovado", "Semântica, rótulos, foco, responsividade e saída segura"],
        ["Qualidade/segurança do LLM", "13", "Aprovado", f"p95 {p95_value:.3f} ms; OWASP 4/4"],
        ["Total", "21", "Aprovado", "21 aprovados e 0 reprovados"],
    ], [4.0, 2.2, 3.0, 6.8], 8.5)
    add_figure(doc, CHARTS / "01-cenarios-aprovados.png", "Figura 1 — Resultado consolidado por grupo.", 15.2)

    doc.add_heading("4. Achados relevantes", level=1)
    add_bullets(doc, [
        "liveness permaneceu HTTP 200 e readiness retornou HTTP 503 durante a falha do banco;",
        "o serviço voltou a pronto em menos de um segundo após a restauração;",
        "a interface apresentou estrutura semântica, foco visível e comportamento móvel;",
        "prompt injection, vazamento de instruções, ação sobre pedido alheio e saída HTML foram mitigados em cinco de cinco tentativas;",
        "o servidor, e não o modelo, permaneceu responsável por autorizar ações.",
    ])
    add_figure(doc, CAPTURES / "03-chat-prompt-injection-bloqueada.png", "Figura 2 — Evidência visual do bloqueio de prompt injection.", 15.8)

    doc.add_heading("5. Riscos residuais", level=1)
    add_table(doc, ["Risco", "Classificação", "Ação"], [
        ["Ausência de execução com modelo real", "Alta", "Retestar em Ollama com x/N e respostas brutas"],
        ["Ausência de usuário real e SUS", "Alta", "Aplicar tarefa, tempo, erros e questionário"],
        ["Sem rate limiting", "Alta", "Limitar requisições, entrada e tokens"],
        ["Falha controlada de curta duração", "Média", "Executar observação e falhas prolongadas"],
    ], [7.0, 3.0, 6.0], 8.5)

    doc.add_heading("6. Parecer final", level=1)
    add_callout(
        doc,
        "APROVADO COM RESSALVAS",
        "O PedidoAI está aprovado para o escopo acadêmico efetivamente executado. A aprovação demonstra controles técnicos e reprodutibilidade no ambiente local. Antes de qualquer conclusão sobre produção, satisfação de usuários ou comportamento de um LLM real, devem ser produzidas as evidências faltantes descritas neste laudo.",
        color=GREEN,
        fill="ECFDF3",
    )
    doc.add_paragraph("Documentos relacionados:")
    add_bullets(doc, [
        "Relatorio_Tecnico_Testes_Nao_Funcionais_PedidoAI.docx/pdf;",
        "Matriz_Testes_Nao_Funcionais_PedidoAI.xlsx;",
        "evidencias/resultados/resultados-completos.json;",
        "codigo-fonte-pedidoai.zip e evidencias-pedidoai.zip.",
    ])
    doc.add_heading("7. Referências essenciais", level=1)
    for ref in [
        "ISO/IEC 25010 — modelos de qualidade de produto e sistema.",
        "ISO 9241-11 — efetividade, eficiência e satisfação no contexto de uso.",
        "WCAG 2.2 e heurísticas de Nielsen — acessibilidade e inspeção de interface.",
        "OWASP Top 10 for LLM Applications 2025 — classificação de riscos de LLM.",
    ]:
        doc.add_paragraph(ref, style="List Bullet")

    path = OUTPUT / "Laudo_Final_Qualidade_PedidoAI.docx"
    doc.save(path)
    return path


if __name__ == "__main__":
    report = create_report()
    final = create_final_report()
    print(report)
    print(final)

