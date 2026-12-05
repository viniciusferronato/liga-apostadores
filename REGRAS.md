# Regras fixas da Liga dos Apostadores

1. **Zero token na rotina.** A atualização diária roda no GitHub Actions (`liga.yml`), sem Claude.
2. **Atualização à meia-noite (Dublin)**, com vários horários de reserva. O agendador do GitHub é pouco confiável
   (atrasa horas ou pula dias), então há 6 horários em minutos quebrados. Rodar várias vezes no dia é seguro.
3. **TheRundown: UMA consulta por dia**, dentro dessa atualização, só dos esportes/datas com jogo nas próximas 36 h
   e só a linha principal (`main_line=true`). Custo medido: ~200 pontos/dia (limite do plano grátis: 20.000/dia, 200.000/mês).
   Freios: 3.000 pontos/dia e 120.000/mês. Gasto registrado em `rundown_uso.json`. Sem a chave (`RUNDOWN_KEY`) ou com erro, a liga segue sem ela.
   Só se paga plano maior se o gasto real mostrar que falta cota ou se faltarem mercados (props, escanteios, ao vivo).
4. **Nunca confirmar aposta** na Stake pelo Claude no Chrome: só montar o boletim com o valor sugerido.
5. **Verdes**: só mercados que o usuário consegue apostar; odd mínima 1,30; uma verde por jogo e direção.
6. Banca real digitada pelo usuário (Insights) vale para os valores sugeridos; a banca fictícia dos personagens continua R$ 1.000.

## Como a verde é decidida (atualizado em 5/12/2026)
- Histórico por segmento (personagem × liga × faixa de odd) com **temporadas recentes pesando mais**: 21/22–23/24 peso 1, 24/25 peso 2, 25/26 e a temporada atual peso 3 (função `politica_json()` no Supabase; a versão antiga está em `sql/politica_json_v1.sql`).
- Exige vantagem ≥ 3% (já descontada a sorte), 40+ apostas (ponderadas), z ≥ 1, odd ≥ 1,30 e mercado que dá para apostar.
- **Teste andando para frente** (prever a temporada seguinte só com o passado), ROI das verdes na temporada seguinte: 24/25 +4,0%, 25/26 +4,9%, 26/27 (parcial) +10% a +15%, contra −3% a −4% de todas as apostas. Usar só a temporada passada deu −2,9%, −0,2% e +2,3%: não presta; o histórico longo é necessário e as recentes só ajudam a pesar.
- **Ponto fraco conhecido:** nas verdes cuja evidência vem de odd real da casa (1X2, total, handicap), o teste fora da amostra deu −1,8%, −7,8% e +3,5% (≈ −2,7% no total, dentro do erro estatístico). O lucro grande vem de mercados com odd estimada pelo nosso modelo (cartões, escanteios, chutes etc.). Por isso o painel mostra as duas separadas e a odd estimada deve ser conferida na Stake.
- Personagens sem teste histórico (chutes, NHL) não entram como verde: sem odd real não há como provar vantagem contra a casa.

## Caminho verde "ao vivo" (5/12/2026)
Ligas sem 5 temporadas de histórico (MLS, Holanda, NBA, NHL, NFL etc.) viram verde só com evidência da temporada atual:
apenas mercados com odd real (ML, 1x2, total, handicap), n ≥ 60, vantagem encolhida ≥ 3% e z ≥ 2. No teste dividido (escolher nos primeiros dias, medir nos seguintes) nenhum segmento passou ainda: a amostra de 27 dias é curta. Ativa sozinho conforme os dados crescem.

## Verde por frequência (chutes no alvo) — 5/12/2026
Sem odd histórica da casa para chutes no alvo, o teste é a frequência real em 7 temporadas: Bakugo (xG 2,9+, mais de 9,5 no alvo) acerta 54–61% todo ano (base 35–46%), Deku (mais de 8,5) 56–64%. Viram verdes; só valem se a odd REAL da Stake for ≥ 1,03/frequência (Bakugo 1,91, Deku 1,84). Risco: a Stake pode já precificar isso; a conferência no Chrome é o teste de verdade.
