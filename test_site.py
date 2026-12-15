from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory, gettempdir
import unittest
from urllib.parse import urljoin


ROOT = Path(gettempdir()).resolve()
SEO_ROOT = 'https://asj.stoneware.tech/'


def probe(**changes):
    """Minimal render probe, never a site entry or preview fixture."""
    details = {lang: {**{key: [{'type': 'paragraph', 'text': text}]
                         for key in ('question', 'method', 'findings', 'limitations')},
                      'references': [{'citation': text, 'url': None}]}
               for lang, text in [('en', '<x>&'), ('zh', '測 <&')]}
    fields = dict(slug='test-entry', title_en='<x>&"', title_zh='測 <&',
                  summary_en='&<x>', summary_zh='測 &<', status='unlinked', url=None,
                  discipline='linguistics', details=details)
    return {**fields, **changes}


class Page(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.tags = []
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def attrs(self, tag):
        return [attrs for name, attrs in self.tags if name == tag]


class SiteTest(unittest.TestCase):
    def test_heatmap_conflicts_stop_before_writing(self):
        from build import build

        for conflict in ('manual', 'edited', 'symlink', 'case', 'file'):
            with self.subTest(conflict=conflict), TemporaryDirectory(dir=ROOT) as directory:
                out = Path(directory)
                target = out / 'zh/heatmap/index.html'
                if conflict == 'edited':
                    build([], out)
                    target.write_bytes(target.read_bytes() + b'edited')
                elif conflict == 'manual':
                    target.parent.mkdir(parents=True)
                    target.write_text('manual', encoding='utf-8')
                elif conflict == 'symlink':
                    (out / 'heatmap').symlink_to(out, target_is_directory=True)
                elif conflict == 'case':
                    (out / 'Heatmap').mkdir()
                else:
                    (out / 'heatmap').touch()
                before = {p: p.read_bytes() for p in out.rglob('*') if p.is_file()}
                with self.assertRaises(ValueError):
                    build([probe()], out)
                self.assertEqual(before, {p: p.read_bytes() for p in out.rglob('*') if p.is_file()})

    def test_heatmap_routes(self):
        from build import build

        with TemporaryDirectory(dir=ROOT) as directory:
            out = Path(directory)
            build([probe()], out)
            for prefix, lang, other, switch in (('', 'en', 'zh-Hant', '../zh/heatmap/'),
                                                ('zh/', 'zh-Hant', 'en', '../../heatmap/')):
                with self.subTest(lang=lang):
                    home = Page((out / prefix / 'index.html').read_text(encoding='utf-8'))
                    self.assertIn({'href': 'heatmap/'}, home.attrs('a'))
                    route = prefix + 'heatmap/'
                    source = (out / route / 'index.html').read_text(encoding='utf-8')
                    page = Page(source)
                    self.assertEqual(page.attrs('html'), [{'lang': lang}])
                    self.assertIn({'href': '../'}, page.attrs('a'))
                    self.assertIn({'id': 'lang', 'href': switch, 'lang': other, 'hreflang': other}, page.attrs('a'))
                    self.assertEqual([a['href'] for a in page.attrs('link') if a['rel'] == 'canonical'],
                                     [SEO_ROOT + route])
                    self.assertEqual({a['hreflang']: a['href'] for a in page.attrs('link') if a['rel'] == 'alternate'},
                                     {'en': SEO_ROOT + 'heatmap/', 'zh-Hant': SEO_ROOT + 'zh/heatmap/',
                                      'x-default': SEO_ROOT + 'heatmap/'})
                    self.assertIn("zh=document.documentElement.lang==='zh-Hant'", source)
                    self.assertNotIn('zh=!zh', source)
                    self.assertIn('d.showModal()', source)
                    self.assertNotIn('@@', source)

    def test_empty_data_renders_localized_indexes_and_heatmaps(self):
        from build import build

        with TemporaryDirectory(dir=ROOT, prefix='.site-test-') as directory:
            out = Path(directory)
            build([], out)
            expected = (
                ('index.html', 'en', 'zh-Hant', 'zh/', 'style.css', 'Research Index', 'No papers are listed yet.'),
                ('zh/index.html', 'zh-Hant', 'en', '../', '../style.css', '研究索引', '目前尚無論文條目。'),
            )
            self.assertEqual(sorted(p.relative_to(out).as_posix() for p in out.rglob('*.html')),
                             ['heatmap/index.html', 'index.html', 'zh/heatmap/index.html', 'zh/index.html'])
            for path, lang, other, switch, css, title, empty in expected:
                with self.subTest(lang=lang):
                    source = (out / path).read_text(encoding='utf-8')
                    page = Page(source)
                    self.assertEqual(page.attrs('html'), [{'lang': lang}])
                    self.assertEqual(page.attrs('article'), [])
                    self.assertEqual(page.attrs('script'), [])
                    self.assertEqual(page.attrs('a'), [{'href': switch, 'lang': other, 'hreflang': other},
                                                       {'href': 'heatmap/'}])
                    self.assertEqual([x['href'] for x in page.attrs('link') if x.get('rel') == 'stylesheet'], [css])
                    self.assertEqual([x['href'] for x in page.attrs('link') if x.get('rel') == 'canonical'],
                                     [SEO_ROOT if lang == 'en' else SEO_ROOT + 'zh/'])
                    self.assertEqual({x['hreflang']: x['href'] for x in page.attrs('link') if x.get('rel') == 'alternate'},
                                     {'en': SEO_ROOT, 'zh-Hant': SEO_ROOT + 'zh/', 'x-default': SEO_ROOT})
                    self.assertTrue(any(x.get('name') == 'viewport' for x in page.attrs('meta')))
                    self.assertIn(f'<h1>{title}</h1>', source)
                    self.assertIn(empty, source)

    def test_rejects_non_array_or_non_record_without_writing(self):
        from build import build

        with TemporaryDirectory(dir=ROOT, prefix='.site-test-') as directory:
            out = Path(directory)
            for rows in (None, {}, '', [None]):
                with self.subTest(rows=rows):
                    with self.assertRaises(ValueError):
                        build(rows, out)
                    self.assertEqual(list(out.iterdir()), [])

    def test_classifies_without_reordering_and_links_to_bilingual_details(self):
        from build import build

        link = 'https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1'
        rows = [probe(discipline='ai-evaluation-measurement'),
                probe(slug='test-linked', discipline='linguistics', status='preprint', url=link),
                probe(slug='test-last', discipline='ai-evaluation-measurement')]
        with TemporaryDirectory(dir=ROOT, prefix='.site-test-') as directory:
            out = Path(directory)
            build(rows, out)
            expected = (
                ('', 'zh/', '&lt;x&gt;&amp;&quot;', '&amp;&lt;x&gt;',
                 ('Linguistics &amp; Pragmatic Inference', 'Behavioral &amp; Social Sciences', 'AI Evaluation &amp; Measurement'),
                 ('Research Question', 'Methods', 'Key Findings', 'Limitations')),
                ('zh/', '../', '測 &lt;&amp;', '測 &amp;&lt;',
                 ('語言學與語用推論', '行為與社會科學', 'AI 評估與測量'),
                 ('研究問題', '方法', '主要發現', '限制')),
            )
            slugs = ['test-entry', 'test-linked', 'test-last']
            for prefix, switch, title, summary, labels, headings in expected:
                path = prefix + 'index.html'
                with self.subTest(path=path):
                    source = (out / path).read_text(encoding='utf-8')
                    page = Page(source)
                    self.assertEqual(page.attrs('article'), [{'id': slug} for slug in slugs])
                    self.assertEqual(page.attrs('x'), [])
                    links = [x['href'] for x in page.attrs('a')]
                    self.assertEqual(links[:5], [switch, 'heatmap/', '#test-linked', '#test-entry', '#test-last'])
                    for label in labels:
                        self.assertIn(label, source)
                    for slug in slugs:
                        self.assertEqual(links.count(f'papers/{slug}/'), 2)
                        self.assertIn(switch + '#' + slug, links)
                    self.assertIn(f'<h2><a href="papers/test-entry/">{title}</a></h2>', source)
                    self.assertIn(f'<p>{summary}</p>', source)
                    self.assertNotIn(link, links)

                    for slug, status in [('test-entry', 'unlinked'), ('test-linked', 'preprint')]:
                        route = f'{prefix}papers/{slug}/'
                        detail = (out / route / 'index.html').read_text(encoding='utf-8')
                        parsed = Page(detail)
                        self.assertEqual(parsed.attrs('html'), page.attrs('html'))
                        self.assertEqual(parsed.attrs('x'), [])
                        self.assertEqual([detail.count(f'<h2>{label}</h2>') for label in headings], [1] * 4)
                        self.assertEqual([detail.index(f'<h2>{label}</h2>') for label in headings],
                                         sorted(detail.index(f'<h2>{label}</h2>') for label in headings))
                        self.assertEqual(detail.count('<p>測 &lt;&amp;</p>' if prefix else '<p>&lt;x&gt;&amp;</p>'), 4)
                        project = 'https://pages.example/repo/'
                        resolved = [urljoin(project + route, x['href']) for x in parsed.attrs('a')]
                        other = '' if prefix else 'zh/'
                        expected_links = [project + f'{other}papers/{slug}/', project + prefix + '#' + slug]
                        expected_links.extend(project + route + '#' + anchor for anchor in
                                              ('question', 'method', 'findings', 'limitations', 'references'))
                        if status == 'preprint':
                            expected_links.append(link)
                        self.assertEqual(resolved, expected_links)
                        metadata = parsed.attrs('link')
                        self.assertEqual([x['href'] for x in metadata if x['rel'] == 'canonical'], [SEO_ROOT + route])
                        self.assertEqual({x['hreflang']: x['href'] for x in metadata if x['rel'] == 'alternate'},
                                         {lang: SEO_ROOT + lang_dir + f'papers/{slug}/' for lang, lang_dir in
                                          [('en', ''), ('zh-Hant', 'zh/'), ('x-default', '')]})
                        self.assertEqual([urljoin(project + route, x['href']) for x in metadata if x['rel'] == 'stylesheet'],
                                         [project + 'style.css'])

    def test_rich_guide_renders_ordered_blocks_and_separates_bibliography(self):
        from build import build

        row = probe()
        row['status'] = 'preprint'
        row['url'] = 'https://arxiv.org/abs/0000.00001'
        ref_url = 'https://aclanthology.org/0000.acl-long.1/'
        for key, text in (('en', '<x>&'), ('zh', '測 <&')):
            guide = row['details'][key]
            guide['context'] = [{'type': 'paragraph', 'text': text}]
            guide['method'] += [
                {'type': 'heading', 'text': text}, {'type': 'paragraph', 'text': text},
                {'type': 'list', 'items': [text]},
                {'type': 'table', 'caption': text, 'columns': [text, text], 'rows': [[text, text]]},
            ]
            guide['references'].append({'citation': text, 'url': ref_url})
        with TemporaryDirectory(dir=ROOT, prefix='.site-test-') as directory:
            out = Path(directory)
            build([row], out, expected_count=1)
            for prefix, text in (('', '&lt;x&gt;&amp;'), ('zh/', '測 &lt;&amp;')):
                homepage = (out / f'{prefix}index.html').read_text(encoding='utf-8')
                self.assertNotIn('guide-toc', homepage)
                source = (out / f'{prefix}papers/test-entry/index.html').read_text(encoding='utf-8')
                page = Page(source)
                ids = ['question', 'context', 'method', 'findings', 'limitations', 'references']
                self.assertEqual([x['id'] for x in page.attrs('section')], ids)
                hrefs = [a['href'] for a in page.attrs('a')]
                self.assertEqual(hrefs[2:], ['#' + x for x in ids] + [row['url'], ref_url])
                self.assertEqual(page.attrs('x'), [])
                self.assertEqual(page.attrs('script'), [])
                self.assertEqual(page.attrs('th'), [{'scope': 'col'}] * 2)
                self.assertEqual(page.attrs('td'), [{}, {}])
                self.assertIn(f'<caption id="method-table-5">{text}</caption>', source)
                self.assertIn({'class': 'table-scroll', 'role': 'region', 'tabindex': '0', 'aria-labelledby': 'method-table-5'},
                              page.attrs('div'))
                self.assertIn(f'<h3>{text}</h3><p>{text}</p><ul><li>{text}</li></ul>', source)
                self.assertIn(f'<li>{text}</li>', source.split('id="references"')[1])

    def test_preserves_explicit_reference_labels_without_adding_conflicting_numbers(self):
        from build import build

        row = probe()
        for guide in row['details'].values():
            guide['references'] = [{'citation': '[5] x', 'url': None}, {'citation': '[2] y', 'url': None}]
        with TemporaryDirectory(dir=ROOT, prefix='.site-test-') as directory:
            out = Path(directory)
            build([row], out, expected_count=1)
            for prefix in ('', 'zh/'):
                detail = (out / f'{prefix}papers/test-entry/index.html').read_text(encoding='utf-8')
                references = detail.split('id="references"', 1)[1]
                self.assertIn('<ul class="labeled-references" role="list"><li>[5] x</li><li>[2] y</li></ul>', references)
                self.assertNotIn('<ol>', references)

    def test_rejects_unsafe_or_incomplete_guide_content_before_writing(self):
        from build import build

        base = probe(slug='test-guide')
        en = base['details']['en']
        table = {'type': 'table', 'caption': 'a', 'columns': ['a', 'b'], 'rows': [['a', 'b']]}
        def guide(**changes):
            return {**base['details'], 'en': {**en, **changes}}

        invalid = (
            probe(slug='test-guide', details={'en': en}),
            probe(slug='test-guide', details=guide(method=[])),
            probe(slug='test-guide', details=guide(method=[{'type': 'list', 'items': ['a']}])),
            probe(slug='test-guide', details=guide(method=en['method'] + [{'type': 'html', 'text': '<x>'}])),
            probe(slug='test-guide', details=guide(method=en['method'] + [{**table, 'rows': [['a']]}])),
            probe(slug='test-guide', details=guide(method=en['method'] + [table] * 4)),
            probe(slug='test-guide', details=guide(method=[{'type': 'paragraph', 'text': '/home/demo/note'}])),
            probe(slug='test-guide', details=guide(references=[{'citation': 'internal/test.tex', 'url': None}])),
            probe(slug='test-guide', details=guide(references=[{'citation': 'https://example.invalid/', 'url': None}])),
            probe(slug='test-guide', details=guide(references=[{'citation': 'a', 'url': 'file:///tmp/test'}])),
            probe(slug='test-guide', details=guide(references=[{'citation': 'a', 'url': 'https://aclanthology.org.example.invalid/0000.acl-long.1/'}])),
            probe(slug='test-guide', status='preprint', url='https://aclanthology.org/0000.acl-long.1/'),
            probe(slug='test-guide', status='preprint', url='https://arxiv.org/abs/0000.00001',
                  details=guide(references=[{'citation': 'a', 'url': 'https://arxiv.org/abs/0000.00001'}])),
        )
        with TemporaryDirectory(dir=ROOT, prefix='.site-test-') as directory:
            out = Path(directory)
            for number, row in enumerate(invalid, 1):
                with self.subTest(case=number):
                    with self.assertRaises(ValueError):
                        build([probe(), row], out)
                    self.assertEqual(list(out.iterdir()), [])

    def test_release_requires_selected_references_in_both_language_guides(self):
        from build import build

        with TemporaryDirectory(dir=ROOT, prefix='.site-test-') as directory:
            out = Path(directory)
            for key in ('en', 'zh'):
                row = probe()
                row['details'][key]['references'] = []
                with self.subTest(language=key):
                    with self.assertRaisesRegex(ValueError, rf'details\.{key}\.references is empty'):
                        build([row], out, expected_count=1)
                    self.assertEqual(list(out.iterdir()), [])

    def test_rejects_invalid_fields_slug_text_or_status_before_writing(self):
        from build import build

        invalid = (
            {'slug': 'test-entry'}, probe(extra=''), probe(slug='../bad'),
            probe(slug='Upper'), probe(slug='has--gap'), probe(),
            probe(slug='second', title_zh=' \n '), probe(slug='second', title_en=None),
            probe(slug='second', summary_en='\x00text'), probe(slug='second', summary_zh='\ud800'),
            probe(slug='second', summary_zh='\u200b'), probe(slug='second', status='published'),
            probe(slug='second', status='preprint'), probe(slug='second', url=''),
            probe(slug='second', discipline='unknown'), probe(slug='second', discipline=[]),
            probe(slug='second', details={'en': {}}), probe(slug='second', details=[]),
            probe(slug='second', details={**probe()['details'], 'extra': {}}),
            probe(slug='second', details={**probe()['details'], 'en': {**probe()['details']['en'], 'method': '  '}}),
            probe(slug='second', details={**probe()['details'], 'zh': {**probe()['details']['zh'], 'extra': '測'}}),
        )
        with TemporaryDirectory(dir=ROOT, prefix='.site-test-') as directory:
            out = Path(directory)
            for row in invalid:
                with self.subTest(row=row):
                    with self.assertRaises(ValueError):
                        build([probe(), row], out)
                    self.assertEqual(list(out.iterdir()), [])

    def test_accepts_only_supported_https_bibliographic_landing_pages(self):
        from build import validate

        valid = (
            'https://arxiv.org/abs/0000.00000v2',
            'https://doi.org/10.0000/test.part/test-part',
            'https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1',
        )
        invalid = (
            'http://arxiv.org/abs/0000.00000', 'https://localhost/abs/0000.00000',
            'https://127.0.0.1/abs/0000.00000', 'https://192.168.0.1/abs/0000.00000',
            'https://[::1]/abs/0000.00000', 'https://arxiv.org.evil.invalid/abs/0000.00000',
            'https://user:pass@arxiv.org/abs/0000.00000', 'https://arxiv.org@localhost/abs/0000.00000',
            'https://arxiv.org:443/abs/0000.00000', 'https://arxiv.org\\/abs/0000.00000',
            'https://arxiv.org./abs/0000.00000', 'https:///arxiv.org/abs/0000.00000',
            'https://arxiv.org/abs//0000.00000', 'https://arxiv.org/pdf/0000.00000',
            'https://arxiv.org/abs/0000.00000#x', 'https://arxiv.org/abs/0000.00000?',
            'https://arxiv.org/abs/0000.00000\n', 'https://arxiv.org/abs/0000.00000\t',
            'https://arxiv.org/abs/0000.00000\x7f', 'https://arxiv.org/abs/0000.０００００',
            'https://doi.org/10.0000/../test', 'https://doi.org/10.0000/./test',
            'https://doi.org/10.0000/%2f%2e%2e/test', 'https://doi.org/10.0000/test?next=x',
            'https://doi.org/10.0000//test', 'https://doi.org/10.0000/test/',
            'https://papers.ssrn.com/sol3/papers.cfm?abstractId=1',
            'https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1&abstract_id=2',
            'https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1;extra=x',
            'https://papers.ssrn.com/sol3/papers.cfm?abstract_id=%31',
            'https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1#',
            'https://papers.ssrn.com/sol3/papers.cfm?abstract_id=１２',
            'https://papers.ssrn.com/sol3/other.cfm?abstract_id=1',
            'https://ssrn.com/sol3/papers.cfm?abstract_id=1',
        )
        for url in valid:
            with self.subTest(url=url):
                validate([probe(status='preprint', url=url)])
        for url in (*invalid, None, 1):
            with self.subTest(url=url), self.assertRaises(ValueError):
                validate([probe(status='preprint', url=url)])

    def test_release_count_is_explicit_positive_and_enforced_before_writing(self):
        from build import build

        with TemporaryDirectory(dir=ROOT, prefix='.site-test-') as directory:
            out = Path(directory)
            with self.assertRaisesRegex(ValueError, 'expected 9, found 0'):
                build([], out, expected_count=9)
            for count in (0, -1, True, '1'):
                with self.subTest(count=count), self.assertRaisesRegex(ValueError, 'positive integer'):
                    build([], out, expected_count=count)
            self.assertEqual(list(out.iterdir()), [])
            build([probe()], out, expected_count=1)
            for path in ('index.html', 'zh/index.html'):
                page = Page((out / path).read_text(encoding='utf-8'))
                self.assertEqual(page.attrs('article'), [{'id': 'test-entry'}])

    def test_prunes_renamed_and_removed_detail_pages_without_deleting_other_files(self):
        from build import build

        with TemporaryDirectory(dir=ROOT, prefix='.site-test-') as directory:
            out = Path(directory)
            build([probe()], out)
            neighbor = out / 'papers/test-entry/notes.txt'
            neighbor.write_text('keep', encoding='utf-8')
            manual = out / 'manual.html'
            manual.write_text('keep', encoding='utf-8')
            build([probe(slug='test-renamed')], out)
            for prefix in ('', 'zh/'):
                self.assertFalse((out / f'{prefix}papers/test-entry/index.html').exists())
                self.assertTrue((out / f'{prefix}papers/test-renamed/index.html').is_file())
                self.assertNotIn('test-entry', (out / (prefix + 'index.html')).read_text(encoding='utf-8'))
            build([], out)
            self.assertEqual(sorted(p.relative_to(out).as_posix() for p in out.rglob('*.html')),
                             ['heatmap/index.html', 'index.html', 'manual.html', 'zh/heatmap/index.html', 'zh/index.html'])
            self.assertEqual(neighbor.read_text(encoding='utf-8'), 'keep')
            self.assertEqual(manual.read_text(encoding='utf-8'), 'keep')

    def test_edited_detail_blocks_cleanup_without_touching_either_language(self):
        from build import build

        with TemporaryDirectory(dir=ROOT, prefix='.site-test-') as directory:
            out = Path(directory)
            build([probe()], out)
            detail = out / 'zh/papers/test-entry/index.html'
            detail.write_bytes(detail.read_bytes() + b'edited')
            before = {p: p.read_bytes() for p in out.rglob('*.html')}
            with self.assertRaisesRegex(ValueError, 'unowned or edited'):
                build([], out)
            self.assertEqual({p: p.read_bytes() for p in out.rglob('*.html')}, before)

    def test_refuses_unowned_detail_or_symlink_in_reserved_routes(self):
        from build import build

        with TemporaryDirectory(dir=ROOT, prefix='.site-test-') as directory:
            out = Path(directory)
            detail = out / 'papers/test-entry/index.html'
            detail.parent.mkdir(parents=True)
            detail.write_bytes(b'manual')
            with self.assertRaisesRegex(ValueError, 'unowned or edited'):
                build([probe()], out)
            self.assertEqual(detail.read_bytes(), b'manual')
            self.assertFalse((out / 'index.html').exists())
            detail.unlink()
            manual = out / 'manual.html'
            manual.write_bytes(b'manual')
            detail.symlink_to(manual)
            with self.assertRaisesRegex(ValueError, 'symlink'):
                build([], out)
            self.assertTrue(detail.is_symlink())
            self.assertEqual(manual.read_bytes(), b'manual')
            self.assertFalse((out / 'index.html').exists())

    def test_refuses_case_variant_detail_directory_without_touching_files(self):
        from build import build

        with TemporaryDirectory(dir=ROOT, prefix='.site-test-') as directory:
            out = Path(directory)
            detail = out / 'papers/Test-Entry/index.html'
            detail.parent.mkdir(parents=True)
            detail.write_bytes(b'manual')
            with self.assertRaisesRegex(ValueError, 'noncanonical detail directory'):
                build([probe()], out)
            self.assertEqual(detail.read_bytes(), b'manual')
            self.assertFalse((out / 'index.html').exists())

    def test_json_decoder_rejects_duplicate_keys(self):
        from build import parse_rows

        self.assertEqual(parse_rows('[]'), [])
        with self.assertRaisesRegex(ValueError, 'Duplicate JSON key'):
            parse_rows('[{"url": null, "url": null}]')


if __name__ == '__main__':
    unittest.main()
