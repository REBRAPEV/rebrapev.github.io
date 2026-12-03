#!/usr/bin/env python3
"""Write the lab files of the infrastructure catalogue from the Google Sheet.

The sheet has two tabs, each read as CSV. In the REBRAPEV sheet the published
copies are Site_Laboratorios and Site_Equipamentos, which hold only approved
labs; the script still checks "publicar" itself:

  Laboratorios  one row per lab:
      id, publicar, nome, sigla, instituicao, unidade, cidade, uf, setor,
      responsavel, contato, site, agendamento, temas, descricao, foto,
      foto_alt, atualizado
  Equipamentos  one row per instrument:
      laboratorio (the lab's id), tipo, categoria, modelo, capacidades, acesso

Headers may carry accents and capitals ("Instituição" works). Only labs with
"publicar" set to sim/x/yes are written. Categories, access types, sectors and
themes may be given as the id or the name from _data/infraestrutura.yml.

Each published lab becomes _infraestrutura/<id>.md with "gerado: planilha" in
its front matter. Generated files whose lab is no longer published are removed;
files without that marker are hand-written and never touched.

Usage:
  python3 scripts/planilha_para_fichas.py \\
      --laboratorios <CSV URL or file> --equipamentos <CSV URL or file>

Problems are printed as warnings (and added to the GitHub job summary when run
in Actions). The script stops without changing anything if a tab cannot be read
or lacks its key columns, so an unpublished or broken sheet never empties the
catalogue.
"""

import argparse
import csv
import datetime as dt
import io
import os
import re
import sys
import unicodedata
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
MARKER = "planilha"
TRUE_WORDS = {"sim", "s", "x", "yes", "y", "true", "1", "ok"}
LAB_REQUIRED = ["id", "nome", "instituicao", "cidade", "uf", "responsavel", "contato"]
ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")

warnings = []


def warn(msg):
    warnings.append(msg)
    print(f"AVISO: {msg}", file=sys.stderr)


def fold(text):
    """Lower case, no accents, single underscores: 'Instituição ' -> 'instituicao'."""
    text = unicodedata.normalize("NFD", str(text or ""))
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def read_csv(source):
    if re.match(r"https?://", source):
        req = urllib.request.Request(source, headers={"User-Agent": "rebrapev-site-sync"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read()
    else:
        raw = Path(source).read_bytes()
    text = raw.decode("utf-8-sig")
    if text.lstrip().lower().startswith(("<!doctype", "<html")):
        raise SystemExit(f"ERRO: {source} devolveu uma página HTML, não um CSV. "
                         "A aba foi publicada na Web como CSV?")
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        raise SystemExit(f"ERRO: {source} está vazio.")
    header = [fold(h) for h in rows[0]]
    out = []
    for r in rows[1:]:
        if not any(cell.strip() for cell in r):
            continue
        out.append({h: (r[i].strip() if i < len(r) else "") for i, h in enumerate(header) if h})
    return header, out


def lookup(vocab):
    """Map folded id and folded name to id."""
    table = {}
    for item in vocab:
        table[fold(item["id"])] = item["id"]
        table[fold(item["nome"])] = item["id"]
    return table


def parse_date(text, fallback):
    text = (text or "").strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d.%m.%Y", "%d-%m-%Y"):
        try:
            return dt.datetime.strptime(text, fmt).date()
        except ValueError:
            pass
    if text:
        warn(f"data '{text}' não reconhecida; use AAAA-MM-DD ou DD/MM/AAAA")
    return fallback


def read_front_matter(path):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    return (yaml.safe_load(m.group(1)) or {}) if m else {}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--laboratorios", required=True)
    ap.add_argument("--equipamentos", required=True)
    ap.add_argument("--saida", default=str(ROOT / "_infraestrutura"))
    ap.add_argument("--vocab", default=str(ROOT / "_data" / "infraestrutura.yml"))
    args = ap.parse_args()

    vocab = yaml.safe_load(Path(args.vocab).read_text(encoding="utf-8"))
    cats, acessos = lookup(vocab["categorias"]), lookup(vocab["acessos"])
    setores, temas = lookup(vocab["setores"]), lookup(vocab["temas"])
    ufs = set(vocab["ufs"])

    lab_header, lab_rows = read_csv(args.laboratorios)
    eq_header, eq_rows = read_csv(args.equipamentos)
    for need, header, tab in ((["id", "publicar", "nome"], lab_header, "Laboratorios"),
                              (["laboratorio", "tipo"], eq_header, "Equipamentos")):
        missing = [c for c in need if c not in header]
        if missing:
            raise SystemExit(f"ERRO: a aba {tab} não tem as colunas {', '.join(missing)}. "
                             f"Colunas encontradas: {', '.join(header)}")

    out_dir = Path(args.saida)
    out_dir.mkdir(parents=True, exist_ok=True)
    existing = {p.stem: p for p in out_dir.glob("*.md")}
    generated = {stem for stem, p in existing.items() if read_front_matter(p).get("gerado") == MARKER}
    today = dt.date.today()

    # Instruments grouped by lab id.
    instruments = {}
    for n, r in enumerate(eq_rows, start=2):
        lab_id = r.get("laboratorio", "").strip().lower()
        if not lab_id or not r.get("tipo"):
            warn(f"Equipamentos, linha {n}: falta 'laboratorio' ou 'tipo'; linha ignorada")
            continue
        cat = cats.get(fold(r.get("categoria")))
        if not cat:
            warn(f"Equipamentos, linha {n} ({lab_id}, {r['tipo']}): categoria "
                 f"'{r.get('categoria', '')}' desconhecida; usando 'outros'")
            cat = "outros"
        acesso = acessos.get(fold(r.get("acesso")), "")
        if not acesso:
            warn(f"Equipamentos, linha {n} ({lab_id}, {r['tipo']}): acesso "
                 f"'{r.get('acesso', '')}' desconhecido; deixado em branco")
        instruments.setdefault(lab_id, []).append({
            "tipo": r["tipo"],
            "categoria": cat,
            "modelo": r.get("modelo", ""),
            "capacidades": r.get("capacidades", ""),
            "acesso": acesso,
        })

    published = set()
    seen = set()
    for n, r in enumerate(lab_rows, start=2):
        lab_id = r.get("id", "").strip().lower()
        if lab_id in seen:
            warn(f"Laboratorios, linha {n}: id '{lab_id}' repetido; linha ignorada")
            continue
        seen.add(lab_id)
        if fold(r.get("publicar")) not in TRUE_WORDS:
            continue
        if not ID_RE.match(lab_id):
            warn(f"Laboratorios, linha {n}: id '{lab_id}' inválido (use minúsculas, números e hífens); não publicado")
            continue
        missing = [c for c in LAB_REQUIRED if not r.get(c)]
        if missing:
            warn(f"Laboratorios, linha {n} ({lab_id}): faltam {', '.join(missing)}; não publicado")
            continue
        if lab_id in existing and lab_id not in generated:
            warn(f"{lab_id}: já existe uma ficha editada à mão em _infraestrutura/; a linha da planilha foi ignorada")
            continue
        uf = r["uf"].strip().upper()
        if uf not in ufs:
            warn(f"Laboratorios, linha {n} ({lab_id}): UF '{r['uf']}' desconhecida")
        setor = setores.get(fold(r.get("setor")), "")
        if not setor:
            warn(f"Laboratorios, linha {n} ({lab_id}): setor '{r.get('setor', '')}' desconhecido; deixado em branco")
        lab_temas = []
        for t in re.split(r"[;,]", r.get("temas", "")):
            if not t.strip():
                continue
            tid = temas.get(fold(t))
            if tid:
                lab_temas.append(tid)
            else:
                warn(f"Laboratorios, linha {n} ({lab_id}): tema '{t.strip()}' desconhecido; ignorado")
        eqs = instruments.pop(lab_id, [])
        if not eqs:
            warn(f"{lab_id}: publicado sem nenhum equipamento na aba Equipamentos")

        path = out_dir / f"{lab_id}.md"
        previous = read_front_matter(path) if path.exists() else {}
        fallback = previous.get("atualizado") or today
        if isinstance(fallback, str):
            fallback = parse_date(fallback, today)

        front = {
            "title": r["nome"],
            "sigla": r.get("sigla", ""),
            "instituicao": r["instituicao"],
            "unidade": r.get("unidade", ""),
            "cidade": r["cidade"],
            "uf": uf,
            "setor": setor,
            "responsavel": r["responsavel"],
            "contato": r["contato"],
            "site": r.get("site", ""),
            "agendamento": r.get("agendamento", ""),
            "temas": lab_temas,
            "equipamentos": eqs,
            "foto": r.get("foto", ""),
            "foto_alt": r.get("foto_alt", ""),
            "atualizado": parse_date(r.get("atualizado"), fallback),
            "gerado": MARKER,
        }
        body = (r.get("descricao") or "").strip()
        text = ("---\n# Gerado a partir da planilha da REBRAPEV: edite a planilha, não este arquivo.\n"
                + yaml.safe_dump(front, sort_keys=False, allow_unicode=True, width=1000)
                + "---\n" + (body + "\n" if body else ""))
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            path.write_text(text, encoding="utf-8")
            print(f"escrito: {path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}")
        published.add(lab_id)

    for lab_id in sorted(instruments):
        if lab_id not in seen:
            warn(f"Equipamentos: laboratório '{lab_id}' não existe na aba Laboratorios")

    for stem in sorted(generated - published):
        existing[stem].unlink()
        print(f"removido: {existing[stem].name}")

    print(f"{len(published)} laboratórios publicados, {len(warnings)} avisos.")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write(f"### Catálogo de infraestrutura\n\n{len(published)} laboratórios publicados.\n\n")
            if warnings:
                fh.write("**Avisos**\n\n" + "".join(f"- {w}\n" for w in warnings))


if __name__ == "__main__":
    main()
