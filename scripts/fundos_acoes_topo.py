"""Distância do fundo de ações do meio ao topo anterior. Regra em ../REGRAS.md.

Uso: python fundos_acoes_topo.py   (lê dados/fundos-acoes-cdi-mensal.csv)
Saída: dados/fundos-acoes-underwater-mensal.csv
"""
import csv
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "dados"
topo, linhas = 0.0, []
with open(OUT / "fundos-acoes-cdi-mensal.csv", encoding="utf8") as f:
    for r in csv.DictReader(f):
        v = float(r["fundo_do_meio"])
        topo = max(topo, v)
        linhas.append({"mes": r["mes"], "distancia_do_topo_pct": round(100 * (v / topo - 1), 1), "_": v < topo})
abaixo = sum(x.pop("_") for x in linhas)
with open(OUT / "fundos-acoes-underwater-mensal.csv", "w", newline="", encoding="utf8") as f:
    w = csv.DictWriter(f, fieldnames=["mes", "distancia_do_topo_pct"])
    w.writeheader()
    w.writerows(linhas)
print("meses", len(linhas), "abaixo do topo", abaixo, f"{100 * abaixo / len(linhas):.1f}%", "| último", linhas[-1])
