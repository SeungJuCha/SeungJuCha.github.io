"""Regenerate the two-page CV with Python and ReportLab 4, then run build.py.

The committed PDF is a static asset. Pages builds need only the standard library.
"""
from html import escape
from io import BytesIO
import json
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / 'content.json').read_text(encoding='utf-8'))
WIDTH, HEIGHT = letter
MARGIN = 42
RIGHT = WIDTH - MARGIN
INK, TEXT, BLUE = '#171D25', '#343E48', '#145581'


def link(url, label):
    return f'<link href="{escape(url)}" color="{BLUE}">{escape(label)}</link>'


def register_fonts():
    # Embed Liberation fonts if installed. The standard PDF faces have matching metrics.
    for directory in ('liberation', 'liberation2'):
        path = Path('/usr/share/fonts/truetype') / directory
        if all((path / f'Liberation{face}-{style}.ttf').exists()
               for face in ('Serif', 'Sans') for style in ('Regular', 'Bold', 'Italic', 'BoldItalic')):
            for face in ('Serif', 'Sans'):
                family = 'Liberation' + face
                names = []
                for style in ('Regular', 'Bold', 'Italic', 'BoldItalic'):
                    name = f'{family}-{style}'
                    pdfmetrics.registerFont(TTFont(name, str(path / (name+'.ttf'))))
                    names.append(name)
                pdfmetrics.registerFontFamily(family, *names)
            return ('LiberationSerif-Regular', 'LiberationSerif-Bold', 'LiberationSerif-Italic',
                    'LiberationSans-Regular', 'LiberationSans-Bold')
    return ('Times-Roman', 'Times-Bold', 'Times-Italic', 'Helvetica', 'Helvetica-Bold')


ROMAN, BOLD, ITALIC, SANS, SANS_BOLD = register_fonts()


class CV:
    def __init__(self, stream):
        self.pdf = Canvas(stream, pagesize=letter, pageCompression=True, initialFontName=ROMAN)
        self.pdf.setAuthor(DATA['name'])
        self.pdf.setTitle(DATA['name'] + ' | Curriculum Vitae')
        self.pdf.setSubject('Research, education, publications, awards and academic service')
        self.y = HEIGHT - 33

    def line(self, text, size=11.3, leading=15, *, font=ROMAN,
             color=TEXT, indent=0, center=False, inset=0):
        style = ParagraphStyle('cv', fontName=font, fontSize=size, leading=leading,
                               textColor=HexColor(color), alignment=TA_CENTER if center else TA_LEFT)
        para = Paragraph(text, style)
        _, height = para.wrap(RIGHT - MARGIN - indent - inset, HEIGHT)
        self.y -= height
        para.drawOn(self.pdf, MARGIN + indent, self.y)

    def section(self, title):
        self.y -= 11
        self.pdf.bookmarkPage(title)
        self.pdf.addOutlineEntry(title, title)
        self.line(escape(title), 14, 17, font=BOLD, color=INK)
        self.y -= 3
        self.pdf.setLineWidth(0.55)
        self.pdf.setStrokeColor(HexColor('#75808B'))
        self.pdf.line(MARGIN, self.y, RIGHT, self.y)
        self.y -= 7

    def group(self, title):
        self.line(escape(title), 10.5, 14, font=SANS_BOLD, color=TEXT)
        self.y -= 5

    def right(self, label):
        self.pdf.setFillColor(HexColor(TEXT))
        self.pdf.setFont(SANS, 9.6)
        self.pdf.drawRightString(RIGHT, self.y - 10, label)

    def profile(self):
        d = DATA
        self.line(escape(d['name']), 24, 28, font=BOLD, color=INK, center=True)
        self.y -= 3
        self.line(' &nbsp;·&nbsp; '.join(escape(d[k]) for k in ['role', 'institution', 'location']),
                  11.8, 16, center=True)
        email = d['emails'][0]
        links = [link('mailto:' + email, email), link('https://seungjucha.github.io/', 'Homepage')]
        for key, label in [('scholar', 'Google Scholar'), ('github', 'GitHub'), ('linkedin', 'LinkedIn')]:
            links.append(link(d['links'][key], label))
        self.y -= 3
        self.line(' &nbsp; · &nbsp; '.join(links), 10, 14, font=SANS, center=True)
        self.section('Research Interests')
        self.line(' · '.join(escape(s[0].upper()+s[1:]) for s in d['research_interests']), 12.1, 17,
                  font=BOLD, color=INK)
        self.line('I study how token merging and feature caching can speed up diffusion models for image and video generation.')
        self.section('Education')
        for ed in d['education']:
            self.right(ed['period'].replace(' — ', ' – '))
            degree = ed['degree'].replace(', Artificial Intelligence', ', Department of Artificial Intelligence')
            self.line(f'<b>{escape(degree)}</b> &nbsp;·&nbsp; {escape(ed["school"])}',
                      11.7, 15, color=INK, inset=90)
            if ed['detail']:
                self.line('Advised by ' + escape(ed['detail'].removeprefix('Advisor: ')), 11, 14)
            self.y -= 5
        self.section('Awards')
        for p in d['publications']:
            if 'award' not in p:
                continue
            a = p['award']
            self.right(str(a['year']))
            event = a['event']
            self.line(f'<b>{link(a["url"], a["name"])}</b> &nbsp;·&nbsp; {escape(event)}', 11.9, 15,
                      color=INK, inset=54)
            self.line(escape(p['title']), 11, 14.5, font=ITALIC)
            self.y -= 6

    def paper(self, p, number):
        self.pdf.setFont(SANS, 9)
        self.pdf.setFillColor(HexColor('#616C76'))
        self.pdf.drawRightString(MARGIN + 13, self.y - 10, f'{number}.')
        self.line(escape(p['title']), 11.65, 14.8, font=BOLD, color=INK, indent=20)
        name = escape(DATA['name'])
        authors = escape(p['authors']).replace(name, f'<b>{name}</b>')
        self.line(authors, 11.1, 14.3, indent=20)
        venue = escape(p['venue'])
        if p.get('presentation'):
            venue += f' ({escape(p["presentation"])})'
        notes = [f'<i>{venue}</i>']
        for key, label in [('url', 'Paper'), ('code_url', 'Code'), ('poster_url', 'Poster')]:
            if p.get(key):
                notes.append(link(p[key], label))
        self.line(' &nbsp;·&nbsp; '.join(notes), 11, 14.2, indent=20)
        self.y -= 9

    def finish_page(self):
        if self.y < 35:
            raise ValueError(f'CV page {self.pdf.getPageNumber()} is too full. Review the page break.')
        self.pdf.setFont(SANS, 9)
        self.pdf.setFillColor(HexColor('#626C77'))
        self.pdf.drawString(MARGIN, 23, DATA['name'] + '   /   Curriculum Vitae')
        self.pdf.drawRightString(RIGHT, 23, str(self.pdf.getPageNumber()) + ' / 2')
        self.pdf.showPage()
        self.y = HEIGHT - 26

    def render(self):
        self.profile()
        self.section('Publications')
        last = None
        for i, paper in enumerate(DATA['publications'], 1):
            if i == 6:
                self.finish_page()
                self.section('Publications (continued)')
            if last != paper['category'] or i == 6:
                last = paper['category']
                self.group(last)
            self.paper(paper, i)
        self.section('Academic Service')
        for role in dict.fromkeys(item['detail'] for item in DATA['academic_service']):
            events = ', '.join(escape(item['name']) for item in DATA['academic_service'] if item['detail'] == role)
            self.line(f'<b>{escape(role)}</b> &nbsp; {events}', 11.5, 16)
        self.section('Technical Skills')
        for item in DATA['technical_skills']:
            self.line(f'<b>{escape(item["name"])}</b> &nbsp; {escape(item["items"])}', 11.5, 16)
        self.finish_page()
        self.pdf.save()


if __name__ == '__main__':
    buf = BytesIO()
    CV(buf).render()
    (ROOT / 'assets' / 'SeungJu_Cha_CV.pdf').write_bytes(buf.getvalue())
