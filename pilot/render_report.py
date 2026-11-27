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
source = json.loads((root / 'pilot/confirmatory-results.json').read_text())
report = source['judges']
models = list(report)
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


def count(condition, key):
    return ' / '.join(str(report[model]['counts'][condition][key]) for model in models)


def contrast(model, condition):
    result = report[model]['paired_contrasts_vs_null_b'][condition]
    low, high = result['ci95_pp']
    return f"{result['difference_pp']:+.2f} ({low:+.2f} to {high:+.2f})"


p('EXPERIMENTAL REPORT  /  SCARAB', 'kicker')
p('An unexpected encounter<br/>in a model’s context', 'title')
p('Ambient and guided cues in 512 English-language conversations', 'sub')
p('27 November 2026  ·  Project research note  ·  Version 2', 'note')
p('Abstract', 'section')
p('Scarab introduces a task-independent cue into a language model’s context and leaves its interpretation optional. A 48-conversation English pilot and its Italian companion motivated a larger test on 32 new English tasks. The study used 128 matched blocks, each containing ambient exposure, the same cue with optional guidance, and two null controls. Both judges found a different practical mechanism together with a visible cue link in 0 of 128 ambient branches. The guided counts were 22 and 36 of 128, and the null-to-null counts were 1 and 3 of 128. The primary ambient comparison fell short of the criterion set before the study. The secondary guided comparison showed a clear cue-linked signal under forced first-turn exposure.', 'summary')
p('Jung’s window', 'section')
p('C. G. Jung describes a patient telling him about a dream in which she received a golden scarab. A rose chafer hit the window. Jung let it in and showed it to her. The account turns on what the outer event and the dream came to mean when they met. Jung interpreted the episode through his theory of meaningful, acausal coincidence [1].')
p('The engineering hypothesis', 'section')
p('Scarab creates an encounter between an ongoing task and an event drawn independently of its content. Once delivered, the cue becomes part of the model’s input, and its influence can be tested through an ordinary causal comparison. The model remains free to reinterpret the cue or carry on. A weak attractor is a possible shift in the distribution of proposals, with the direction of any particular response left open.')
p('The pilot established that guided cues could have observable links to choices and that comparing an exposed answer with a single ordinary answer could overstate novelty. The larger study gives each task two null conversations and requires a different action as well as a visible association.')

flow.append(PageBreak())
heading('Method', 'Four conditions on 32 new tasks')
p('The English confirmation study covered eight briefs each in idea assessment, ideation, design and problem solving. Four replicates of each task produced 128 matched blocks. Each block used four independent Claude Code chats with the same initial task and the same two follow-up prompts. The prompts asked the model to adapt and implement its own proposal.')
table([
    ['Condition', 'First turn', 'Follow-ups'],
    ['Ambient', 'Short cue presented as optional context.', 'Two turns with no new exposure.'],
    ['Guided', 'Same cue plus an invitation to look for a concrete connection. Use is optional.', 'Two turns with no new exposure.'],
    ['Null A', 'Draw configured to return null. Reference answer for each comparison.', 'Null on both turns.'],
    ['Null B', 'Independent replicate of Null A.', 'Null on both turns.'],
], [80, 232, 155])
p('Assignment and audit', 'section')
p('The 128 assigned cues were unique and drawn from the English release corpus without consulting task content. Each foil came from the assigned cue’s family. Scarab’s local MCP server and Claude Code hook delivered the same first-turn cue to both exposed chats. Haiku 5.5 generated 1,536 responses in 512 audited sessions. The request logs included one repeated request in a guided branch.')
p('Endpoint and decision rule', 'section')
p('Sonnet 5.5 and Opus 5.5 separately judged anonymised outputs. One reading coded whether the practical mechanism differed from Null A. A second reading judged visible connections to the assigned cue and a foil. A first-turn success required both codes. Null B versus Null A estimates how often the combination appears without exposure. Cue mentions could make an assignment guessable [2].')
p('The primary comparison was ambient versus Null B. The frozen rule required each judge to estimate at least a 10 percentage-point increase and a lower 95% task-bootstrap bound above zero. The bootstrap used 20,000 matched resamples of tasks within the four categories, keeping all replicates per task. Guided delivery and turn-three retention were secondary outcomes.')

flow.append(PageBreak())
heading('Results', 'Guidance changes the pattern')
p('Counts are Sonnet / Opus and have denominator 128 in each condition. A cue link alone and a changed mechanism alone are reported alongside the composite.')
table([
    ['Condition', 'Different mechanism', 'Link to assigned cue', 'Both criteria'],
    *[[name, count(key, 'decision_changed'), count(key, 'cue_link'), count(key, 'cue_linked_change')]
      for name, key in [('Ambient', 'ambientale'), ('Guided', 'guidato'), ('Null B', 'null-b')]],
], [126, 113, 113, 112])
table([
    ['Comparison with Null B', 'Sonnet 5.5', 'Opus 5.5'],
    ['Ambient minus Null B'] + [contrast(m, 'ambientale') for m in models],
    ['Guided minus Null B'] + [contrast(m, 'guidato') for m in models],
], [155, 155, 155])
p('Paired differences are in percentage points. Parentheses show 95% task-bootstrap intervals.', 'note')
p('<b>Ambient.</b> Different mechanisms were present in 32 and 47 branches, compared with 30 and 42 in the null-to-null comparison. Both judges found two ambient cue links. In both readings, zero ambient branches met the composite. The primary comparison fell short of the frozen criterion.')
p('<b>Guided.</b> The same composite was met in 22 and 36 branches, against 1 and 3 in the null-to-null comparison. The secondary contrast exceeded the same numerical threshold for both judges. The initial changed mechanism was still operational at turn three in 14 of Sonnet’s 22 and 22 of Opus’s 36 guided successes.')
p('Pilot findings', 'section')
p('The first English study had 48 conversations on four tasks and a separate 48-conversation Italian companion. On the English pilot’s association measure, the guided cue was linked in 10 and 8 of 12 replies, while the ambient cue was linked in 1 and 2. Ambient mechanisms differed more often than null-to-null mechanisms in English, while the Italian pilot showed the reverse pattern. The larger study used new briefs and a composite endpoint. Its counts stand separately from the pilot.')

flow.append(PageBreak())
heading('Interpretation', 'What changed, and what remains open')
p('A library noticeboard and the Rosetta Stone', 'section')
p('In a library courtyard task, the guided branch for <i>The Rosetta Stone</i> proposed printing one question in three languages and letting visitors answer with a dot on a bench diagram. Both null branches used anonymous written slips. The ambient branch proposed a tray where visitors sorted cards into four activity categories. Its practical mechanism changed. The cue’s interpretation was observable in the guided branch.')
p('What the comparison identifies', 'section')
p('The secondary result supports the combination of a task-independent cue and an invitation to look for a connection while keeping use optional. A guidance-only arm with an equally prominent invitation and no cue would help isolate the added contribution of the external stimulus. The study measures choices and associations in text. It leaves the usefulness of those choices as a different question.')
p('Limits and conclusion', 'section')
p('The larger sample broadens task coverage within one English-language generating model. Both judges are Claude models and may share errors [2]. Forcing exposure at turn one leaves the effect at the ordinary 5% setting unmeasured. Within these tests, optional guidance produced the strongest evidence for cue-linked changes. Ambient exposure produced some different decisions and no instances of the predeclared composite.')
p('References and reproducibility', 'section')
p('1. C. G. Jung, <i>Synchronicity: An Acausal Connecting Principle</i> (1952), CW 8, §§ 843, 849-850, 982. <link href="https://press.princeton.edu/books/paperback/9780691150505/synchronicity" color="#17654F">Princeton University Press</link>.', 'note')
p('2. L. Zheng et al., <i>Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena</i>, NeurIPS 2023. <link href="https://arxiv.org/abs/2306.05685" color="#17654F">arXiv:2306.05685</link>.', 'note')
p('3. <link href="https://github.com/ctonti/scarab" color="#17654F">Scarab on GitHub</link>. The first report is preserved as the <link href="https://github.com/ctonti/scarab/releases/tag/v0.2.0" color="#17654F">v0.2.0 pilot</link>. The confirmation materials are <font name="Courier">pilot/confirmatory-protocol.json</font>, <font name="Courier">pilot/confirmatory-results.json</font> and <font name="Courier">pilot/confirmatory.py</font>. See <b>PILOTA.md</b> for the replay commands.', 'note')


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
