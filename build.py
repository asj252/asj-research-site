"""Generate the bilingual research index with Python's standard library."""

import argparse
from hashlib import sha256
from html import escape
import json
from pathlib import Path
from posixpath import relpath
import re
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parent
SITE_URL = 'https://asj.stoneware.tech/'
FIELDS = {'slug', 'title_en', 'title_zh', 'summary_en', 'summary_zh', 'status', 'url', 'discipline', 'details'}
TEXT_FIELDS = ('title_en', 'title_zh', 'summary_en', 'summary_zh')
DISCIPLINES = {
    'linguistics': ('Linguistics & Pragmatic Inference', '語言學與語用推論'),
    'behavioral-social-sciences': ('Behavioral & Social Sciences', '行為與社會科學'),
    'ai-evaluation-measurement': ('AI Evaluation & Measurement', 'AI 評估與測量'),
}
SECTIONS = {
    'question': ('Research Question', '研究問題'),
    'context': ('Background and Prior Work', '背景與前人研究'),
    'method': ('Methods', '方法'),
    'findings': ('Key Findings', '主要發現'),
    'limitations': ('Limitations', '限制'),
    'implications': ('Implications', '意義與後續問題'),
}
REQUIRED_SECTIONS = {'question', 'method', 'findings', 'limitations'}
REFERENCE_HEADING = ('Selected References', '精選參考文獻')
REFERENCE_LABEL = re.compile(r'^\s*\[[1-9][0-9]*\]')
BLOCK_FIELDS = {
    'paragraph': {'type', 'text'}, 'heading': {'type', 'text'},
    'list': {'type', 'items'}, 'table': {'type', 'caption', 'columns', 'rows'},
}
MAX_TABLES = 3
SLUG = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*')
INVALID_TEXT = re.compile(r'[\x00-\x08\x0b-\x1f\x7f-\x9f\ud800-\udfff]')
NONPUBLIC_TEXT = re.compile(
    r'\b(?:https?|file|javascript|data):(?=//|/|\\|[^\s])|#media:'
    r'|(?<!\w)(?:[a-z]:[/\\]|~[/\\]|\.{1,2}[/\\]|[/\\](?:[\w.-]+[/\\])+)'
    r'|\b[\w.-]+\.(?:tex|bib|bbl|md|jsonl?|csv|tsv|ipynb|pdf|docx|xlsx)\b', re.IGNORECASE,
)
ARXIV = re.compile(r'https://arxiv\.org/abs/[0-9]{4}\.[0-9]{4,5}(?:v[1-9][0-9]*)?')
DOI = re.compile(r'https://doi\.org/10\.[0-9]{4,9}/[A-Za-z0-9._()+;:-]+(?:/[A-Za-z0-9._()+;:-]+)*')
SSRN = re.compile(r'https://papers\.ssrn\.com/sol3/papers\.cfm\?abstract_id=[1-9][0-9]*')
ACL = re.compile(r'https://aclanthology\.org/[0-9]{4}\.[a-z0-9]+(?:-[a-z0-9]+)*\.[1-9][0-9]*/?')
DETAIL_MARKER = b'<!-- asj-generated-detail-v1 sha256='


def parse_rows(text):
    def unique_fields(pairs):
        fields = {}
        for key, value in pairs:
            if key in fields:
                raise ValueError('Duplicate JSON key.')
            fields[key] = value
        return fields

    return json.loads(text, object_pairs_hook=unique_fields)


def valid_link(url):
    """Match the raw HTTPS URL without normalizing or making requests."""
    if not isinstance(url, str):
        return False
    if ARXIV.fullmatch(url) or SSRN.fullmatch(url):
        return True
    return bool(DOI.fullmatch(url) and not {'.', '..'}.intersection(url.split('/')))


def check_text(text, index, field):
    if (not isinstance(text, str) or INVALID_TEXT.search(text)
            or not any(ch.isprintable() and not ch.isspace() for ch in text)):
        raise ValueError(f'Entry {index}: missing or invalid {field}.')
    if NONPUBLIC_TEXT.search(unquote(text)):
        raise ValueError(f'Entry {index}: URLs or source paths are not allowed in {field}.')


def check_blocks(blocks, index, field):
    if not isinstance(blocks, list) or not blocks:
        raise ValueError(f'Entry {index}: {field} must be a nonempty block array.')
    tables = 0
    has_paragraph = False
    for number, block in enumerate(blocks, 1):
        path = f'{field} block {number}'
        kind = block.get('type') if isinstance(block, dict) else None
        if not isinstance(kind, str) or kind not in BLOCK_FIELDS or block.keys() != BLOCK_FIELDS[kind]:
            raise ValueError(f'Entry {index}: invalid {path}.')
        if kind in ('paragraph', 'heading'):
            check_text(block['text'], index, path)
            has_paragraph |= kind == 'paragraph'
        elif kind == 'list':
            if not isinstance(block['items'], list) or not block['items']:
                raise ValueError(f'Entry {index}: {path} must have list items.')
            for item in block['items']:
                check_text(item, index, path)
        else:
            tables += 1
            check_text(block['caption'], index, path)
            columns, rows = block['columns'], block['rows']
            if not isinstance(columns, list) or not 2 <= len(columns) <= 4 or not isinstance(rows, list) or not rows:
                raise ValueError(f'Entry {index}: {path} must have 2–4 columns and at least one row.')
            if any(not isinstance(row, list) or len(row) != len(columns) for row in rows):
                raise ValueError(f'Entry {index}: {path} has inconsistent table rows.')
            for cells in (columns, *rows):
                for cell in cells:
                    check_text(cell, index, path)
    if not has_paragraph:
        raise ValueError(f'Entry {index}: {field} must contain a paragraph.')
    return tables


def check_guide(guide, index, key, paper_url):
    path = f'details.{key}'
    if (not isinstance(guide, dict) or not (REQUIRED_SECTIONS | {'references'}) <= guide.keys()
            or not guide.keys() <= (SECTIONS.keys() | {'references'})):
        raise ValueError(f'Entry {index}: incorrect {path} fields.')
    tables = sum(check_blocks(guide[s], index, f'{path}.{s}') for s in SECTIONS if s in guide)
    if tables > MAX_TABLES:
        raise ValueError(f'Entry {index}: {path} exceeds {MAX_TABLES} tables.')
    references = guide['references']
    if not isinstance(references, list):
        raise ValueError(f'Entry {index}: {path}.references must be an array.')
    for number, ref in enumerate(references, 1):
        field = f'{path}.references entry {number}'
        if not isinstance(ref, dict) or ref.keys() != {'citation', 'url'}:
            raise ValueError(f'Entry {index}: incorrect {field} fields.')
        check_text(ref['citation'], index, field)
        url = ref['url']
        if url is not None and (not isinstance(url, str) or not (valid_link(url) or ACL.fullmatch(url))
                                or url == paper_url):
            raise ValueError(f'Entry {index}: invalid third-party URL in {field}.')


def validate(rows):
    if not isinstance(rows, list):
        raise ValueError('Expected a JSON array.')
    seen = set()
    for index, row in enumerate(rows, 1):
        if not isinstance(row, dict) or set(row) != FIELDS:
            raise ValueError(f'Entry {index}: incorrect fields.')
        slug = row['slug']
        if not isinstance(slug, str) or not SLUG.fullmatch(slug) or slug in seen:
            raise ValueError(f'Entry {index}: invalid or duplicate slug.')
        seen.add(slug)
        for field in TEXT_FIELDS:
            check_text(row[field], index, field)
        discipline = row['discipline']
        if not isinstance(discipline, str) or discipline not in DISCIPLINES:
            raise ValueError(f'Entry {index}: invalid discipline.')
        details = row['details']
        if not isinstance(details, dict) or set(details) != {'en', 'zh'}:
            raise ValueError(f'Entry {index}: details must include en and zh only.')
        for key in ('en', 'zh'):
            check_guide(details[key], index, key, row['url'])
        status, url = row['status'], row['url']
        if not ((status == 'preprint' and valid_link(url)) or (status == 'unlinked' and url is None)):
            raise ValueError(f'Entry {index}: invalid status/link combination.')


def relative_dir(origin, target):
    return relpath(target or '.', origin or '.') + '/'


def metadata(zh, en_route, zh_route):
    route = zh_route if zh else en_route
    return f'''<link rel="canonical" href="{SITE_URL}{route}">
  <link rel="alternate" hreflang="en" href="{SITE_URL}{en_route}">
  <link rel="alternate" hreflang="zh-Hant" href="{SITE_URL}{zh_route}">
  <link rel="alternate" hreflang="x-default" href="{SITE_URL}{en_route}">'''


def render_heatmap(template, zh):
    en_route, zh_route = 'heatmap/', 'zh/heatmap/'
    route, counterpart = (zh_route, en_route) if zh else (en_route, zh_route)
    fields = {
        'lang': 'zh-Hant' if zh else 'en',
        'other': 'en' if zh else 'zh-Hant',
        'switch': relative_dir(route, counterpart),
        'back': '回研究索引' if zh else 'Back to research index',
        'title': '多個估計，結果怎麼變？' if zh else 'What changes with multiple estimates?',
        'metadata': metadata(zh, en_route, zh_route),
    }
    for name, value in fields.items():
        template = template.replace(f'@@{name}@@', value)
    return template.encode('utf-8')


def render_page(zh, en_route, zh_route, title, content, back=''):
    route, counterpart = (zh_route, en_route) if zh else (en_route, zh_route)
    lang, other = ('zh-Hant', 'en') if zh else ('en', 'zh-Hant')
    switch = 'English' if zh else '繁體中文'
    nav = '導覽' if zh else 'Navigation'
    css = relpath('style.css', route or '.')
    title = escape(title)
    return f'''<!doctype html>
<html lang="{lang}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <link rel="stylesheet" href="{css}">
  {metadata(zh, en_route, zh_route)}
</head>
<body>
  <header>
    <nav aria-label="{nav}"><a href="{relative_dir(route, counterpart)}" lang="{other}" hreflang="{other}">{switch}</a>{back}</nav>
    <h1>{title}</h1>
  </header>
  <main>
    {content}
  </main>
</body>
</html>
'''


def discipline_index(rows, zh, key):
    label = '依學科瀏覽' if zh else 'Browse by discipline'
    groups = []
    for discipline, names in DISCIPLINES.items():
        links = ''.join(f'<li><a href="#{row["slug"]}">{escape(row[f"title_{key}"])}</a></li>'
                        for row in rows if row['discipline'] == discipline)
        members = f'<ul>{links}</ul>' if links else ''
        groups.append(f'<li><strong>{escape(names[zh])}</strong>{members}</li>')
    return f'<nav class="disciplines" aria-label="{label}"><h2>{label}</h2><ul>{"".join(groups)}</ul></nav>'


def render_entries(rows, zh):
    key = 'zh' if zh else 'en'
    entries = [discipline_index(rows, zh, key)]
    if not rows:
        empty = '目前尚無論文條目。' if zh else 'No papers are listed yet.'
        return f'{entries[0]}\n    <p>{empty}</p>'
    other, switch, alternate = ('en', 'English', '../') if zh else ('zh-Hant', '繁體中文', 'zh/')
    overview = '閱讀研究介紹' if zh else 'Read the research overview'
    for row in rows:
        slug = row['slug']
        route = f'papers/{slug}/'
        title = escape(row[f'title_{key}'])
        summary = escape(row[f'summary_{key}'])
        label = escape(DISCIPLINES[row['discipline']][zh])
        original = f'<p lang="en">{escape(row["title_en"])}</p>' if zh else ''
        entries.append(
            f'<article id="{slug}"><p class="discipline">{label}</p>'
            f'<h2><a href="{route}">{title}</a></h2>{original}<p>{summary}</p>'
            f'<p><a href="{route}">{overview}</a> · '
            f'<a href="{alternate}#{slug}" lang="{other}" hreflang="{other}">{switch}</a></p></article>'
        )
    return '\n    '.join(entries)


def render_block(block, anchor):
    kind = block['type']
    if kind in ('paragraph', 'heading'):
        tag = 'p' if kind == 'paragraph' else 'h3'
        return f'<{tag}>{escape(block["text"])}</{tag}>'
    if kind == 'list':
        items = ''.join(f'<li>{escape(text)}</li>' for text in block['items'])
        return f'<ul>{items}</ul>'
    headers = ''.join(f'<th scope="col">{escape(text)}</th>' for text in block['columns'])
    rows = ''.join('<tr>' + ''.join(f'<td>{escape(text)}</td>' for text in row) + '</tr>'
                   for row in block['rows'])
    return (f'<div class="table-scroll" role="region" tabindex="0" aria-labelledby="{anchor}">'
            f'<table><caption id="{anchor}">{escape(block["caption"])}</caption>'
            f'<thead><tr>{headers}</tr></thead><tbody>{rows}</tbody></table></div>')


def render_reference(ref, zh):
    title = escape(ref['citation'])
    if ref['url'] is not None:
        label = '外部連結' if zh else 'external link'
        return f'<li><a href="{escape(ref["url"])}">{title} ({label})</a></li>'
    return f'<li>{title}</li>'


def render_detail(row, zh):
    key = 'zh' if zh else 'en'
    slug = row['slug']
    en_route, zh_route = f'papers/{slug}/', f'zh/papers/{slug}/'
    route, home = (zh_route, 'zh/') if zh else (en_route, '')
    back_label = '回研究索引' if zh else 'Back to research index'
    back = f' <a href="{relative_dir(route, home)}#{slug}">{back_label}</a>'
    discipline = escape(DISCIPLINES[row['discipline']][zh])
    guide = row['details'][key]
    sections = [(section, names[zh]) for section, names in SECTIONS.items() if section in guide]
    anchors = sections + ([('references', REFERENCE_HEADING[zh])] if guide['references'] else [])
    items = ''.join(f'<li><a href="#{anchor}">{label}</a></li>' for anchor, label in anchors)
    toc_label = '本頁導讀' if zh else 'On this page'
    toc = f'<nav class="guide-toc" aria-label="{toc_label}"><h2>{toc_label}</h2><ul>{items}</ul></nav>'
    content = [f'<p class="discipline">{discipline}</p>', toc]
    for section, label in sections:
        blocks = ''.join(render_block(block, f'{section}-table-{number}')
                         for number, block in enumerate(guide[section], 1))
        content.append(f'<section class="guide-section" id="{section}"><h2>{label}</h2>{blocks}</section>')
    if row['status'] == 'preprint':
        label = '閱讀公開預印本（外部連結）' if zh else 'Read the public preprint (external link)'
        content.append(f'<p class="paper-link"><a href="{escape(row["url"])}">{label}</a></p>')
    else:
        unavailable = '尚無公開論文連結' if zh else 'No public paper link'
        content.append(f'<p class="paper-link">{unavailable}</p>')
    if guide['references']:
        entries = ''.join(render_reference(ref, zh) for ref in guide['references'])
        if all(REFERENCE_LABEL.match(ref['citation']) for ref in guide['references']):
            bibliography = f'<ul class="labeled-references" role="list">{entries}</ul>'
        else:
            bibliography = f'<ol>{entries}</ol>'
        content.append(f'<section class="guide-section" id="references"><h2>{REFERENCE_HEADING[zh]}</h2>'
                       f'{bibliography}</section>')
    return render_page(zh, en_route, zh_route, row[f'title_{key}'], '\n    '.join(content), back=back)


def stamped(path, body, marker=DETAIL_MARKER):
    digest = sha256(path.encode('ascii') + b'\0' + body).hexdigest().encode('ascii')
    return marker + digest + b' -->\n' + body


def check_directory(path):
    if path.is_symlink() or (path.exists() and not path.is_dir()):
        raise ValueError(f'Output directory is not a plain directory (symlink or collision): {path}')


def check_file(path):
    if path.is_symlink() or (path.exists() and (not path.is_file() or path.stat().st_nlink != 1)):
        raise ValueError(f'Output file is not a plain file (symlink or collision): {path}')


def check_owned(out, target, marker=DETAIL_MARKER):
    check_file(target)
    relative = target.relative_to(out).as_posix()
    if target.is_file():
        content = target.read_bytes()
        if content != stamped(relative, content.partition(b'\n')[2], marker):
            raise ValueError(f'Reserved output is unowned or edited: {relative}')
    return relative


def check_case(path):
    if path.parent.is_dir():
        for sibling in path.parent.iterdir():
            if sibling.name.casefold() == path.name.casefold() and sibling.name != path.name:
                raise ValueError(f'Noncanonical output path: {sibling}')


def stale_details(out, desired):
    """Preflight reserved detail routes. Only untouched, marked pages are owned."""
    stale = []
    for directory in (out, out / 'zh', out / 'papers', out / 'zh/papers'):
        check_directory(directory)
    for base in (out / 'papers', out / 'zh/papers'):
        if not base.is_dir():
            continue
        for folder in sorted(base.iterdir()):
            if not SLUG.fullmatch(folder.name):
                if SLUG.fullmatch(folder.name.casefold()):
                    raise ValueError(f'Reserved route has a noncanonical detail directory: {folder.relative_to(out)}')
                continue
            check_directory(folder)
            target = folder / 'index.html'
            relative = check_owned(out, target)
            if target.is_file() and relative not in desired:
                stale.append(target)
    return stale


def build(rows, out, *, expected_count=None):
    """Validate the dataset, then generate the lists and paired detail pages."""
    validate(rows)
    if expected_count is not None:
        if type(expected_count) is not int or expected_count < 1:
            raise ValueError('Release count must be a positive integer.')
        if len(rows) != expected_count:
            raise ValueError(f'Release count mismatch: expected {expected_count}, found {len(rows)}.')
        for index, row in enumerate(rows, 1):
            for key in ('en', 'zh'):
                if not row['details'][key]['references']:
                    raise ValueError(f'Entry {index}: details.{key}.references is empty; release needs selected references.')

    out = Path(out).absolute()
    if out.resolve() != out:
        raise ValueError('Output path contains a symlink or is not canonical.')
    template = (ROOT / 'heatmap.html').read_text(encoding='utf-8')
    pages = {}
    details = {}
    for zh, prefix, title in ((False, '', 'Research Index'), (True, 'zh/', '研究索引')):
        label = '互動熱圖' if zh else 'Interactive heatmap'
        entry = f' <a href="heatmap/">{label}</a>'
        pages[prefix + 'index.html'] = render_page(zh, '', 'zh/', title, render_entries(rows, zh), entry).encode('utf-8')

        for row in rows:
            path = f'{prefix}papers/{row["slug"]}/index.html'
            body = render_detail(row, zh).encode('utf-8')
            details[path] = stamped(path, body)

    stale = stale_details(out, details)
    for path in pages:
        check_file(out / path)
    check_case(out / 'zh')
    marker = b'<!-- asj-generated-heatmap sha256='
    for zh, prefix in ((False, ''), (True, 'zh/')):
        folder = out / prefix / 'heatmap'
        check_case(folder)
        check_directory(folder)
        target = folder / 'index.html'
        check_case(target)
        path = check_owned(out, target, marker)
        pages[path] = stamped(path, render_heatmap(template, zh), marker)
    for path, content in {**pages, **details}.items():
        target = out / path
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.is_file() or target.read_bytes() != content:
            target.write_bytes(content)
    for target in stale:
        target.unlink()
        if not any(target.parent.iterdir()):
            target.parent.rmdir()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--expect-count', type=int, metavar='N',
                        help='require exactly N complete bilingual guides with references before writing pages')
    args = parser.parse_args()
    try:
        rows = parse_rows((ROOT / 'papers.json').read_text(encoding='utf-8'))
        build(rows, ROOT / 'docs', expected_count=args.expect_count)
    except (ValueError, OSError) as error:
        parser.exit(1, f'Build stopped: {error}\n')


if __name__ == '__main__':
    main()
