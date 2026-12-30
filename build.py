#!/usr/bin/env python3
"""Generate the GitHub Pages homepage from content.json.

All visible academic content is in content.json. Run `python3 build.py` locally,
or push to main: the GitHub Pages workflow runs the builder automatically.
"""
from __future__ import annotations

import json
from hashlib import sha256
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import urlparse

ROOT=Path(__file__).resolve().parent
D=json.loads((ROOT/'content.json').read_text(encoding='utf-8'))

def h(v):
    return escape(str(v), quote=True)

def asset(path):
    version=sha256((ROOT/path).read_bytes()).hexdigest()[:12]
    return f'{h(path)}?v={version}'

def url(v):
    if not v: return ''
    p=urlparse(str(v))
    if p.scheme != 'https' or not p.hostname:
        raise ValueError('Invalid external HTTPS URL: '+str(v))
    return h(v)

def link(v,label):
    if not v: return h(label)
    return f'<a href="{url(v)}" target="_blank" rel="noopener noreferrer">{h(label)}</a>'

def mail(v):
    # Email addresses in content.json are not HTML; safely escape attributes and text.
    return f'<a href="mailto:{h(v)}">{h(v)}</a>'

def render_news():
    rows=[]
    for item in D['news']:
        heading=link(item.get('url',''),item['headline'])
        rows.append(f'''<li class="news-item">
          <time datetime="{h(item['year'])}">{h(item['year'])}</time>
          <div><div class="news-title">{heading}</div><div class="news-detail">{h(item['detail'])}</div></div>
        </li>''')
    return '\n'.join(rows)

def render_awards():
    rows=[]
    for paper in D['publications']:
        award=paper.get('award')
        if not award: continue
        title=link(award['url'],award['name'])
        rows.append(f'''<li class="news-item">
          <time datetime="{h(award['year'])}">{h(award['year'])}</time>
          <div><div class="news-title">{title} · {h(award['event'])}</div>
          <div class="news-detail">{link(paper['url'],paper['title'])}</div></div>
        </li>''')
    return '\n'.join(rows)

def render_publications():
    pubs=D['publications']
    sections=[]
    for category in dict.fromkeys(p['category'] for p in pubs):
        rows=[]
        for p in pubs:
            if p['category']!=category: continue
            authorlist=h(p['authors']).replace(h(D['name']),f'<strong>{h(D["name"])}</strong>')
            title=link(p.get('url',''),p['title'])
            venue=h(p['venue'])
            if p.get('presentation'): venue+=f' ({h(p["presentation"])})'
            if p.get('award'):
                award=p['award']
                credit=award['name']
                if p['venue']!=f"{award['event']} {award['year']}":
                    credit=f"{award['event']} · {credit}"
                venue+=f' · {link(award["url"],credit)}'
            actions=[]
            for key,label in [('url','Paper'),('code_url','Code'),('poster_url','Poster')]:
                if p.get(key):actions.append(link(p[key],label))
            action=' <span aria-hidden="true">·</span> '.join(actions)
            rows.append(f'''<li class="pub-item">
              <div class="pub-title">{title}</div>
              <div class="pub-authors">{authorlist}</div>
              <div class="pub-meta"><span>{venue}</span>{f'<span class="pub-links">{action}</span>' if action else ''}</div>
            </li>''')
        sections.append(f'<div class="pub-group"><h3>{h(category)}</h3><ol class="pub-list">{"".join(rows)}</ol></div>')
    return '\n'.join(sections)

def render_education():
    rows=[]
    for ed in D['education']:
        detail=f'<div class="ed-detail">{h(ed["detail"])}</div>' if ed.get('detail') else ''
        rows.append(f'<li class="edu-item"><div class="edu-date">{h(ed["period"])}</div><div><div class="edu-degree">{h(ed["degree"])}</div><div>{h(ed["school"])}</div>{detail}</div></li>')
    return '\n'.join(rows)

def render_service():
    return '\n'.join(f'<li><span>{h(x["name"])}</span><span class="service-role">{h(x["detail"])}</span></li>' for x in D['academic_service'])

def render_skills():
    return '\n'.join(f'<li><strong>{h(x["name"])}:</strong> {h(x["items"])}</li>' for x in D['technical_skills'])

def render():
    otherlinks=D['links']
    socials=' '.join(link(otherlinks[key],label) for key,label in [('scholar','Google Scholar'),('github','GitHub'),('linkedin','LinkedIn')])
    socials+=f' <a href="{asset("assets/SeungJu_Cha_CV.pdf")}" target="_blank" rel="noopener noreferrer">CV (PDF)</a>'
    emails=' '.join(mail(x) for x in D['emails'])
    description='SeungJu Cha, Ph.D. student at Hanyang University, researching efficient generative modeling, diffusion model acceleration and training-free inference optimization.'
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="{h(description)}">
  <meta name="color-scheme" content="light">
  <title>SeungJu Cha · Hanyang University</title>
  <link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
  <link rel="stylesheet" href="{asset('styles.css')}">
</head>
<body>
  <a class="skip-link" href="#main">Skip to content</a>
  <header class="header">
    <div class="container header-inner">
      <a href="#top" class="site-name">SeungJu Cha</a>
      <nav aria-label="Main navigation">
        <a href="#news">News</a>
        <a href="#awards">Awards</a>
        <a href="#publications">Publications</a>
        <a href="#education">Education</a>
        <a href="#service">Service</a>
      </nav>
    </div>
  </header>
  <main id="main" class="container">
    <section id="top" class="intro" aria-label="Profile">
      <div class="intro-heading">
        <h1>{h(D['name'])}</h1>
        <p class="role">{h(D['role'])}<br>{h(D['institution'])}, {h(D['location'])}</p>
      </div>
      <img class="portrait" src="assets/profile.webp" alt="Portrait of SeungJu Cha" width="197" height="262" fetchpriority="high">
      <div class="intro-body">
        <p>{h(D['intro'])}</p>
        <div class="contacts"><div>{emails}</div><div>{socials}</div></div>
      </div>
    </section>

    <section id="news" class="section">
      <h2>News</h2>
      <ul class="news-list">{render_news()}</ul>
    </section>

    <section id="awards" class="section">
      <h2>Awards</h2>
      <ul class="news-list">{render_awards()}</ul>
    </section>

    <section id="publications" class="section">
      <h2>Publications</h2>
      {render_publications()}
    </section>

    <section id="education" class="section">
      <h2>Education</h2>
      <ul class="edu-list">{render_education()}</ul>
    </section>

    <section id="service" class="section service-section">
      <div class="service-grid">
        <div><h2>Academic Service</h2><ul class="service-list">{render_service()}</ul></div>
        <div><h2>Technical Skills</h2><ul class="skills-list">{render_skills()}</ul></div>
      </div>
    </section>
  </main>
  <footer class="footer"><div class="container">© {date.today().year} {h(D['name'])}</div></footer>
</body>
</html>
'''

def main():
    if len(D['publications'])!=len({p['title'] for p in D['publications']}):
        raise ValueError('Duplicate publication title in content.json')
    site=render()
    (ROOT/'index.html').write_text(site,encoding='utf-8')
    print(f'Generated index.html: {len(D["publications"])} unique publications; {len(D["news"])} news entries')

if __name__=='__main__':main()
