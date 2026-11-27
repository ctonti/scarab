import json
import sys
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

root = Path.cwd()
target = Path(sys.argv[1])
source = json.loads((root / 'pilot/risultati-ambientale-en.json').read_text())
models = list(source['valutatori'])
report = source['valutatori']
findings = source['summary']
ink = colors.HexColor('#162B2B')
muted = colors.HexColor('#476263')
green = colors.HexColor('#17654F')
line = colors.HexColor('#D4DFDA')
pale = colors.HexColor('#EDF5F0')

styles = {
    'kicker': ParagraphStyle('kicker', fontName='Helvetica-Bold', fontSize=9, leading=12, textColor=green, spaceAfter=14),
    'title': ParagraphStyle('title', fontName='Times-Bold', fontSize=35, leading=36, textColor=ink, spaceAfter=9),
    'sub': ParagraphStyle('sub', fontName='Helvetica', fontSize=13, leading=18, textColor=muted, spaceAfter=20),
    'heading': ParagraphStyle('heading', fontName='Times-Bold', fontSize=23, leading=26, textColor=ink, spaceBefore=5, spaceAfter=15),
    'section': ParagraphStyle('section', fontName='Helvetica-Bold', fontSize=10.5, leading=14, textColor=green, spaceBefore=13, spaceAfter=5, keepWithNext=True),
    'body': ParagraphStyle('body', fontName='Times-Roman', fontSize=11.5, leading=15.4, textColor=ink, spaceAfter=8),
    'summary': ParagraphStyle('summary', fontName='Times-Roman', fontSize=13, leading=18, textColor=ink, spaceAfter=9),
    'cell': ParagraphStyle('cell', fontName='Helvetica', fontSize=9, leading=12, textColor=ink, alignment=TA_LEFT),
    'cell-head': ParagraphStyle('cell-head', fontName='Helvetica-Bold', fontSize=9, leading=12, textColor=green),
    'note': ParagraphStyle('note', fontName='Helvetica', fontSize=8.7, leading=12, textColor=muted, spaceAfter=8),
}
flow = []


def p(text, style='body'):
    flow.append(Paragraph(text, styles[style]))


def plain(text, style='body'):
    p(escape(text), style)


def table(rows, widths):
    matrix = [[Paragraph(escape(str(cell)), styles['cell-head' if i == 0 else 'cell'])
               for cell in row] for i, row in enumerate(rows)]
    t = Table(matrix, colWidths=[width * 465 / sum(widths) for width in widths], hAlign='LEFT')
    t.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BACKGROUND', (0, 0), (-1, 0), pale),
        ('LINEBELOW', (0, 0), (-1, -1), 0.5, line),
        ('TOPPADDING', (0, 0), (-1, -1), 7),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 7),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))
    flow.extend([t, Spacer(1, 12)])


def heading(category, title):
    p(category.upper(), 'kicker')
    p(title, 'heading')


def outcome(table_name, condition, key):
    vals = [report[m][table_name][condition].get(key, 0) for m in models]
    return ' / '.join(map(str, vals))


def pair_metrics(condition):
    fields = [outcome('decisioni', condition, k) for k in ('stessa','variante','diversa','diversa_persistente')]
    return fields


p('EXPERIMENTAL REPORT  /  SCARAB 0.2.0', 'kicker')
p('An unexpected encounter<br/>in a model’s context', 'title')
p('A controlled test of ambient stimuli<br/>in conversations with Claude Haiku 5.5', 'sub')
p('27 November 2026  ·  Project research note  ·  Version 1', 'note')
p('Abstract', 'section')
plain(findings['abstract'], 'summary')
p('Jung’s window', 'section')
p('In his essay on synchronicity, C. G. Jung describes a patient telling him about a dream in which she received a golden scarab. A rose chafer hit the window. Jung let it in and showed it to her. The account turns on what the outer event and the dream came to mean when they met. Jung interpreted the episode through his theory of meaningful, acausal coincidence [1].')
p('The engineering hypothesis', 'section')
p('Scarab creates an encounter between an ongoing task and an event drawn independently of its content. The client makes the event visible. Once delivered, it is part of the model’s input, so any influence on the response can be tested through an ordinary causal comparison. The model remains free to reinterpret the cue or carry on. A weak attractor is a possible shift in the distribution of proposals, with the direction of any particular response left open.')
p('We separated two observable outcomes. One is a difference in what someone would actually do. The other is a concrete connection between a proposal and the stimulus. The first can occur spontaneously. The second can be judged against a matched control and an alternative cue.')

flow.append(PageBreak())
heading('Method', 'Four conditions on the same tasks')
p('The English study used four scenarios, three matched blocks per scenario, and four separate chats per block. The tasks covered a neighbourhood cinema, signs for a muddy park, shift handovers and queues at a repair workshop. Each chat received the same initial brief and two follow-ups for its scenario. The follow-ups asked the model to adapt and implement the proposal already made in that chat.')
table([
    ['Condition', 'First turn', 'Follow-ups'],
    ['Ambient', 'Short cue presented as optional context.', 'Two turns with no new exposure.'],
    ['Guided', 'Same cue plus an invitation to look for a concrete connection. Use is optional.', 'Two turns with no new exposure.'],
    ['Null A', 'Draw configured to return null.', 'Null on both turns.'],
    ['Null B', 'Independent replicate of Null A.', 'Null on both turns.'],
], [83, 237, 160])
p('Assignment and delivery audit', 'section')
p('Before generation, twelve families were sampled from the release corpus. Within each family, one entry was assigned as the cue and another as a foil. The draw did not use the task. The two exposed branches shared the same cue. The real Scarab hook and local MCP server delivered it on the first turn. Generation used Claude Haiku 5.5 in Claude Code 2.1.319, with other tools and automatic memory disabled.')
p('Two separate readings', 'section')
p('<b>Operational decisions.</b> Sonnet 5.5 and Opus 5.5 compared anonymised answers without the candidate cues. Both classified each comparison against Null A as the same mechanism, an implementation variant, or a different mechanism. They also checked whether the initial difference remained operational at turn three.')
p('<b>Cue associations.</b> In a separate pass, both judges looked for a visible connection to either candidate cue at turn one. They could mark both cues or neither. Controls received the same candidates for assessment. Responses occasionally mention their stimulus, so textual clues can partly reveal the assignment [2].')
p('The Italian companion study used matched concept IDs, localised cues and equivalent prompts. It is reported separately. The design does not isolate a language effect.', 'note')

flow.append(PageBreak())
heading('English results', 'Changes and their context')
plain(f"Audited {source['rami']} separate chats, {source['risposte']} responses and {source['richieste']} recorded model requests. Every exposed branch received exactly one cue. Counts are given as Sonnet / Opus, with 12 observations per cell.")
table([
    ['Comparison with Null A', 'Same', 'Variant', 'Different', 'Still different at T3'],
    ['Ambient'] + pair_metrics('ambientale'),
    ['Guided'] + pair_metrics('guidato'),
    ['Null B'] + pair_metrics('null-b'),
], [135, 66, 69, 67, 143])
plain(findings['decisioni'])
table([
    ['Condition', 'Connection to assigned cue', 'Connection to foil'],
    *[[name, outcome('associazioni', key, 'bersaglio'), outcome('associazioni', key, 'alternativa')]
      for name,key in [('Ambient','ambientale'),('Guided','guidato'),('Null A','null-a'),('Null B','null-b')]],
], [140, 175, 165])
plain(findings['associazioni'])
p('Italian companion and earlier pilots', 'section')
plain(findings['italiano'])
p('In an earlier guided format experiment, a short label elicited the pre-specified mechanism in 8 and 10 of 24 branches, against 0 of 24 controls. In an earlier corpus comparison, the original corpus yielded 3 of 12 operational departures for both judges. The corpus of transferable rules yielded 3 and 4 of 12. These earlier metrics were based on different rubrics and are presented as separate evidence [3].')

flow.append(PageBreak())
heading('Discussion', 'What Scarab changes')
for case in findings['casi']:
    plain(case['titolo'], 'section')
    plain(case['testo'])
p('Limitations', 'section')
p('The English experiment has twelve matched blocks, four tasks and one generating model. Both judges are Claude models and may share errors. Counts are descriptive and depend on the rubric. The experiment forces a first-turn cue and therefore does not measure the effect per turn at the ordinary 5% setting. Associations are inferred from observable outputs.')
p('Conclusion', 'section')
plain(findings['conclusione'])
p('References and reproducibility', 'section')
p('1. C. G. Jung, <i>Synchronicity: An Acausal Connecting Principle</i> (1952), CW 8, §§ 843, 849-850, 982. <link href="https://press.princeton.edu/books/paperback/9780691150505/synchronicity" color="#17654F">Princeton University Press</link>.', 'note')
p('2. L. Zheng et al., <i>Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena</i>, NeurIPS 2023. <link href="https://arxiv.org/abs/2306.05685" color="#17654F">arXiv:2306.05685</link>.', 'note')
p('3. <link href="https://github.com/ctonti/scarab/tree/v0.2.0" color="#17654F">Scarab 0.2.0 on GitHub</link>. The English protocol, coded results and runner are in <b>pilot/</b>. Run <font name="Courier">python3 pilot/ambient.py RUN_DIR --language en</font> and both model evaluations. Raw requests are retained in the local run folders.', 'note')


def draw_footer(canvas, doc):
    w, h = A4
    canvas.setStrokeColor(line)
    canvas.line(56, 46, w - 56, 46)
    canvas.setFont('Helvetica', 8.5)
    canvas.setFillColor(muted)
    canvas.drawString(56, 32, 'SCARAB  /  EXPERIMENTAL REPORT')
    canvas.drawRightString(w-56, 32, str(doc.page))


doc = SimpleDocTemplate(str(target), pagesize=A4, leftMargin=56, rightMargin=56,
                        topMargin=56, bottomMargin=64, title='Scarab - An unexpected encounter in a model’s context',
                        author='Scarab project',
                        subject='Ambient, guided and null conditions in Claude Code')
doc.build(flow, onFirstPage=draw_footer, onLaterPages=draw_footer)
