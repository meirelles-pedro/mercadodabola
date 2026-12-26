# RUNBOOK — atualização do Mercado da Bola

Roda 2x por dia (≈10h e ≈22h, horário da Bahia). Site: https://mercadodabola.monitorsocial.workers.dev
O repositório é **público**: nunca commitar texto de post, arquivos de resultado da Stilingue, nem ids de conta/painel da Stilingue.
Só dois arquivos mudam numa atualização: `pipeline/state.json` e `public/data.json`.

## 1. Coleta (MCP da Stilingue)

Janela: das últimas **14 horas** até agora (`date_range` no formato `YYYYMMDDHHmm:YYYYMMDDHHmm`, horário de Brasília/Bahia). A sobreposição com a rodada anterior é normal: o pipeline descarta o que já viu.
Sempre com `_save_result_to_file: true`, e anote o caminho de cada arquivo salvo.

Radar (`radar`, `data_type: posts`, `limit: 150`):
1. `(contratação OR reforço OR empréstimo OR acerta OR acertou OR encaminha OR sondagem OR proposta OR negocia OR interesse) AND (atacante OR zagueiro OR lateral OR volante OR meia OR goleiro OR centroavante)`
2. `(Bahia OR Vasco OR Grêmio OR Palmeiras OR Flamengo OR Corinthians OR "São Paulo" OR Cruzeiro OR Santos OR Fluminense) AND (contratação OR reforço OR empréstimo OR acertou OR encaminha OR sondou OR proposta OR negocia)`
3. `(Athletico OR Atlético OR Galo OR Bragantino OR Coritiba OR Fortaleza OR Juventude OR Mirassol OR Novorizontino OR "Vila Nova" OR Vitória) AND (contratação OR reforço OR empréstimo OR acertou OR encaminha OR sondou OR proposta OR negocia)`
Se alguma voltar com 150 itens, repita com `offset: 150`.

Painel "Stilingue Trends" (`warroom_query`, `path: publicacoes`, `channels: Twitter`, `limit: 500`, ids passados no prompt da tarefa), `query`:
`contratação OR reforço OR empréstimo OR acertou OR encaminha OR sondou OR proposta OR negocia`

## 2. Pré-filtro

```
python3 pipeline/mdb.py prep ARQUIVO1 ARQUIVO2 ...
```
Imprime `id|rede|trecho` de cada post novo com cara de mercado (YouTube, duplicados e já vistos saem antes). Os textos ficam só em `/tmp`.

## 3. Classificação

Leia todos os trechos e escreva `/tmp/cls.txt`, uma linha por id (ids sem linha contam como fora do tema):

```
12|F
13|R|Wagner Leonardo>Grêmio>Bahia>A
14|R|Pedro Lima>São Paulo>Bahia>S;Pedro Lima>São Paulo>Vasco>S
```

Categorias: `R` rumor de transferência · `O` opinião de torcedor · `F` fora do tema · `G` futebol sem rumor específico · `D` dirigente ou técnico · `X` transferência sem clube da Série A 2027 de nenhum lado.

Estágio (o que **este post** diz, não o que você sabe):
- `E` especulação: "pode", "estaria", alguém pediu, nome ventilado
- `S` sondagem: clube consultou, demonstrou interesse, monitora
- `N` negociação: proposta enviada, conversas, negocia, avança
- `A` acertado: jornalista/fonte diz que acertou, fechou, encaminhou, "falta assinar", exames
- `O` oficial: **só** quando o próprio clube anunciou (nota oficial, "anuncia", "oficializa"). "Assinou" dito por jornalista ou perfil de torcida é `A`
- `X` esfriou: desistiu, recusou, descartado, renovou com o clube atual, "não vai negociar"

Regras:
- Série A 2027: Athletico, Atlético-MG, Bahia, Bragantino, Corinthians, Coritiba, Cruzeiro, Flamengo, Fluminense, Fortaleza, Grêmio, Juventude, Mirassol, Novorizontino, Palmeiras, Santos, São Paulo, Vasco, Vila Nova, Vitória. Vale o movimento se pelo menos um lado estiver na lista (Internacional, Botafogo, Sport e Ceará estão na Série B em 2027).
- Use exatamente esses nomes de clube. Clube desconhecido: `?`. Jogador sem clube: `Sem clube`.
- Use o nome do jogador como já aparece no site (`public/data.json`) quando ele já existir (ex.: `Maílton`, `João Klaus`, `Lyncon`, `Everton Cebolinha`, `Vitinho (lateral)` para o lateral do Botafogo).
- Técnicos, dirigentes, preparadores e categorias de base fora.
- Opinião de torcedor ("quero fulano", "contratação ruim") é `O`, mesmo citando jogador.
- Um post que fala de vários jogadores: um movimento por jogador citado em contexto de mercado. Não invente destino que o post não diz.

## 4. Gravar e gerar

```
python3 pipeline/mdb.py add /tmp/cls.txt
python3 pipeline/mdb.py build
```

## 5. Conferências (se uma falhar, não publique)

- `build` rodou sem erro e o número de jogadores não caiu mais de 10% em relação ao `public/data.json` anterior (`git diff --stat` e compare com `git show HEAD:public/data.json`).
- `grep -c '"text"' pipeline/state.json` dá 0 e nenhum arquivo além de `pipeline/state.json` e `public/data.json` mudou (`git status`).
- Abra 3 cards que mudaram de estágio e confirme que o post destaque bate com o estágio.

## 6. Publicar

```
git add pipeline/state.json public/data.json
git commit -m "Atualização AAAA-MM-DD HHh"
git push origin main
```
O Cloudflare publica sozinho.
