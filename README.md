# Archief van anti-Aziatisch racisme in Nederland
### Archive of Anti-Asian Racism in the Netherlands

https://antiaziatischracisme.com

A sourced, static archive of attacks on people of East and Southeast Asian origin in the
Netherlands, Belgium and Luxembourg. Each incident has one case file,
and every factual statement links to a numbered published source.

Seven language editions are available: Nederlands (default, at the site root), English, 简体中文,
繁體中文, 日本語, 한국어 and Tiếng Việt. The Dutch and English texts are the reference
versions.

Structure and editorial standards are adapted from the
[Archive of Violence Against Asians in America](https://cn-vsjfd6ga.penstairs.ai/).
The design is [Editorial by HTML5 UP](https://html5up.net/editorial) (CC BY 3.0); keep the
credit in the footer.

## How it is built

```
src/
  data/cases.json        language-neutral facts: id, date, country, type, sources ...
  i18n/<lang>.json       all text for one language: interface, pages, case texts
  config.json            GitHub repository and optional submission email
  build.py               generates the HTML (Python 3 standard library only)
  issue_to_case.py       drafts a case from an approved submission issue
assets/                  template CSS/JS, archive.css, archive.js, self-hosted fonts
index.html …             generated Dutch edition (site root)
en/ zh-hans/ zh-hant/ ja/ ko/ vi/   generated editions
```

After any change in `src/`, run

```sh
python3 src/build.py
```

and commit the source together with the generated HTML. The build prints a warning for every
string a translation is missing. A missing string falls back to English.

## Publish on GitHub Pages

1. Push the repository to GitHub.
2. In **Settings → Pages**, set the source to **Deploy from a branch**, branch `main`,
   folder `/ (root)`.
3. The site's domain is **antiaziatischracisme.com**. The `CNAME` file in the root tells
   GitHub Pages; enter the same domain under **Settings → Pages → Custom domain** and tick
   **Enforce HTTPS**. At the registrar, point the apex domain at GitHub Pages with `A`
   records `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`
   (and `AAAA` records `2606:50c0:8000::153` … `8003::153`), and add a `CNAME` record for
   `www` pointing to `<owner>.github.io`.
4. Set `"repo": "owner/name"` in `src/config.json` and rebuild. On a custom domain the site
   cannot work out the repository by itself, and the submission form needs it.

The pages are fully static and work without JavaScript, apart from filtering the case list.
Fonts are self-hosted, so visitors' browsers make no requests to Google: Source Sans Pro for
Latin text and Source Han Sans (Noto Sans CJK build) for Chinese, Japanese and Korean.

## Submissions from visitors

Every language edition has a **submission form** (`submit.html`). The page itself sends
nothing anywhere. Visitors can:

- **Continue on GitHub**: opens a pre-filled issue using `.github/ISSUE_TEMPLATE/new-case.yml`
  (free GitHub account needed);
- **Copy as text**: for sending by email or message;
- **Send by email**: shown only if an address is set in `src/config.json`.

Submissions are public issues and are never published automatically. To review one:

1. Check it against the standards page and discuss it in the issue if needed.
2. Add the label **`approved`**. The workflow `.github/workflows/draft-case.yml` runs
   `src/issue_to_case.py`, drafts the case into `src/`, rebuilds the site and opens a pull
   request with a checklist.
3. Edit the draft in the PR (title, source names, events with `[n]` references, translations),
   then merge. The site updates when the PR is merged.

One-time setup on GitHub:

- create the labels `new-case` and `approved`;
- under **Settings → Actions → General**, enable *Allow GitHub Actions to create and approve
  pull requests*;
- if the site runs on a custom domain, set `"repo": "owner/name"` in `src/config.json` and
  rebuild, so the form knows where to open issues (on `*.github.io` it is detected
  automatically).

Only people with triage rights can add labels, so visitors cannot trigger the workflow.

## Adding or updating a case by hand

1. Add an entry to `src/data/cases.json`. Give it a permanent `id`
   (`<country>-<place>-<year>`), its `date`, `country`, `type` (one of the `type_*` keys in
   the language files), `motive` (`origin-link`, or `not-established`, shown as "Court: no racist motive
   established") and `sources`.
2. Add the case text under `cases.<id>` in **every** file in `src/i18n/`. An optional `note`
   is shown as a highlighted box, for example when prosecutors dispute a racist motive. Cite sources as
   `[1]`, `[2]` …, in the same order as `sources`.
3. Follow the rules in the standards page. Never name suspects, never infer ethnicity, and
   keep victims' names in the Latin spelling the sources use.
4. Run the build.

The "propose a case" and "suggest a correction" buttons find the repository automatically
from `"repo"` in `src/config.json` (needed on antiaziatischracisme.com), or automatically
on `*.github.io`. Without either, they fall back to the contribute section of the
standards page.
# antiaziatischracisme.com
