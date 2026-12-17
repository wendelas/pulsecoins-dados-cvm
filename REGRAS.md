# Regras pré-registradas

Cada regra foi escrita e registrada em commit **antes** de a conta ser feita. O repositório original é privado, então as datas e os códigos de commit abaixo são declaração nossa: não dá para conferi-los por aqui.

O texto é o do registro, com três omissões marcadas com [omitido]. Elas são números calculados com o Ibovespa, obtido de uma fonte que não permite redistribuição. Nada mais foi tirado.

## 1. Fundo de ações do meio × CDI (`fundos_acoes_cdi.py`)

Regra registrada em 12/12/2026, 21h11 (commit `0f1e4e5`). Resultado registrado no mesmo dia, 21h23 (commit `ef54f5a`).

**O que já se sabia:** teste de viabilidade em 2003, 2004, 2008 e 2020 (mediana × Ibovespa, correlação de [omitido]; mar/2020 −30,1%) e os números do Ibovespa × CDI desde 2000 ([omitido]). Nada da série completa dos fundos foi calculado antes desta regra.

**Pergunta:** quanto rendeu, por mês, o fundo de ações brasileiro do meio, e como isso se compara ao CDI?

**Universo em cada mês** (situação no fim do mês anterior):

1. Classe "Ações": pelo cadastro novo (RCVM 175) desde o registro da classe; antes, pelo cadastro histórico. Antes do primeiro registro histórico vale a primeira classe conhecida. Fundo FITVM ou FIC-FITVM sem nenhuma classe no cadastro (fechou cedo) entra até dez/2005, para não deixar só os sobreviventes.
2. Fora: fundo exclusivo e condomínio fechado.
3. Fora: quem investe no exterior (classe ANBIMA "Invest. no Exterior" ou nome com EXTERIOR, BDR, GLOBAL, INTERNACIONAL, S&P, NASDAQ, AMERICA, EUROPA, CHINA, ASIA, WORLD, US EQUIT) e fundo de uma ação só (ANBIMA "Mono Ação" ou nome com PETROBR, VALE ou VALE DO RIO DOCE como palavra, FGTS).
4. Fundos de cotas entram: são o que o investidor comum compra.

Dado de exclusivo, condomínio ou nome ausente: vale o primeiro conhecido; se não houver, o fundo entra.

**Retorno do mês:** cota do fim do mês / cota do fim do mês anterior − 1 (última cota até o último dia útil do CDI, no máximo 5 dias antes). A cota já desconta taxas e inclui dividendos. Sem IR.

**Série principal:** mediana dos retornos de cada mês, encadeada. Não é um fundo que exista: é o do meio a cada mês.

**Período:** base no fim de mar/2002; primeiro retorno abr/2002; último out/2026 (o CDI do repositório vai até nov/2026). CDI: SGS 12, acumulado entre os mesmos fins de mês.

**Medidas, iguais às do capítulo:** (a) R$ 1.000 no fundo do meio e no CDI; (b) % das janelas de 1, 5 e 10 anos em que o fundo venceu; (c) quedas de 25% ou mais, topo ao fundo em fim de mês, e meses até voltar ao topo.

**Portões:** pelo menos 100 fundos em todo mês e correlação mensal com o Ibovespa de 0,95 ou mais no período inteiro e em cada metade. Se falhar, a série não vai para o livro e o capítulo não muda. O Ibovespa é só conferência interna: nenhum número dele sai nos CSVs.

**Sensibilidade (mesmas medidas):** S1 só público geral (dado existe só em parte dos fundos); S2 sem fundos de cotas; S3 só fundos de cotas; S4 100 cotistas ou mais (desde jan/2005); S5 média simples, cortando 5% de cada ponta; S6 média ponderada pelo patrimônio, com o mesmo corte; S7 sem a exclusão 3.

**O que pode ser afirmado:** uma direção (venceu ou perdeu do CDI no período, mais ou menos da metade das janelas) só se a série principal e S1 a S6 concordarem. Os números publicados são os da principal, seja qual for o resultado.

**Leitura complementar:** fundos reais, não a mediana. Entre os fundos do universo no início de cada janela e com cota no fim, % que venceu o CDI, e % que já não tinha cota no fim (fechou, juntou ou mudou de código). Quem some tende a ter ido pior, então a % de vitória é provavelmente otimista; dito no texto se for usada.

### Acrescentado depois de ver os resultados (12/12/2026)

A série encadeada encostou no topo de maio/2008 já em out/2010, [omitido] antes do Ibovespa. Para não vender isso como recuperação, o script mede os fundos reais que existiam em maio/2008: quantos ainda tinham cota, a mediana deles e quantos estavam acima do topo em cada fim de mês. Só descrição; a regra e os números acima não mudaram.

Em 16/12/2026 o script passou a gravar também as séries de S1 a S7 (`fundos-acoes-cdi-versoes-mensal.csv`). Nenhuma conta mudou.

## 2. Distância ao topo anterior (`fundos_acoes_topo.py`)

Regra registrada em 12/12/2026, 21h32 (commit `3bc044e`). Resultado registrado no mesmo dia, 21h36 (commit `5b8d037`).

Mesma medida usada antes no livro para o Ibovespa, agora na série já publicada `fundos-acoes-cdi-mensal.csv` (mar/2002 a out/2026): valor do fim do mês / maior valor até ali − 1, e % dos meses abaixo do topo, contando o mês-base. Qualquer que seja o número, ele é publicado.

Já se sabia: as quatro quedas de 25% ou mais (`fundos-acoes-cdi-quedas.csv`).
