"""Baixa o CDI diário (Banco Central, SGS, série 12) para dados/cdi-diario.csv. O arquivo não é publicado aqui.

Uso: python baixar_cdi.py [AAAA-MM-DD final]   (padrão: 2026-11-05, o último dia usado no livro)
"""
import csv
import json
import sys
import urllib.request
from datetime import date
from pathlib import Path

DESTINO = Path(__file__).resolve().parents[1] / "dados" / "cdi-diario.csv"
URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.12/dados?formato=json&dataInicial={}&dataFinal={}"
fim = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else date(2026, 11, 5)
linhas = {}
for ano in range(2000, fim.year + 1, 5):  # a API limita o período de cada consulta de série diária
    a, b = date(ano, 1, 1), min(date(ano + 4, 12, 31), fim)
    with urllib.request.urlopen(URL.format(a.strftime("%d/%m/%Y"), b.strftime("%d/%m/%Y")), timeout=60) as r:
        for x in json.load(r):
            d, m, y = x["data"].split("/")
            linhas[f"{y}-{m}-{d}"] = x["valor"]
with open(DESTINO, "w", newline="", encoding="utf8") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["date", "value"])
    w.writerows(sorted(linhas.items()))
print("dias", len(linhas), "de", min(linhas), "a", max(linhas))
