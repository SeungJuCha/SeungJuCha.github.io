"""Build the original two-page academic CV, then run python3 build.py.

Requires pdfLaTeX with lmodern, fontawesome5, microtype, geometry and hyperref.
The Pages workflow publishes the finished PDF without needing a TeX install.
"""
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
PDF = ROOT / 'assets' / 'SeungJu_Cha_CV.pdf'

TEMPLATE = r"""
\documentclass[10pt,letterpaper]{article}
\usepackage[margin=0.75in]{geometry}
\usepackage[T1]{fontenc}
\usepackage{lmodern,microtype,fontawesome5,xcolor}
\usepackage[hidelinks,unicode]{hyperref}
\input{glyphtounicode}
\pdfgentounicode=1
\pagestyle{empty}
\setlength{\parindent}{0pt}
\setlength{\parskip}{0pt}
\setlength{\topskip}{0pt}
\raggedbottom
\definecolor{navy}{rgb}{0,0,0.55}

% Distances between baselines follow the original letter-size CV.
\newcommand{\cvline}[2]{\par\nointerlineskip
  \vbox to #1{\vfil\smash{\hbox to \linewidth{#2}}}}
\newcommand{\centerlinecv}[2]{\cvline{#1}{\hfil#2\hfil}}
\newcommand{\heading}[2][24pt]{%
  \cvline{#1}{\large\bfseries #2\hfil}\kern4.2pt\hrule height 0.4pt}
\newcommand{\category}[2]{%
  \cvline{#1}{\textcolor{navy}{\rule[-1.15pt]{2.5pt}{11.5pt}}\hspace{5.75pt}\textbf{#2}\hfil}}
\newcommand{\paper}[3]{%
  \par\penalty0\nointerlineskip
  \vbox{\hsize=\linewidth\leftskip=13pt
    \noindent\llap{\makebox[13pt][l]{\textbullet}}\textbf{#1}\\[-1pt]
    #2\\[-1pt]#3\par}%
  \vskip 6.20pt}
\newcommand{\award}[4]{%
  \cvline{#1}{\makebox[13pt][l]{\textbullet}\textbf{#2}\hfill #3}
  \cvline{12pt}{\hspace{13pt}\textit{#4}\hfil}}
\begin{document}
"""

SPECIAL = {c: '\\' + c for c in '&%$#_{}'}
SPECIAL.update({'\\': r'\textbackslash{}', '~': r'\textasciitilde{}', '^': r'\textasciicircum{}'})


def tex(text):
    return ''.join(SPECIAL.get(c, c) for c in str(text))


def link(url, label):
    return r'\href{' + tex(url) + '}{' + tex(label) + '}'


def render(d):
    name = tex(d['name'])
    email = d['emails'][0]
    contacts = [r'\faEnvelope\ ' + link('mailto:' + email, email)]
    for key, icon, label in [('scholar', 'GraduationCap', 'Google Scholar'),
                             ('github', 'Github', 'GitHub'), ('linkedin', 'Linkedin', 'LinkedIn')]:
        contacts.append(r'\fa' + icon + r'\ ' + link(d['links'][key], label))
    lines = [
        TEMPLATE,
        rf'\hypersetup{{pdftitle={{{name} | Curriculum Vitae}},pdfauthor={{{name}}}}}',
        r'\centerlinecv{11.77bp}{\LARGE\bfseries ' + link('https://seungjucha.github.io/', d['name']) + '}',
        r'\centerlinecv{17pt}{' + tex(d['role']) + '}',
        r'\centerlinecv{12pt}{' + tex(d['institution'] + ', ' + d['location']) + '}',
        r'\centerlinecv{19pt}{' + r'\hspace{15.67pt}'.join(contacts) + '}',
        r'\heading[33.789bp]{Research Interests}',
        r'\cvline{12.5pt}{\textbullet\ \textbf{Diffusion Model Acceleration:} Training-Free Inference, Token Merging, Feature Caching.\hfil}',
        r'\cvline{14pt}{\textbullet\ \textbf{Autoregressive Video Diffusion:} Efficient Long-Horizon Video Generation, Temporal Consistency.\hfil}',
        r'\heading{Education}',
    ]
    for i, ed in enumerate(d['education']):
        school = tex(ed['school'])
        years = tex(ed['period'].replace(' — ', ' -- '))
        degree = tex(ed['degree'].replace(', Artificial Intelligence', ', Department of Artificial Intelligence'))
        gap = '12pt' if i == 0 else '15.358bp'
        lines.append(rf'\cvline{{{gap}}}{{\textbf{{{school}}}, {tex(d["location"])}\hfill {years}}}')
        lines.append(rf'\cvline{{12pt}}{{{degree}\hfil}}')
        if ed.get('detail'):
            lines.append(r'\cvline{12pt}{' + tex(ed['detail']) + r'\hfil}')

    lines.append(r'\heading{Publications}')
    groups = dict.fromkeys(p['category'] for p in d['publications'])
    for i, category in enumerate(groups):
        if i:
            lines.append(r'\newpage')
        gap = '10.35pt' if i else '18.76pt'
        lines.append(rf'\category{{{gap}}}{{{tex(category)}}}\vskip 8.7pt')
        for p in d['publications']:
            if p['category'] != category:
                continue
            title = tex(p['title'])
            authors = tex(p['authors']).replace(name, r'\textbf{' + name + '}')
            venue = tex(p['venue'])
            if p.get('presentation'):
                venue += ' (' + tex(p['presentation']) + ')'
            meta = [r'\textit{' + venue + '}']
            for key, label in [('url', '[Link]'), ('code_url', '[Code]'), ('poster_url', '[Poster]')]:
                if p.get(key):
                    meta.append(link(p[key], label))
            lines.append(r'\paper{' + title + '}{' + authors + '}{' + r'\quad '.join(meta) + '}')

    lines.append(r'\heading[15.75pt]{Technical Skills}')
    for i, item in enumerate(d['technical_skills']):
        gap = '13.42pt' if i else '12pt'
        lines.append(rf'\cvline{{{gap}}}{{\textbf{{{tex(item["name"])}:}} {tex(item["items"])}\hfil}}')

    roles = [tex(r['name']) + ('' if r['detail'] == 'Reviewer' else ' ' + tex(r['detail']))
             for r in d['academic_service']]
    lines.append(r'\heading{Academic Service}')
    lines.append(r'\cvline{12pt}{\textbf{Reviewer:} ' + ', '.join(roles) + r'\hfil}')

    lines.append(r'\heading{Awards}')
    gap = '12pt'
    for p in d['publications']:
        if 'award' in p:
            a = p['award']
            label = link(a['url'], a['name']) + ', ' + tex(a['event'])
            lines.append(rf'\award{{{gap}}}{{{label}}}{{{tex(a["year"])}}}{{{tex(p["title"])}}}')
            gap = '16pt'
    return '\n'.join(lines + [r'\end{document}', ''])


def main():
    data = json.loads((ROOT / 'content.json').read_text(encoding='utf-8'))
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / 'cv.tex').write_text(render(data), encoding='utf-8')
        run(['pdflatex', '-no-shell-escape', '-halt-on-error', '-interaction=nonstopmode', 'cv.tex'],
            cwd=work, check=True)
        log = (work / 'cv.log').read_text(errors='replace')
        if 'Overfull' in log or '(2 pages,' not in log:
            raise ValueError('Check the CV layout for overflows or extra pages before publishing.')
        PDF.write_bytes((work / 'cv.pdf').read_bytes())


if __name__ == '__main__':
    main()
