"""Builds outcomes/findings_summary.pdf (needs reportlab and matplotlib; see README).
Usage: python 10_build_summary_pdf.py <output.pdf>"""
import sys
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import matplotlib, os
F = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data/fonts/ttf")
pdfmetrics.registerFont(TTFont("DV", f"{F}/DejaVuSans.ttf")); pdfmetrics.registerFont(TTFont("DVB", f"{F}/DejaVuSans-Bold.ttf"))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DVB", italic="DV", boldItalic="DVB")
INK, MUTED, ACCENT, BAD, GOOD, LINE = colors.HexColor("#1f2328"), colors.HexColor("#59636e"), colors.HexColor("#0b5cad"), colors.HexColor("#b42318"), colors.HexColor("#1a7f37"), colors.HexColor("#d0d7de")
S = lambda n, **k: ParagraphStyle(n, **{"fontName": "DV", "fontSize": 9.2, "leading": 12.2, "textColor": INK, **k})
title, sub, h, body, small = S("t", fontSize=17, leading=21, fontName="DVB"), S("s", textColor=MUTED, fontSize=9), S("h", fontName="DVB", fontSize=11, leading=14, spaceBefore=7, spaceAfter=3, textColor=ACCENT), S("b"), S("sm", fontSize=8, leading=10.5, textColor=MUTED)
cell, cellb = S("c", fontSize=8.6, leading=11), S("cb", fontSize=8.6, leading=11, fontName="DVB")
P = Paragraph
story = [P("Why our method does not work yet", title), Spacer(1, 2),
         P("CS588 defect prediction · summary of the final test and follow-up checks · 15 December 2026", sub), Spacer(1, 8)]
box = Table([[P("<b>Bottom line.</b> The full method (C) did not beat the simple alternatives on the final test dates, in either project. "
                "The problems start <b>before</b> the language model: the base model and the ranking formula are weak, the language model has little "
                "to read, and the test is too small to show differences.", body)]], colWidths=[17 * cm])
box.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f6f8fa")), ("LINEBEFORE", (0, 0), (0, -1), 3, ACCENT),
                         ("LEFTPADDING", (0, 0), (-1, -1), 9), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
story += [box, Spacer(1, 6)]
rows = [["Buggy files found in the first 20% of lines\n(final test, 3 dates pooled)", "No re-scoring", "A: riskiest files", "C: full method", "Placebo", "Win rule met?"],
        ["manifoldcf", "26.3%", "15.8%", "23.7%", "28.8%", "No"],
        ["cayenne", "20.6%", "20.4%", "20.1%", "19.6%", "No"]]
t = Table([[P(c, cellb if i == 0 or j == 0 else cell) for j, c in enumerate(r)] for i, r in enumerate(rows)], colWidths=[5.6 * cm, 2.2 * cm, 2.4 * cm, 2.3 * cm, 2.0 * cm, 2.5 * cm])
t.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, 0), 0.8, INK), ("LINEBELOW", (0, 1), (-1, -1), 0.3, LINE), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                       ("TEXTCOLOR", (-1, 1), (-1, -1), BAD), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
story += [t, Spacer(1, 2), P("Win rule (set in the draft): C must beat A and the placebo by at least 2 percentage points, with the 95% confidence interval above 0.", small)]
story.append(P("Seven weaknesses", h))
W = [("The base model overfits.", "Smaller trees or a plain logistic regression rank files much better (manifoldcf 0.74 → 0.90, cayenne 0.67 → 0.79; 0.5 = chance). "
      "In cayenne, ranking by <i>changes in the last 12 months</i> alone finds 50% of buggy files; the model finds 21%."),
     ("The ranking formula loses buggy files.", "Buggy files are big (manifoldcf: 766 lines in the middle case, against 45 for clean files). "
      "Ranking by score per line finds 38% instead of 29% (manifoldcf development dates). Published work sees the same effect."),
     ("The language model has little to read.", "Commit messages are about one line (12–22 tokens). It says “workaround” for only 1–2% of them. "
      "The plain count of history items beats every language-model fact in 9 of 12 cases."),
     ("The gain does not carry over.", "With the language-model facts, the re-scoring model beat its control on every development-date check. "
      "On the final test it lost: manifoldcf bug-fix history −0.088, cayenne commit history −0.035."),
     ("The two scores are on different scales.", "The re-score is lower than the base score for 60–87% of the same files, so a re-scored file drops for no real reason. "
      "Our current fix keeps the scale but still applies the re-score's (worse) order."),
     ("The selector has nothing to learn.", "On the development dates, only 0–9 files per project and history type show a helpful swap (manifoldcf bug fixes: zero). "
      "Its 11 inputs overlap so much that they carry about 5 independent pieces of information."),
     ("The test is too small and noisy.", "manifoldcf finds 2–4 buggy files per date, so every gap between methods is 1–4 files. "
      "In cayenne, 350 of the 422 test buggy files sit on one date (2017-01-01), almost all from 3 large commits.")]
wt = Table([[P(f"<b>{i}</b>", S("n", fontName="DVB", fontSize=11, textColor=BAD)), P(f"<b>{a}</b> {b}", body)] for i, (a, b) in enumerate(W, 1)], colWidths=[0.7 * cm, 16.3 * cm])
wt.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
story.append(wt)
story.append(P("What is solid", h))
story.append(P("<font color='#1a7f37'>✓</font> Labels: our rebuild matches the team's labels on 99.97–99.99% of files, and every buggy file traces to a hand-validated fix commit. "
               "<font color='#1a7f37'>✓</font> Everything reruns byte for byte. <font color='#1a7f37'>✓</font> No paper uses our exact setup, so the question is still open.", body))
story.append(P("Proposed next steps (for the group to decide)", h))
N = ["<b>Fix the base first:</b> a simpler model and the ranking formula, chosen on the development dates only. Add <i>recent changes</i> and <i>smallest first</i> as required baselines.",
     "<b>Hand-check the language-model answers now.</b> Drop commit history, or give the model the code change as well as the message.",
     "<b>Train re-scoring on all files</b> (with a “has history” flag): one training set and one scale.",
     "<b>Pause the selector</b> until re-scoring shows a gain; use “files nearest the 20% line” meanwhile.",
     "<b>Add projects</b> (tika, nutch): more buggy files and a fresh, untouched test, since the newest dates are already opened."]
nt = Table([[P(f"{i}.", body), P(x, body)] for i, x in enumerate(N, 1)], colWidths=[0.6 * cm, 16.4 * cm])
nt.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 1.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
story.append(nt)
story += [Spacer(1, 3), P("Development dates = the middle group of snapshot dates, used to build and tune the method. Final test dates = the newest 3 dates, opened once at the end. "
                          "Details: PROGRESS.md, final_dates_test branch.", small)]
doc = SimpleDocTemplate(sys.argv[1], pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.3 * cm, bottomMargin=1.0 * cm,
                        title="Why our method does not work yet", author="CS588 group")
doc.build(story)
