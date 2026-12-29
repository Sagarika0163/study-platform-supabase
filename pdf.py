from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import BaseDocTemplate, PageTemplate, Frame, Paragraph, PageBreak, Table
from reportlab.platypus.tableofcontents import TableOfContents

class Doc(BaseDocTemplate):
    def afterFlowable(self, f):
        if getattr(f, "style", None) and f.style.name == "Heading1":
            self.notify("TOCEntry", (0, f.getPlainText(), self.page))

def footer(c, d):
    c.drawCentredString(d.pagesize[0] / 2, 30, str(c.getPageNumber()))

def build(topic, subject, date, sections):
    buf, s = BytesIO(), getSampleStyleSheet()
    doc = Doc(buf, title=topic)
    doc.addPageTemplates(PageTemplate(frames=Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height), onPage=footer))
    p = lambda t, st="BodyText": Paragraph(escape(str(t)), s[st])
    story = [p(topic, "Title"), p(f"Subject: {subject}"), p(f"Date: {date}"), p("Contents", "Heading2"), TableOfContents(), PageBreak()]
    for sec in sections:
        story.append(p(sec["heading"], "Heading1"))
        story += [p(t) for t in sec.get("paragraphs", [])]
        story += [Paragraph(escape(str(b)), s["BodyText"], bulletText="•") for b in sec.get("bullets", [])]
        rows = sec.get("table") or []
        if rows and rows[0]:
            n = len(rows[0])
            cells = [[p(c) for c in (list(r) + [""] * n)[:n]] for r in rows]
            story.append(Table(cells, colWidths=[doc.width / n] * n, repeatRows=1,
                style=[("GRID", (0, 0), (-1, -1), .5, colors.grey), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    doc.multiBuild(story)
    buf.seek(0)
    return buf
