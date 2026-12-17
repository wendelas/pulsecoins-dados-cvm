"""Painel de fim de mês das cotas de fundos de ações (CVM), usado por fundos_acoes_cdi.py.

Só extrai: não calcula retorno nem escolhe fundo. Uso:
    python cvm_painel.py <pasta com inf/*.zip e cad/*.zip> <pasta de saída>

Antes, rode baixar_cdi.py: o calendário de fim de mês vem das datas do CDI.

Entradas (dados abertos da CVM, licença ODbL):
- inf/inf_diario_fi_*.zip: https://dados.cvm.gov.br/dados/FI/DOC/INF_DIARIO/DADOS/ (e /HIST/)
- cad/cad_fi.csv, cad/cad_fi_hist.zip e cad/registro_fundo_classe.zip: https://dados.cvm.gov.br/dados/FI/CAD/DADOS/
Saídas:
- painel-fundos-acoes.csv.gz (na pasta de saída): última cota de cada fundo em cada mês,
  até o último dia útil do CDI e no máximo 5 dias corridos antes dele.
- dados/arquivos.csv: nome, bytes e sha256 de cada arquivo usado e do painel.
Candidatos: todo CNPJ que já teve a classe "Ações" no cadastro (histórico ou novo) e, nos arquivos até
2005, todo fundo do tipo FITVM ou FIC-FITVM (inclui os que fecharam antes de existir o cadastro por classe).
"""
import csv
import gzip
import hashlib
import io
import re
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "dados"
ANTIGOS = {"FITVM", "FIC-FITVM"}


def cnpj(s):
    return re.sub(r"\D", "", s or "").zfill(14)


def ler(zpath, nome):
    with zipfile.ZipFile(zpath).open(nome) as f:
        yield from csv.DictReader(io.TextIOWrapper(f, "latin-1"), delimiter=";", quoting=csv.QUOTE_NONE)


def fins_de_mes():
    fim = {}
    with open(ROOT / "cdi-diario.csv", encoding="utf8") as f:
        for r in csv.DictReader(f):
            fim[r["date"][:7]] = r["date"]
    return fim


def candidatos(cad):
    s = {cnpj(r["CNPJ_FUNDO"]) for r in ler(cad / "cad_fi_hist.zip", "cad_fi_hist_classe.csv") if r["CLASSE"] == "Ações"}
    s |= {cnpj(r["CNPJ_Classe"]) for r in ler(cad / "registro_fundo_classe.zip", "registro_classe.csv")
          if r["Classificacao"] == "Ações"}
    return s


def um_arquivo(arg):
    zpath, cand, fim = arg
    ult = {}
    with zipfile.ZipFile(zpath) as z:
        for nome in z.namelist():
            with z.open(nome) as fh:
                for r in csv.DictReader(io.TextIOWrapper(fh, "latin-1"), delimiter=";", quoting=csv.QUOTE_NONE):
                    d = r["DT_COMPTC"]
                    m = d[:7]
                    if m not in fim or d > fim[m] or d[8:] < "20":
                        continue
                    if (date.fromisoformat(fim[m]) - date.fromisoformat(d)).days > 5:
                        continue
                    c = cnpj(r.get("CNPJ_FUNDO") or r.get("CNPJ_FUNDO_CLASSE"))
                    tp = r.get("TP_FUNDO") or r.get("TP_FUNDO_CLASSE") or ""
                    if c not in cand and not (tp in ANTIGOS and m < "2006"):
                        continue
                    try:
                        q = float(r["VL_QUOTA"])
                    except ValueError:
                        continue
                    if q <= 0:
                        continue
                    k = (c, r.get("ID_SUBCLASSE") or "", m)
                    if k not in ult or d >= ult[k][0]:
                        ult[k] = (d, r["VL_QUOTA"], r["VL_PATRIM_LIQ"], r["NR_COTST"], tp)
    return [k + v for k, v in ult.items()]


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


if __name__ == "__main__":
    ent, sai = Path(sys.argv[1]), Path(sys.argv[2])
    sai.mkdir(parents=True, exist_ok=True)
    fim, cand = fins_de_mes(), candidatos(ent / "cad")
    arqs = sorted((ent / "inf").glob("inf_diario_fi_*.zip"))
    with ProcessPoolExecutor(8) as ex:
        linhas = [x for parte in ex.map(um_arquivo, [(a, cand, fim) for a in arqs]) for x in parte]
    linhas.sort()
    painel = sai / "painel-fundos-acoes.csv.gz"
    with open(painel, "wb") as bruto, gzip.GzipFile("", "wb", fileobj=bruto, mtime=0) as g:
        t = io.TextIOWrapper(g, "utf8", newline="")
        w = csv.writer(t)
        w.writerow(["cnpj", "subclasse", "mes", "data", "cota", "patrimonio", "cotistas", "tipo"])
        w.writerows(linhas)
        t.flush()
    todos = arqs + [ent / "cad" / "cad_fi.csv", ent / "cad" / "cad_fi_hist.zip", ent / "cad" / "registro_fundo_classe.zip", painel]
    with open(ROOT / "arquivos.csv", "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(["arquivo", "bytes", "sha256"])
        w.writerows([p.name, p.stat().st_size, sha(p)] for p in todos)
    print("arquivos", len(arqs), "linhas", len(linhas), "fundos", len({x[0] for x in linhas}),
          "meses", linhas and (min(x[2] for x in linhas), max(x[2] for x in linhas)))
