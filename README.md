# O fundo de ações do meio, com dados da CVM

Base e método da série mensal de fundos de ações brasileiros usada na **Coleção Investimentos**, do PulseCoins. A série responde a uma pergunta: quanto rendeu, mês a mês, o fundo de ações que ficou no meio da fila?

- **Período:** fim de março de 2002 a outubro de 2026.
- **Fonte:** Portal de Dados Abertos da CVM, baixada em 12/12/2026.
- **Licenças:** dados (`dados/`) sob ODbL 1.0, com crédito à CVM; código (`scripts/`) sob MIT. Ver [Licenças](#licenças).
- **Regras:** escritas antes das contas (ver [REGRAS.md](REGRAS.md)).

Isto é material educacional. Não é recomendação de investimento, e rendimento passado não garante rendimento futuro.

## Fonte e crédito

Contém informações das bases "[Fundos de Investimento: Documentos: Informe Diário](https://dados.cvm.gov.br/dataset/fi-doc-inf_diario)" e "[Fundos de Investimento: Informação Cadastral](https://dados.cvm.gov.br/dataset/fi-cad)", da Comissão de Valores Mobiliários, acessadas pelo [Portal de Dados Abertos da CVM](https://dados.cvm.gov.br/) e disponibilizadas sob a [Open Database License (ODbL)](https://opendatacommons.org/licenses/odbl/1-0/). Os cálculos são do PulseCoins, não da CVM.

A comparação usa o CDI do Banco Central (SGS, série 12). Os valores dele não estão aqui: o script `baixar_cdi.py` os busca na fonte.

## Licenças

- **Dados (`dados/`):** [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Quem usar deve dar o crédito à CVM, como acima, e manter sob a mesma licença a base derivada que usar em público.
- **Código (`scripts/`):** [MIT](scripts/LICENSE). Ela não se estende aos dados.

Detalhes em [LICENSE.md](LICENSE.md).

## Método, em resumo

1. Para cada fundo de ações, pega a última cota de cada mês.
2. Deixa de fora fundos exclusivos, fechados, de exterior e de uma ação só.
3. Calcula o retorno de cada fundo no mês. A cota já desconta as taxas e inclui os dividendos. O imposto de renda não entra.
4. Fica com a mediana do mês, isto é, o fundo do meio: metade rendeu mais, metade rendeu menos.
5. Encadeia as medianas, partindo de R$ 1.000 no fim de março de 2002.

**Limites.** O "fundo do meio" não é um fundo que se possa comprar: é um fundo diferente a cada mês. Fundos que fecham saem da conta a partir do mês em que deixam de ter cota.

## Arquivos

| Arquivo em `dados/` | O que tem |
| --- | --- |
| `painel-fundos-acoes.csv.gz` | Última cota do mês de cada fundo candidato, com patrimônio e número de cotistas |
| `arquivos.csv` | Nome, tamanho e SHA-256 de cada arquivo baixado da CVM e do painel |
| `fundos-acoes-cdi-mensal.csv` | **A série principal:** valor, número de fundos, mediana e quartis de cada mês |
| `fundos-acoes-cdi-versoes-mensal.csv` | A principal e sete versões alternativas (S1 a S7) |
| `fundos-acoes-cdi-janelas.csv` | Em quantas janelas de 1, 5 e 10 anos a série venceu o CDI |
| `fundos-acoes-cdi-quedas.csv` | Quedas de 25% ou mais e tempo até voltar ao topo |
| `fundos-acoes-cdi-sensibilidade.csv` | As mesmas medidas em cada versão |
| `fundos-acoes-cdi-reais.csv` | A comparação com fundos reais, não com a mediana |
| `fundos-acoes-cdi-topo-2008.csv` | O que houve com os fundos que existiam em maio de 2008 |
| `fundos-acoes-underwater-mensal.csv` | Distância da série ao topo anterior |

A série principal sai sem a coluna do CDI que existe na versão interna do livro. As análises de cada capítulo que cruzam esta série com dados de outras fontes não estão aqui.

## Como refazer

Precisa de Python 3.10 ou mais novo, sem instalar nada além dele.

**A partir do painel** (cerca de 45 MB de download). Baixe `cad_fi.csv`, `cad_fi_hist.zip` e `registro_fundo_classe.zip` de https://dados.cvm.gov.br/dados/FI/CAD/DADOS/ para uma pasta `cad/` na raiz e rode, dentro de `scripts/`:

```
python baixar_cdi.py
python fundos_acoes_cdi.py ../cad ../dados/painel-fundos-acoes.csv.gz
python fundos_acoes_topo.py
```

Os arquivos de `dados/` são sobrescritos; use `git diff` para comparar.

**Desde o início** (cerca de 1,75 GB). Baixe também os `inf_diario_fi_*.zip` listados em `arquivos.csv`, de https://dados.cvm.gov.br/dados/FI/DOC/INF_DIARIO/DADOS/ e da subpasta `HIST/`, para uma pasta `inf/`. Depois de `baixar_cdi.py`, rode `python cvm_painel.py .. ../dados` e siga com os outros dois.

**O que esperar.** A CVM atualiza o cadastro, então pode haver diferenças pequenas. Refizemos a conta a partir do painel com o cadastro baixado em 16/12/2026: janelas, quedas e versões saíram iguais, e a série principal diferiu em menos de 0,1% em todos os meses. O `versoes-mensal` foi gerado com esse cadastro de 16/12; os outros arquivos, com o de 12/12, que é o listado em `arquivos.csv`. O caminho desde o início não foi repetido nesta versão pública.
