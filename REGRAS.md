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
