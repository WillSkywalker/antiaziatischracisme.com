#!/usr/bin/env python3
"""
Build the static site from src/data (language-neutral facts) and src/i18n (one
file per language). Output goes to the repository root, which GitHub Pages serves.

    python3 src/build.py

No dependencies beyond the Python 3 standard library. Run it after every change
to src/ and commit the generated HTML together with the source.
"""
import html
import json
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")

# Order shown in the language menu. Dutch is the default edition at the site root.
LANGS = [
    ("nl", ""),
    ("en", "en/"),
    ("zh-Hans", "zh-hans/"),
    ("zh-Hant", "zh-hant/"),
    ("ja", "ja/"),
    ("ko", "ko/"),
    ("vi", "vi/"),
]
REFERENCE = "en"  # fallback for any string missing in a translation

warnings = []


def load(path):
    with open(os.path.join(SRC, path), encoding="utf-8") as f:
        return json.load(f)


CASES = sorted(load("data/cases.json"), key=lambda c: c["date"], reverse=True)
CONFIG = load("config.json")
OG_LOCALE = {"nl": "nl_NL", "en": "en_GB", "zh-Hans": "zh_CN", "zh-Hant": "zh_TW", "ja": "ja_JP", "ko": "ko_KR", "vi": "vi_VN"}
I18N = {code: load("i18n/%s.json" % code) for code, _ in LANGS}


def esc(s):
    return html.escape(s or "", quote=True)


class T:
    """Translation lookup with fallback to the reference language."""

    def __init__(self, code):
        self.code = code
        self.d = I18N[code]
        self.ref = I18N[REFERENCE]

    def get(self, *path):
        node, ref = self.d, self.ref
        for p in path:
            node = node.get(p) if isinstance(node, dict) else None
            ref = ref.get(p) if isinstance(ref, dict) else None
        if node in (None, "", []) and ref not in (None, "", []):
            if not (path[-1] in ("dateNote", "translation_note", "note")):
                warnings.append("%s: missing %s" % (self.code, ".".join(path)))
            return ref
        if node is None:
            return ref if ref is not None else ""
        return node

    def ui(self, key, **kw):
        s = self.get("ui", key) or ""
        for k, v in kw.items():
            s = s.replace("{%s}" % k, str(v))
        return s

    def date(self, d):
        p = d.split("-")
        months = self.get("ui", "months")
        y, m = p[0], int(p[1])
        if len(p) == 2:
            return self.ui("date_month", y=y, m=m, month=months[m - 1])
        return self.ui("date_full", y=y, m=m, d=int(p[2]), month=months[m - 1])


def with_refs(text):
    """Escape plain text and turn [1][2] into links to the numbered sources."""
    out = esc(text)
    return re.sub(r"\s?\[(\d+)\]",
                  lambda m: '<sup class="ref"><a href="#source-%s">[%s]</a></sup>' % (m.group(1), m.group(1)),
                  out)


def strip_refs(text):
    return re.sub(r"\s?\[\d+\]", "", text or "")


# ---------------------------------------------------------------- layout

def layout(t, prefix, page_path, title, description, body, active):
    """prefix: relative path from this page to the site root. page_path: path within a language edition."""
    code = t.code
    lang_dir = dict(LANGS)[code]
    ui = t.ui
    site = ui("site_name")
    full_title = title + " · " + site if title else site
    base = CONFIG.get("site_url", "").rstrip("/")
    url = "%s/%s%s" % (base, lang_dir, "" if page_path == "index.html" else page_path)
    og = dict(url=esc(url), site_esc=esc(site), og_title=esc(title or site),
              og_type="article" if page_path.startswith("cases/") else "website",
              og_locale=OG_LOCALE[code])

    nav = [("index.html#cases", ui("nav_cases")),
           ("standards.html", ui("nav_standards")), ("submit.html", ui("nav_submit"))]
    here = prefix + lang_dir
    menu = "\n".join(
        '\t\t\t\t\t\t\t\t\t\t<li><a href="%s%s"%s>%s</a></li>' % (here, h, ' aria-current="page"' if h.split("#")[0] == active else "", esc(label))
        for h, label in nav)

    alternates = "\n".join(
        '\t\t<link rel="alternate" hreflang="%s" href="%s/%s%s" />' % (c, base, d, "" if page_path == "index.html" else page_path) for c, d in LANGS)
    languages = "".join(
        '<li><a href="%s" lang="%s" hreflang="%s"%s>%s</a></li>' % (
            (prefix + d + ("" if page_path == "index.html" else page_path)) or "./", c, c, ' aria-current="true"' if c == code else "", esc(I18N[c]["label"]))
        for c, d in LANGS)

    latest = "".join(
        '<article><span class="tag country">%s</span><span class="tag">%s</span><p><a href="%scases/%s.html">%s</a></p></article>' % (
            esc(c["country"]), esc(t.date(c["date"])), here, c["id"], esc(t.get("cases", c["id"], "title")))
        for c in CASES[:4])

    note = ui("translation_note")
    note_html = '<p class="translation-note">%s</p>' % esc(note) if note else ""

    return '''<!DOCTYPE html>
<!--
	Design: Editorial by HTML5 UP (html5up.net | @ajlkn), CC BY 3.0 (html5up.net/license).
	Generated by src/build.py. Edit the files in src/, not this file.
-->
<html lang="{lang}">
	<head>
		<meta charset="utf-8" />
		<title>{full_title}</title>
		<meta name="viewport" content="width=device-width, initial-scale=1" />
		<meta name="description" content="{description}" />
		<link rel="canonical" href="{url}" />
		<meta property="og:site_name" content="{site_esc}" />
		<meta property="og:title" content="{og_title}" />
		<meta property="og:description" content="{description}" />
		<meta property="og:type" content="{og_type}" />
		<meta property="og:url" content="{url}" />
		<meta property="og:locale" content="{og_locale}" />
{alternates}
		<link rel="icon" href="data:," />
		<link rel="stylesheet" href="{prefix}assets/css/main.css" />
		<link rel="stylesheet" href="{prefix}assets/css/archive.css" />
	</head>
	<body class="is-preload" data-repo="{repo}" data-email="{email}">
		<a class="skip" href="#content">{skip}</a>

		<div id="wrapper">

			<div id="main">
				<div class="inner">

					<header id="header">
						<a href="{here}index.html" class="logo"><strong>{site}</strong></a>
						<nav class="languages" aria-label="{language_label}"><ul>{languages}</ul></nav>
					</header>

					<span id="content" tabindex="-1"></span>
{body}
					{note_html}
				</div>
			</div>

			<div id="sidebar">
				<div class="inner">

					<section id="search" class="alt">
						<form method="get" action="{here}index.html" role="search">
							<label for="query" class="skip">{search_label}</label>
							<input type="text" name="q" id="query" placeholder="{search_placeholder}" />
						</form>
					</section>

					<nav id="menu" aria-label="{menu_label}">
						<header class="major">
							<h2>{menu_label}</h2>
						</header>
						<ul>
{menu}
						</ul>
					</nav>

					<section>
						<header class="major">
							<h2>{latest_label}</h2>
						</header>
						<div class="mini-posts">{latest}</div>
						<ul class="actions">
							<li><a href="{here}index.html#cases" class="button">{all_files}</a></li>
						</ul>
					</section>

					<section id="help">
						<header class="major">
							<h2>{help_title}</h2>
						</header>
						<p>{help_text}</p>
						<ul class="contact">
							<li class="icon solid fa-phone">{help_police}<br /><a href="tel:+31900-8844">0900-8844</a></li>
							<li class="icon solid fa-flag"><span>{help_antidiscrimination}</span><br /><a href="https://www.discriminatie.nl/" rel="noopener">discriminatie.nl</a></li>
							<li class="icon solid fa-hands-helping">{help_victims}<br /><a href="https://www.slachtofferhulp.nl/" rel="noopener">slachtofferhulp.nl</a> · <a href="tel:+31900-0101">0900-0101</a></li>
						</ul>
					</section>

					<footer id="footer">
						<p class="copyright">{footer}</p>
					</footer>

				</div>
			</div>

		</div>

		<script src="{prefix}assets/js/jquery.min.js"></script>
		<script src="{prefix}assets/js/browser.min.js"></script>
		<script src="{prefix}assets/js/breakpoints.min.js"></script>
		<script src="{prefix}assets/js/util.js"></script>
		<script src="{prefix}assets/js/main.js"></script>
		<script src="{prefix}assets/js/archive.js"></script>
	</body>
</html>
'''.format(
        lang=t.get("htmlLang"), full_title=esc(full_title), description=esc(description), alternates=alternates,
        prefix=prefix, here=here, skip=esc(ui("skip")), site=esc(site), language_label=esc(ui("language")),
        languages=languages, body=body, note_html=note_html, search_label=esc(ui("search_label")),
        search_placeholder=esc(ui("search_placeholder")), menu_label=esc(ui("menu")), menu=menu,
        latest_label=esc(ui("latest")), latest=latest, all_files=esc(ui("all_files")),
        help_title=esc(ui("help_title")), help_text=ui("help_text"), help_police=esc(ui("help_police")),
        help_antidiscrimination=esc(ui("help_antidiscrimination")), help_victims=esc(ui("help_victims")),
        footer=ui("footer"), repo=esc(CONFIG.get("repo", "")), email=esc(CONFIG.get("email", "")), **og)


def clean_urls(html):
    """Link to folders, not to index.html: "../index.html#cases" becomes "../#cases", "index.html" becomes "./"."""
    return re.sub(r'(href|action)="((?:\.\./)*(?:[a-z-]+/)?)index\.html',
                  lambda m: '%s="%s' % (m.group(1), m.group(2) or "./"), html)


def write(path, content):
    if path.endswith(".html"):
        content = clean_urls(content)
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(content)


# ---------------------------------------------------------------- pages

def tags(t, c):
    out = '<span class="tag country">%s</span><span class="tag">%s</span>' % (
        esc(t.ui("country_" + c["country"])), esc(t.ui("type_" + c["type"])))
    if c["motive"] == "not-established":
        out += '<span class="tag warn">%s</span>' % esc(t.ui("motive_not_established"))
    return out


def case_row(t, c):
    tc = lambda k: t.get("cases", c["id"], k)
    n = len(c["sources"])
    count = t.ui("source_one") if n == 1 else t.ui("source_many", n=n)
    search = " ".join([tc("title"), tc("place"), tc("setting"), strip_refs(tc("victims")), tc("summary"),
                       t.ui("type_" + c["type"]), t.ui("country_" + c["country"])])
    return '''
										<li data-year="{year}" data-type="{type}" data-search="{search}">
											<div class="meta"><time datetime="{date}">{date_label}</time>{type_label}</div>
											<div>
												<h3><a href="cases/{id}.html">{title}</a></h3>
												<p class="place">{place}</p>
												<p>{summary}</p>
												{tags}<span class="tag">{count}</span>
											</div>
										</li>'''.format(
        year=c["date"][:4], type=c["type"], search=esc(search.lower()), date=c["date"], date_label=esc(t.date(c["date"])),
        type_label=esc(t.ui("type_" + c["type"])), id=c["id"], title=esc(tc("title")), place=esc(tc("place")),
        summary=esc(tc("summary")),
        tags=('<span class="tag warn">%s</span>' % esc(t.ui("motive_not_established")) if c["motive"] == "not-established" else ""),
        count=esc(count))


def page_index(t, prefix):
    ix = lambda k: t.get("index", k)
    nl_cases = [c for c in CASES if c["country"] == "NL"]
    years = sorted({c["date"][:4] for c in CASES}, reverse=True)
    types = sorted({c["type"] for c in CASES}, key=lambda k: t.ui("type_" + k))

    links = {"standards": "standards.html",
             "contribute": "standards.html#contribute", "submit": "submit.html", "help": "#help"}
    panels = "".join('''
										<article>
											<span class="icon solid {icon}"></span>
											<div class="content">
												<h3>{h}</h3>
												<p>{p}</p>
												<a href="{href}" class="button small">{btn}</a>
											</div>
										</article>'''.format(icon=p["icon"], h=esc(p["h"]), p=esc(p["p"]), href=links[p["link"]], btn=esc(p["btn"]))
                     for p in ix("panels"))

    body = '''
					<section id="banner">
						<div class="content">
							<header>
								<h1>{h1}</h1>
								<p>{subtitle}</p>
							</header>
							<p>{intro}</p>
							<ul class="actions">
								<li><a href="#cases" class="button big">{btn_browse}</a></li>
							</ul>
						</div>
						<div class="figures">
							<div><strong>{n_nl}</strong><span>{fig_nl}</span></div>
							<div><strong>{n_be}</strong><span>{fig_be}</span></div>
							<div><strong>{n_src}</strong><span>{fig_sources}</span></div>
						</div>
					</section>

					<section>
						<div class="features">{panels}
						</div>
					</section>

					<section id="cases">
						<header class="major">
							<h2>{cases_h}</h2>
						</header>
						<form class="filters" id="filters" role="search">
							<div class="search">
								<label for="f-query">{filter_search}</label>
								<input type="search" id="f-query" placeholder="{filter_search_ph}" />
							</div>
							<div>
								<label for="f-year">{filter_year}</label>
								<select id="f-year"><option value="">{all_years}</option>{year_opts}</select>
							</div>
							<div>
								<label for="f-type">{filter_type}</label>
								<select id="f-type"><option value="">{all_types}</option>{type_opts}</select>
							</div>
						</form>
						<p class="count" aria-live="polite" data-template="{showing}" data-clear="{clear}" data-empty="{no_match}"></p>
						<ul class="case-list" data-collection="all">{rows}
						</ul>
					</section>

					<section>
						<header class="major">
							<h2>{about_h}</h2>
						</header>
						<div class="row">
							<div class="col-6 col-12-medium">
								<h3>{why_h}</h3>
								<p>{why_p}</p>
							</div>
							<div class="col-6 col-12-medium">
								<h3>{not_h}</h3>
								<p>{not_p}</p>
							</div>
						</div>
					</section>
'''.format(
        h1=esc(ix("h1")), subtitle=esc(ix("subtitle")), intro=esc(ix("intro")), btn_browse=esc(ix("btn_browse")),
        n_nl=len(nl_cases), n_be=len([c for c in CASES if c["country"] == "BE"]),
        n_src=sum(len(c["sources"]) for c in CASES), fig_nl=esc(t.ui("fig_nl")),
        fig_be=esc(t.ui("fig_be")), fig_sources=esc(t.ui("fig_sources")), panels=panels,
        cases_h=esc(ix("cases_h")), filter_search=esc(t.ui("filter_search")), filter_search_ph=esc(t.ui("filter_search_ph")),
        filter_year=esc(t.ui("filter_year")), all_years=esc(t.ui("all_years")),
        year_opts="".join('<option value="%s">%s</option>' % (y, y) for y in years),
        filter_type=esc(t.ui("filter_type")), all_types=esc(t.ui("all_types")),
        type_opts="".join('<option value="%s">%s</option>' % (k, esc(t.ui("type_" + k))) for k in types),
        showing=esc(t.ui("showing")), clear=esc(t.ui("clear")), no_match=esc(t.ui("no_match")),
        rows="".join(case_row(t, c) for c in CASES),
        about_h=esc(ix("about_h")), why_h=esc(ix("why_h")), why_p=esc(ix("why_p")), not_h=esc(ix("not_h")),
        not_p=esc(ix("not_p")))
    return layout(t, prefix, "index.html", "", ix("description"), body, "index.html")


def page_case(t, prefix, c):
    tc = lambda k: t.get("cases", c["id"], k)
    notices = ""
    if c["motive"] == "not-established":
        notices += '<div class="notice"><p>%s</p></div>' % t.ui("motive_notice")
    if tc("note"):
        notices += '<div class="notice"><p>%s</p></div>' % tc("note")
    date_note = tc("dateNote")
    sources = "".join('<li id="source-%d"><a href="%s" rel="noopener" target="_blank">%s</a></li>' % (i + 1, esc(s["url"]), esc(s["name"]))
                      for i, s in enumerate(c["sources"]))
    response = tc("response")
    body = '''
					<section>
						<header class="main case-head">
							<p class="tags">{tags}</p>
							<h1>{title}</h1>
						</header>
						{notices}
						<dl class="case-facts">
							<dt>{l_date}</dt><dd><time datetime="{date}">{date_label}</time>{date_note}</dd>
							<dt>{l_place}</dt><dd>{place}</dd>
							<dt>{l_setting}</dt><dd>{setting}</dd>
							<dt>{l_victims}</dt><dd>{victims}</dd>
							<dt>{l_id}</dt><dd><code>{id}</code></dd>
						</dl>
						<div class="case-body">
							<p class="lead">{summary}</p>
							<h2>{l_established}</h2>
							<ul>{events}</ul>
							<h2>{l_proceedings}</h2>
							<p>{proceedings}</p>
							{response}
							<h2>{l_sources}</h2>
							<ol class="sources">{sources}</ol>
							<p><small>{reviewed} {correction_prompt} <a href="../standards.html#contribute" data-repo-link="/issues/new?template=correction.md&amp;title=Correction:%20{id}">{correction_link}</a>.</small></p>
						</div>
						<ul class="actions"><li><a class="button" href="../index.html#cases">{all_cases}</a></li></ul>
					</section>
'''.format(
        tags=tags(t, c), title=esc(tc("title")), notices=notices, l_date=esc(t.ui("date")), date=c["date"],
        date_label=esc(t.date(c["date"])), date_note=('<br /><small>%s</small>' % esc(date_note)) if date_note else "",
        l_place=esc(t.ui("place")), place=esc(tc("place")), l_setting=esc(t.ui("setting")), setting=esc(tc("setting")),
        l_victims=esc(t.ui("victims")), victims=with_refs(tc("victims")), l_id=esc(t.ui("case_id")), id=c["id"],
        summary=esc(tc("summary")), l_established=esc(t.ui("established")),
        events="".join("<li>%s</li>" % with_refs(e) for e in tc("events")),
        l_proceedings=esc(t.ui("proceedings")), proceedings=with_refs(tc("proceedings")),
        response=('<h2>%s</h2><p>%s</p>' % (esc(t.ui("responses")), with_refs(response))) if response else "",
        l_sources=esc(t.ui("sources")), sources=sources, reviewed=esc(t.ui("reviewed", date=t.date(c["reviewed"]))),
        correction_prompt=esc(t.ui("correction_prompt")), correction_link=esc(t.ui("correction_link")),
        all_cases=esc(t.ui("all_cases")))
    return layout(t, prefix, "cases/%s.html" % c["id"], tc("title"), strip_refs(tc("summary")), body, None)


def page_standards(t, prefix):
    st = lambda k: t.get("standards", k)
    body = '''
					<section>
						<header class="main">
							<h1>{title}</h1>
						</header>
						{body}
					</section>
'''.format(title=esc(st("title")), body=st("body"))
    return layout(t, prefix, "standards.html", st("title"), st("description"), body, "standards.html")


def page_submit(t):
    sb = lambda k: t.get("submit", k)
    ui = t.ui
    types = ["killing", "assault", "intimidation-vandalism", "stereotyping"]
    opt = lambda v, label: '<option value="%s">%s</option>' % (v, esc(label))
    body = '''
					<section>
						<header class="main">
							<h1>{title}</h1>
						</header>
						<p>{intro}</p>
						<div class="notice"><p>{privacy}</p></div>
						<form id="submit-case" class="submit-form" novalidate
							data-lang="{lang}" data-err="{err}" data-copied="{copied}">
							<div class="row gtr-uniform">
								<div class="col-4 col-12-small">
									<label for="s-date">{f_date}</label>
									<input type="date" id="s-date" name="date" required />
									<small>{f_date_help}</small>
								</div>
								<div class="col-4 col-12-small">
									<label for="s-country">{f_country}</label>
									<select id="s-country" name="country">{country_opts}</select>
								</div>
								<div class="col-4 col-12-small">
									<label for="s-type">{f_type}</label>
									<select id="s-type" name="type">{type_opts}</select>
								</div>
								<div class="col-12">
									<label for="s-place">{f_place}</label>
									<input type="text" id="s-place" name="place" placeholder="{f_place_ph}" required />
								</div>
								<div class="col-12">
									<label for="s-summary">{f_summary}</label>
									<textarea id="s-summary" name="summary" rows="5" required></textarea>
									<small>{f_summary_help}</small>
								</div>
								<div class="col-6 col-12-small">
									<label for="s-victims">{f_victims}</label>
									<textarea id="s-victims" name="victims" rows="3"></textarea>
									<small>{f_victims_help}</small>
								</div>
								<div class="col-6 col-12-small">
									<label for="s-proceedings">{f_proceedings}</label>
									<textarea id="s-proceedings" name="proceedings" rows="3"></textarea>
									<small>{f_proceedings_help}</small>
								</div>
								<div class="col-12">
									<label for="s-origin">{f_origin}</label>
									<select id="s-origin" name="origin">{origin_opts}</select>
								</div>
								<div class="col-12">
									<label for="s-sources">{f_sources}</label>
									<textarea id="s-sources" name="sources" rows="3" placeholder="https://" required></textarea>
									<small>{f_sources_help}</small>
								</div>
								<div class="col-12">
									<input type="checkbox" id="s-consent" name="consent" required />
									<label for="s-consent">{f_consent}</label>
								</div>
								<div class="col-12">
									<p class="form-error" role="alert" hidden></p>
									<ul class="actions">
										<li><button type="submit" class="button primary" data-action="github">{btn_github}</button></li>
										<li><button type="button" class="button" data-action="copy">{btn_copy}</button></li>
										<li><button type="button" class="button" data-action="email" hidden>{btn_email}</button></li>
									</ul>
									<p class="form-status" aria-live="polite"></p>
								</div>
							</div>
						</form>
						<h2>{after_h}</h2>
						<p>{after_p}</p>
					</section>
'''.format(
        title=esc(sb("title")), intro=esc(sb("intro")), privacy=sb("privacy"), lang=t.code,
        err=esc(sb("err_required")), copied=esc(sb("copied")), f_date=esc(sb("f_date")), f_date_help=esc(sb("f_date_help")),
        f_country=esc(sb("f_country")),
        country_opts=opt("NL", ui("country_NL")) + opt("BE", ui("country_BE")) + opt("LU", sb("country_LU")),
        f_type=esc(sb("f_type")),
        type_opts=opt("other", sb("type_other")) + "".join(opt(k, ui("type_" + k)) for k in types),
        f_place=esc(sb("f_place")), f_place_ph=esc(sb("f_place_ph")), f_summary=esc(sb("f_summary")),
        f_summary_help=esc(sb("f_summary_help")), f_victims=esc(sb("f_victims")), f_victims_help=esc(sb("f_victims_help")),
        f_proceedings=esc(sb("f_proceedings")), f_proceedings_help=esc(sb("f_proceedings_help")),
        f_origin=esc(sb("f_origin")),
        origin_opts=opt("unknown", sb("origin_unknown")) + opt("origin-link", sb("origin_yes")),
        f_sources=esc(sb("f_sources")), f_sources_help=esc(sb("f_sources_help")), f_consent=esc(sb("f_consent")),
        btn_github=esc(sb("btn_github")), btn_copy=esc(sb("btn_copy")), btn_email=esc(sb("btn_email")),
        after_h=esc(sb("after_h")), after_p=esc(sb("after_p")))
    return body


def page_404():
    t_nl, t_en = T("nl"), T("en")
    body = '''
					<section>
						<header class="main">
							<h1>{nl_t} · <span lang="en">{en_t}</span></h1>
						</header>
						<p>{nl_p}</p>
						<p lang="en">{en_p}</p>
						<ul class="actions"><li><a class="button" href="/">Home</a></li></ul>
					</section>
'''.format(nl_t=esc(t_nl.ui("notfound_title")), en_t=esc(t_en.ui("notfound_title")),
           nl_p=esc(t_nl.ui("notfound_text")), en_p=esc(t_en.ui("notfound_text")))
    # GitHub Pages serves 404.html at any depth, so asset paths must be absolute-from-site-root.
    # The site may live under /<repo>/, so the base is resolved at runtime.
    page = layout(t_nl, "", "index.html", t_nl.ui("notfound_title"), "", body, None)
    page = page.replace("<head>", '<head>\n\t\t<script>(function(){var m=location.pathname.match(/^\\/[^\\/]+\\//);var b=document.createElement("base");b.href=(location.hostname.endsWith("github.io")&&m&&!/\\.html$/.test(m[0])?m[0]:"/");document.head.appendChild(b);})();</script>', 1)
    return page


def main():
    for code, d in LANGS:
        t = T(code)
        prefix_lang = "../" if d else ""
        write(d + "index.html", page_index(t, prefix_lang))
        write(d + "standards.html", page_standards(t, prefix_lang))
        write(d + "submit.html", layout(t, prefix_lang, "submit.html", t.get("submit", "title"),
                                        t.get("submit", "description"), page_submit(t), "submit.html"))
        case_dir = os.path.join(ROOT, d, "cases")
        if os.path.isdir(case_dir):
            shutil.rmtree(case_dir)
        for c in CASES:
            write(d + "cases/%s.html" % c["id"], page_case(t, prefix_lang + "../", c))
    write("404.html", page_404())

    for w in sorted(set(warnings)):
        print("warning:", w, file=sys.stderr)
    print("Built %d languages, %d cases." % (len(LANGS), len(CASES)))


if __name__ == "__main__":
    main()
