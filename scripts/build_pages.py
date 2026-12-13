#!/usr/bin/env python3
"""Project the existing map and two guides into a GitHub Pages artifact."""
import argparse
from html import escape
from pathlib import Path
import posixpath
import re
import shutil
from urllib.parse import unquote, urlsplit, urlunsplit

from markdown_it import MarkdownIt


ROOT = Path(__file__).resolve().parents[1]
REPO = 'https://github.com/wcook04/safety-core'
HOME = 'https://wcook04.github.io/'
TRACE = 'docs/reference/agent-runs-20261018-trace-hook.json'
SAMPLE = 'examples/graph.sample.json'
READERS = {
    'docs/guides/map.md': ('map.html', 'Map guide'),
    'docs/reference/agent-runs-20261018.md': ('experiment.html', 'Experiment report'),
}
MARKDOWN = MarkdownIt('commonmark', {'html': True}).enable('table')


def head(prefix):
    assets = prefix + 'assets/'
    return (f'<link rel="icon" type="image/svg+xml" href="{assets}plectis.svg">\n'
            f'<script src="{assets}site.js"></script>\n'
            f'<link rel="stylesheet" href="{assets}site.css">')


def site_header(prefix, *, on_map):
    map_active = ' aria-current="page"' if on_map else ''
    reader_active = '' if on_map else ' aria-current="location"'
    skip = 'Skip to the map' if on_map else 'Skip to the article'
    return f'''<a class="site-skip" href="#main-content">{skip}</a>
<header class="site-header">
  <span class="fam-lockup">
    <a class="fam-lockup__home" href="{HOME}" rel="author" aria-label="Will Cook, home page" title="All of Will Cook’s projects and videos">
      <img src="{prefix}assets/plectis.svg" alt="" width="26" height="26" decoding="async">
      <span class="fam-lockup__owner" translate="no">Will Cook</span>
    </a>
    <span class="fam-lockup__rule" aria-hidden="true"></span>
    <a class="site-title fam-lockup__site" href="{prefix}">Safety Core</a>
  </span>
  <nav class="site-links" aria-label="Safety Core">
    <a href="{prefix}"{map_active}>Map</a>
    <a href="{prefix}readers/map.html"{reader_active}>Readers</a>
  </nav>
  <div class="site-utilities">
    <button class="site-theme" type="button" role="switch" aria-label="Dark theme" aria-checked="false" data-theme-toggle hidden><span></span></button>
  </div>
</header>'''


def insert(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f'Map template must contain one {old!r}')
    return source.replace(old, new, 1)


def public_map():
    template = (ROOT / 'viewer/map.html').read_text(encoding='utf-8')
    template = insert(template, '<link rel="icon" href="data:,">\n', '')
    template = insert(template, '</head>', head('./') + '\n</head>')
    template = insert(template, '<body>', '<body class="site-map">\n' + site_header('./', on_map=True))
    template = insert(template, '<main class="stage">', '<main class="stage" id="main-content" tabindex="-1">')
    return insert(template, '<div class="trace" id="trace" aria-live="polite"></div>',
                  '<div class="trace" id="trace" aria-live="polite"></div>\n'
                  '      <button class="site-export" type="button" data-map-download hidden>Download SVG</button>')


def article_url(url, source, out, *, media=False):
    parts = urlsplit(url)
    if parts.scheme or parts.netloc or not parts.path or parts.path.startswith('/'):
        return url
    path = posixpath.normpath(posixpath.join(posixpath.dirname(source), unquote(parts.path)))
    if path in READERS:
        destination = READERS[path][0]
    elif media and path.startswith('docs/img/'):
        asset = ROOT / path
        target = out / 'assets' / asset.name
        shutil.copyfile(asset, target)
        destination = '../assets/' + asset.name
    else:
        kind = 'tree' if (ROOT / path).is_dir() else 'blob'
        return urlunsplit(('https', 'github.com', f'/wcook04/safety-core/{kind}/main/{path}',
                           parts.query, parts.fragment))
    return urlunsplit(('', '', destination, parts.query, parts.fragment))


def render_reader(source, out):
    tokens = MARKDOWN.parse((ROOT / source).read_text(encoding='utf-8'))
    contents = []
    title = READERS[source][1]
    for i, token in enumerate(tokens):
        if token.type == 'heading_open':
            label = ''.join(child.content for child in tokens[i + 1].children
                            if child.type in {'text', 'code_inline'})
            if token.tag == 'h1':
                title = label
            elif token.tag == 'h2':
                slug = re.sub(r'[^\w -]', '', label.lower()).replace(' ', '-')
                token.attrSet('id', slug)
                contents.append(f'<li><a href="#{escape(slug)}">{escape(label)}</a></li>')
        if token.type == 'html_block':
            token.content = re.sub(r'(src|srcset)="([^"]+)"',
                                   lambda m: f'{m[1]}="{escape(article_url(m[2], source, out, media=True))}"',
                                   token.content)
        for child in token.children or ():
            attribute = {'link_open': 'href', 'image': 'src'}.get(child.type)
            if attribute and child.attrGet(attribute):
                child.attrSet(attribute, article_url(child.attrGet(attribute), source, out,
                                                     media=attribute == 'src'))

    editions = []
    for path, (href, label) in READERS.items():
        current = ' aria-current="page"' if path == source else ''
        editions.append(f'<a href="{href}"{current}>{label}</a>')
    actions = f'''<div class="reader-actions">
  <a href="../?trace={TRACE}">Open the recorded example</a>
  <a href="{REPO}/blob/main/{source}">Source on GitHub</a>
</div>'''
    body = MARKDOWN.renderer.render(tokens, MARKDOWN.options, {}).replace('</h1>', '</h1>\n' + actions, 1)
    return f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <title>{escape(title)} · Safety Core</title>
  {head('../')}
</head>
<body class="site-reader">
{site_header('../', on_map=False)}
<nav class="reader-editions" aria-label="Safety Core readers">{''.join(editions)}</nav>
<main class="reader-layout" id="main-content" tabindex="-1">
  <details class="reader-contents" open>
    <summary>On this page</summary>
    <nav aria-label="On this page"><ul>{''.join(contents)}</ul></nav>
  </details>
  <article class="reader-article">
{body}
  </article>
</main>
</body>
</html>
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    out = parser.parse_args().out
    shutil.copytree(ROOT / 'viewer/site', out / 'assets', dirs_exist_ok=True)
    (out / 'index.html').write_text(public_map(), encoding='utf-8')
    for asset in (SAMPLE, TRACE):
        target = out / asset
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / asset, target)
    (out / 'readers').mkdir(exist_ok=True)
    for source, (filename, _) in READERS.items():
        (out / 'readers' / filename).write_text(render_reader(source, out), encoding='utf-8')


if __name__ == '__main__':
    main()
