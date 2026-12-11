# REBRAPEV website

Source for the REBRAPEV organization website at https://rebrapev.github.io.

## Structure

- `_config.yml`: site-wide Jekyll configuration
- `_data/navigation.yml`: main navigation
- `_layouts/` and `_includes/`: shared page structure
- `assets/css/main.css`: visual design
- `assets/images/`: logo, icons and photographs (event photos in `assets/images/eventos/<slug>/`)
- `_eventos/`: one Markdown file per event (Jekyll collection, see below)
- `_noticias/`: one Markdown file per news item (Jekyll collection, see below)
- `_infraestrutura/`: one Markdown file per lab in the infrastructure catalogue (see below)
- `scripts/planilha_para_fichas.py`: writes `_infraestrutura/` from the Google Sheet
- `assets/js/theme.js`: light/dark theme toggle
- root Markdown files: public site sections

## Editing content

Most routine updates only require editing a Markdown file. Navigation labels and destinations are centralized in `_data/navigation.yml`.

## Adding an event

Each event is one file in `_eventos/`, published at `/eventos/<file name>/`. The
index at `/eventos/` and the event block on the home page are generated from these
files, so nothing else needs editing.

1. Copy an existing file in `_eventos/` and name it `AAAA-MM-DD-short-name.md`
   (the name becomes the URL, e.g. `/eventos/2026-09-28-kickoff-curitiba/`).
2. Fill in the front matter:

   ```yaml
   title: "Event title"
   date: 2027-03-10          # start date: sorting and upcoming/past split
   end_date: 2027-03-12      # optional, multi-day events
   time: "09:00–18:00"       # optional
   location: "Venue, City, UF"
   format: presencial        # presencial | online | híbrido
   context: "Host event"     # optional
   participants: "..."       # optional
   type: rede                # rede (REBRAPEV event, can be featured on the home page) | comunidade (event of interest, listed on /eventos/ only)
   summary: "One sentence for the index card and the home page."
   cover: /assets/images/eventos/<slug>/photo.jpg      # optional
   cover_alt: "Description of the photo"
   cover_caption: "Caption on the home page"          # optional
   gallery:                  # optional
     - src: /assets/images/eventos/<slug>/photo.jpg
       alt: "Description of the photo"
       caption: "Caption. <span>City, date.</span>"
       width: 2000
       height: 1126
       wide: true            # full width; items without it go two per row
   ```

3. Write the description below the front matter. The gallery appears after the
   text, or where you put the line `<!-- galeria -->` (use it once). A single extra
   photo can be placed anywhere in the text with
   `{% include event-figure.html src="..." alt="..." caption="..." width="..." height="..." wide=true %}`.
4. Put the photos in `assets/images/eventos/<slug>/`, where `<slug>` is the file
   name without `.md`.

"Próximos eventos" versus "Eventos realizados" is decided when the site is built
(GitHub Pages is static): an event moves to the past list on the first build after
its last day. Pushing any change, or re-running the Pages build, refreshes it.

## Adding a news item

Each news item is one file in `_noticias/`, published at `/noticias/<file name>/`.
The index at `/noticias/` shows the most recent item as a larger card and the rest
below it, newest first.

1. Copy an existing file in `_noticias/` and name it `AAAA-MM-DD-short-name.md`,
   using the date the item is posted on the site.
2. Fill in the front matter:

   ```yaml
   title: "Title in Portuguese"
   date: 2026-10-08          # date posted on the REBRAPEV site
   summary: "One or two sentences for the card on /noticias/."
   source: "Publication name"                 # optional, for external articles
   source_title: "Original headline"          # optional
   source_url: "https://..."                  # optional: adds a "Ler a matéria original" box
   source_lang: fr                            # optional: fr, en, es, de or it
   source_date: 2026-10-02                    # optional: original publication date
   image: /assets/images/noticias/<slug>/photo.jpg   # optional, only images we may publish
   image_alt: "Description of the photo"
   image_caption: "Caption"
   ```

3. Write a short text in Portuguese below the front matter, in our own words.
   For external articles, summarise and link; do not copy the original text or
   its photos.

## Infrastructure catalogue

The catalogue at `/infraestrutura/` lists one card per lab, with filters by
technique, access, state and type of institution. Each lab is one file in
`_infraestrutura/`, published at `/infraestrutura/<file name>/`. The page and the
"Infraestrutura" menu entry appear on their own once the folder holds a lab; while
it is empty, the page shows how to send information.

Names shown for techniques, access types, sectors and research themes come from
`_data/infraestrutura.yml`. Lab files use the ids from that file. To add a value
(say, a new technique), add it there.

### Source of the data: the Google Sheet

The labs are kept in a Google Sheet with two tabs:

| Tab | One row per | Columns |
| --- | --- | --- |
| `Laboratorios` | lab | `id`, `publicar`, `nome`, `sigla`, `instituição`, `unidade`, `cidade`, `uf`, `setor`, `responsável`, `contato`, `site`, `agendamento`, `temas`, `descrição`, `foto`, `foto_alt`, `atualizado` |
| `Equipamentos` | instrument | `laboratório` (the lab's `id`), `tipo`, `categoria`, `modelo`, `capacidades`, `acesso` |

- `id`: short, lower case, hyphens, unique, e.g. `ufscar-vitroceramicas`. It is the
  page address and links the instruments to their lab.
- `publicar`: `sim` only once the lab has approved its card. Rows without it are
  never published, and a lab switched back to `não` is removed from the site.
- `setor`, `categoria`, `acesso` and `temas` take the ids or the names in
  `_data/infraestrutura.yml` (accents and capitals do not matter). `temas` takes
  several, separated by commas.
- `atualizado`: date of the lab's last confirmation (`AAAA-MM-DD` or `DD/MM/AAAA`).
- `foto`: a path such as `/assets/images/infraestrutura/<id>.jpg`, with the photo
  added to the repository (resized to about 900 px, location data removed). For
  several photos, separate the paths with `;` and give `foto_alt` the same
  number of `;`-separated captions; they are shown side by side.
- Required for publication: `id`, `nome`, `instituição`, `cidade`, `uf`,
  `responsável`, `contato`. A lab missing one is skipped with a warning.

The sheet also has `Notas (privado)` for contact history and consent, and two
generated tabs, `Site_Laboratorios` and `Site_Equipamentos`. These copy, by
formula, only the labs marked `publicar = sim` and their instruments. They are
the only tabs published, so cards still waiting for approval stay private. Do
not edit them by hand.

### Sync from the sheet to the site

`.github/workflows/sync-infraestrutura.yml` runs every day at 06:17 (São Paulo)
and on demand. It downloads the two `Site_` tabs as CSV, runs
`scripts/planilha_para_fichas.py`, and commits any change to `_infraestrutura/`,
which republishes the site (the same mechanism as the hero-image workflow).

The two published links (the sheet's `Site_Laboratorios` and
`Site_Equipamentos` tabs, published to the web as CSV) are written in the
workflow file. They show only approved labs, which are public on the site
anyway, so they are not secret. To point the sync at another sheet, change them
there, or set repository variables `INFRA_LABORATORIOS_CSV` and
`INFRA_EQUIPAMENTOS_CSV` (Settings → Secrets and variables → Actions →
Variables), which take precedence.

To sync now instead of waiting for the next morning: Actions → Sync
infrastructure catalogue → Run workflow. The run summary lists any warnings
(unknown category, missing contact, instrument without a lab).

The script stops without changing anything if a tab cannot be read, so an
unpublished or broken sheet never empties the catalogue. To run it locally:

```bash
pip install pyyaml
python3 scripts/planilha_para_fichas.py --laboratorios <CSV link or file> --equipamentos <CSV link or file>
```

### Hand-written lab files

A lab can also be added directly as `_infraestrutura/<id>.md`, without the sheet.
The sync never touches files that lack the line `gerado: planilha`.

```yaml
---
title: "Laboratório de Vitrocerâmicas"
sigla: "LaVC"                   # optional
instituicao: "Universidade ..."
unidade: "Departamento de ..."  # optional
cidade: "São Carlos"
uf: SP
setor: academia                 # academia | industria | servico
responsavel: "Nome Sobrenome"
contato: "lab@instituicao.br"
site: "https://..."             # optional
agendamento: "https://..."      # optional: booking page, multi-user system or a sentence
temas: [processamento-cristalizacao, estrutura-propriedades]
equipamentos:
  - tipo: "DSC"
    categoria: termica
    modelo: ""                  # optional
    capacidades: "até 1500 °C; ar, N2 ou Ar"
    acesso: multiusuario        # interno | colaboracao | multiusuario | servico
foto: ""                        # optional
foto_alt: ""
atualizado: 2027-02-10
---
Two or three sentences about the lab, in Portuguese.
```

## Local preview

With Ruby and Bundler installed:

```bash
bundle install
bundle exec jekyll serve
```

Then open http://localhost:4000.

## Logo

The mark is an **amorphous atomic network**: nodes joined by bonds of near-constant
length but irregular angles, closing into rings of different sizes (4, 6 and 6). That
lack of long-range order is what distinguishes a glass from a crystal, so the mark
depicts the object of the network's research rather than merely decorating it. The
single warm node stands for a network modifier — the doping ion sitting in the
silicate network — and doubles as the focal point of the brand. Read as a graph
instead of as a structure, the same drawing is a *rede*: people and institutions
connected without a fixed hierarchy.

| File | Use |
| --- | --- |
| `assets/images/rebrapev-logo.svg` | Horizontal lockup (mark + wordmark) for slides, posters and documents |
| `assets/images/rebrapev-mark.svg` | Mark on its own |
| `assets/images/favicon.svg` | Browser tab icon; heavier strokes so it survives 16 px |
| `assets/images/favicon-32.png` | PNG fallback for browsers without SVG favicon support |
| `assets/images/apple-touch-icon.png` | 180x180 home-screen icon, brand tile |

The header draws the mark as inline SVG in `_includes/header.html` rather than
loading a file, so it picks up `--brand` and `--accent` and follows the light/dark
theme toggle. The standalone files carry those colours themselves and switch on
`prefers-color-scheme`. Both are generated from the same coordinates: if the geometry
is ever changed, update every copy together.

The lockup sets the wordmark in the same system font stack the site uses for its own
header, so it renders consistently with the live site; it is not converted to
outlines, which means it needs those fonts to be available.

## Design provenance

The first version was developed with the existing `hbrmn/hbrmn.github.io` site as a visual and structural reference and after reviewing the current Academic Pages template. The REBRAPEV layout and CSS were deliberately simplified rather than copying the full legacy theme stack.
