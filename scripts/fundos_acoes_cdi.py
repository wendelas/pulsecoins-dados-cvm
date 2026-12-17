"""Fundo de ações do meio x CDI, com as cotas da CVM.

A regra, fixada antes da primeira execução, está em ../REGRAS.md. Esta é a versão pública do script do livro. Mudou em
relação ao original: os caminhos das pastas; a conferência contra um índice de mercado saiu, porque usava dado que não pode
ser redistribuído; e o CDI vai para um arquivo à parte (cdi-mensal.csv), que não é publicado. As contas são as mesmas.

Uso: python fundos_acoes_cdi.py <pasta com cad/> <painel-fundos-acoes.csv.gz>   (depois de baixar_cdi.py)
Saídas em dados/: fundos-acoes-cdi-mensal.csv, -janelas.csv, -quedas.csv, -sensibilidade.csv, -reais.csv, -topo-2008.csv
e -versoes-mensal.csv.
"""
import bisect
import csv
import gzip
import re
import statistics as st
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

from cvm_painel import ANTIGOS, cnpj, fins_de_mes, ler

ROOT = Path(__file__).resolve().parents[1] / "dados"
OUT = ROOT
BASE, FIM = "2002-03", "2026-10"
FORA = re.compile(r"EXTERIOR|\bBDR|GLOBAL|INTERNACIONAL|S ?& ?P|NASDAQ|\bAMERICA|EUROPA|\bCHINA|\bASIA|\bWORLD|US EQUIT"
                  r"|PETROBR|\bVALE\b|\bFGTS\b")


def na(s):
    return unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().upper()


def salvar(nome, linhas):
    with open(OUT / nome, "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)


class Historico:
    """Valor vigente numa data; antes do primeiro registro, o primeiro conhecido."""

    def __init__(self, zpath, nome, col, ini):
        d = defaultdict(list)
        for r in ler(zpath, nome):
            d[cnpj(r["CNPJ_FUNDO"])].append((r[ini] or r["DT_REG"], r[col]))
        self.d = {k: sorted(v) for k, v in d.items()}

    def em(self, c, dia):
        v = self.d.get(c)
        if not v:
            return None
        return v[max(0, bisect.bisect_right(v, (dia, "\uffff")) - 1)][1]


def mediana(x):
    return st.median(v for v, _ in x)


def cortada(x, peso):
    x = sorted(x)
    k = int(len(x) * 0.05)
    x = x[k:len(x) - k]
    p = [w if peso else 1.0 for _, w in x]
    return sum(v * w for (v, _), w in zip(x, p)) / sum(p)


def janelas(a, b):
    o = {}
    for anos in (1, 5, 10):
        k = 12 * anos
        v = [a[i + k] / a[i] > b[i + k] / b[i] for i in range(len(a) - k)]
        o[anos] = (len(v), sum(v))
    return o


def quedas(meses, v, limite=-25):
    out, p, i = [], 0, 1
    while i < len(v):
        if v[i] >= v[p]:
            p, i = i, i + 1
            continue
        t = j = i
        while j < len(v) and v[j] < v[p]:
            t = j if v[j] < v[t] else t
            j += 1
        dd = 100 * (v[t] / v[p] - 1)
        if dd <= limite:
            volta = j < len(v)
            out.append({"topo": meses[p], "fundo": meses[t], "queda_pct": round(dd, 1),
                        "recuperou_em": meses[j] if volta else "ainda não", "meses_ate_recuperar": j - p if volta else ""})
        p, i = j, j + 1
    return sorted(out, key=lambda q: q["queda_pct"])


def main(cad, painel):
    hz, rz = cad / "cad_fi_hist.zip", cad / "registro_fundo_classe.zip"
    classe = Historico(hz, "cad_fi_hist_classe.csv", "CLASSE", "DT_INI_CLASSE")
    condom = Historico(hz, "cad_fi_hist_condom.csv", "CONDOM", "DT_INI_CONDOM")
    exclus = Historico(hz, "cad_fi_hist_exclusivo.csv", "FUNDO_EXCLUSIVO", "DT_INI_ST_EXCLUSIVO")
    fic = Historico(hz, "cad_fi_hist_fic.csv", "FUNDO_COTAS", "DT_INI_ST_COTAS")
    alvo = Historico(hz, "cad_fi_hist_publico_alvo.csv", "PUBLICO_ALVO", "DT_INI_PUBLICO_ALVO")
    nome = Historico(hz, "cad_fi_hist_denom_social.csv", "DENOM_SOCIAL", "DT_INI_DENOM_SOCIAL")
    reg = {cnpj(r["CNPJ_Classe"]): r for r in ler(rz, "registro_classe.csv")}
    with open(cad / "cad_fi.csv", encoding="latin-1", newline="") as f:
        anb = {cnpj(r["CNPJ_FUNDO"]): na(r["CLASSE_ANBIMA"])
               for r in csv.DictReader(f, delimiter=";", quoting=csv.QUOTE_NONE) if r["CLASSE_ANBIMA"]}

    def ficha(c, tp, dia):
        """None se fora do universo; senão os atributos usados na sensibilidade."""
        r = reg.get(c)
        if r and r["Data_Registro"] and dia >= r["Data_Registro"]:
            cl, cd, ex = r["Classificacao"], r["Forma_Condominio"], r["Exclusivo"]
            fc, pa, nm = r["Classe_Cotas"], r["Publico_Alvo"], r["Denominacao_Social"]
        else:
            cl, cd, ex = classe.em(c, dia), condom.em(c, dia), exclus.em(c, dia)
            fc, pa, nm = fic.em(c, dia), alvo.em(c, dia), nome.em(c, dia)
        if cl is None:
            if not (tp in ANTIGOS and dia < "2006"):
                return None
        elif cl != "Ações":
            return None
        if cd == "Fechado" or ex == "S":
            return None
        a = na(r["Classificacao_Anbima"]) if r and r["Classificacao_Anbima"] else anb.get(c, "")
        fora = "EXTERIOR" in a or "MONO ACAO" in a or bool(FORA.search(na(nm)))
        cotas = fc == "S" if fc else tp == "FIC-FITVM"
        return {"fora": fora, "fic": cotas, "geral": na(pa or "") == "PUBLICO GERAL"}

    fim = fins_de_mes()
    meses = [m for m in sorted(fim) if BASE <= m <= FIM]
    cota, info = defaultdict(dict), {}
    with gzip.open(painel, "rt", encoding="utf8") as f:
        for r in csv.DictReader(f):
            if BASE <= r["mes"] <= FIM:
                k = (r["cnpj"], r["subclasse"])
                cota[r["mes"]][k] = float(r["cota"])
                info[(k, r["mes"])] = (float(r["patrimonio"] or 0), int(float(r["cotistas"] or 0)), r["tipo"])

    cdi, acc = {}, 1.0
    with open(ROOT / "cdi-diario.csv", encoding="utf8") as f:
        for r in csv.DictReader(f):
            acc *= 1 + float(r["value"]) / 100
            cdi[r["date"][:7]] = acc
    vcdi = [1000 * cdi[m] / cdi[BASE] for m in meses]

    grupos = {"principal": lambda f, n: not f["fora"], "S1 público geral": lambda f, n: not f["fora"] and f["geral"],
              "S2 sem fundos de cotas": lambda f, n: not f["fora"] and not f["fic"],
              "S3 só fundos de cotas": lambda f, n: not f["fora"] and f["fic"],
              "S4 100 cotistas ou mais": lambda f, n: not f["fora"] and n >= 100,
              "S7 com exterior e uma ação só": lambda f, n: True}
    ret = {g: [] for g in grupos}
    univ = {}
    for a, b in zip(meses, meses[1:]):
        fichas = {}
        for k in cota[a]:
            f = ficha(k[0], info[(k, a)][2], fim[a])
            if f:
                fichas[k] = f
        univ[a] = {k for k, f in fichas.items() if not f["fora"]}
        for g, ok in grupos.items():
            ret[g].append([(cota[b][k] / cota[a][k] - 1, max(info[(k, a)][0], 0.0)) for k, f in fichas.items()
                           if k in cota[b] and ok(f, info[(k, a)][1])])

    def cadeia(rs):
        v = [1000.0]
        for x in rs:
            v.append(v[-1] * (1 + x))
        return v

    p = ret["principal"]
    rm = [mediana(x) for x in p]
    v = cadeia(rm)
    q = [st.quantiles([y for y, _ in x], n=4) for x in p]

    # portão do número de fundos (o da correlação com o índice não é publicado; ver REGRAS.md)
    nmin = min(len(x) for x in p)
    print("PORTÃO: menor número de fundos", nmin, "| passou" if nmin >= 100 else "| NÃO PASSOU")

    salvar("cdi-mensal.csv", [{"mes": m, "cdi": round(x, 2)} for m, x in zip(meses, vcdi)])
    salvar("fundos-acoes-cdi-mensal.csv",
           [{"mes": m, "fundo_do_meio": round(v[i], 2), "fundos": len(p[i - 1]) if i else "",
             "retorno_mediano_pct": round(100 * rm[i - 1], 3) if i else "", "q25_pct": round(100 * q[i - 1][0], 3) if i else "",
             "q75_pct": round(100 * q[i - 1][2], 3) if i else ""} for i, m in enumerate(meses)])
    jan = [{"anos": a, "janelas": n, "fundo_venceu": w, "pct": round(100 * w / n, 1)} for a, (n, w) in janelas(v, vcdi).items()]
    salvar("fundos-acoes-cdi-janelas.csv", jan)
    qd = quedas(meses, v)
    salvar("fundos-acoes-cdi-quedas.csv", qd)
    print("final", round(v[-1]), "CDI", round(vcdi[-1]), jan, qd, sep="\n")

    series = {"principal": (0, rm)}
    for g in grupos:
        if g != "principal":
            i0 = meses.index("2005-01") if g.startswith("S4") else 0
            while any(len(x) < 30 for x in ret[g][i0:i0 + 1]):
                i0 += 1
            series[g] = (i0, [mediana(x) for x in ret[g][i0:]])
    series["S5 média simples cortada"] = (0, [cortada(x, False) for x in p])
    series["S6 média pelo patrimônio"] = (0, [cortada(x, True) for x in p])
    salvar("fundos-acoes-cdi-versoes-mensal.csv",
           [{"serie": g, "mes": m, "valor": round(x, 4)} for g in sorted(series)
            for m, x in zip(meses[series[g][0]:], cadeia(series[g][1]))])
    sens = []
    for g in sorted(series):
        i0, r = series[g]
        s = cadeia(r)
        c = [x / vcdi[i0] * 1000 for x in vcdi[i0:]]
        j = janelas(s, c)
        d = quedas(meses[i0:], s)
        sens.append({"serie": g, "base": meses[i0], "menor_n": min(len(x) for x in ret.get(g, p)[i0:]),
                     "final_fundo": round(s[-1]), "final_cdi": round(c[-1]),
                     **{f"venceu_{a}a_pct": round(100 * w / n, 1) for a, (n, w) in j.items()},
                     "pior_queda_pct": d[0]["queda_pct"] if d else "", "pior_queda_topo": d[0]["topo"] if d else ""})
    salvar("fundos-acoes-cdi-sensibilidade.csv", sens)
    for s in sens:
        print(s)

    reais = []
    for anos in (1, 5, 10):
        k, tot, ganhou, sumiu, pct = 12 * anos, 0, 0, 0, []
        for i in range(len(meses) - k):
            a, b = meses[i], meses[i + k]
            vivos = [u for u in univ[a] if u in cota[b]]
            g = sum(cota[b][u] / cota[a][u] > vcdi[i + k] / vcdi[i] for u in vivos)
            tot, ganhou, sumiu = tot + len(univ[a]), ganhou + g, sumiu + len(univ[a]) - len(vivos)
            pct.append(100 * g / len(vivos))
        reais.append({"anos": anos, "janelas": len(pct), "pares_fundo_janela": tot, "sem_cota_no_fim_pct": round(100 * sumiu / tot, 1),
                      "venceu_cdi_entre_os_que_ficaram_pct": round(100 * ganhou / (tot - sumiu), 1),
                      "media_das_janelas_pct": round(st.mean(pct), 1)})
    salvar("fundos-acoes-cdi-reais.csv", reais)
    for r in reais:
        print(r)

    topo, t = [], "2008-05"
    for m in meses[meses.index(t) + 1:]:
        x = [cota[m][u] / cota[t][u] for u in univ[t] if u in cota[m]]
        topo.append({"mes": m, "fundos_em_maio_2008": len(univ[t]), "com_cota": len(x), "mediana_reais": round(st.median(x), 3),
                     "acima_do_topo_pct": round(100 * sum(y >= 1 for y in x) / len(x), 1),
                     "encadeada": round(v[meses.index(m)] / v[meses.index(t)], 3)})
    salvar("fundos-acoes-cdi-topo-2008.csv", topo)
    for s in ("mediana_reais", "encadeada"):
        print("última vez abaixo do topo de maio/2008:", s, max(r["mes"] for r in topo if r[s] < 1 and r["mes"] < "2020"))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
