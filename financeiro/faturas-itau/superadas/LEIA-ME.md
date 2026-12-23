# Faturas superadas

Foto de **ciclo ainda em aberto**, ou export com rótulo de situação que a
leitura seguinte desmentiu. Ficam aqui, e não na pasta de cima, por um motivo
prático: `importar-faturas-itau.js` lê o diretório inteiro e **para** quando
acha duas versões da mesma fatura (cartão + mês de vencimento) que não batem —
é a guarda que impede somar a mesma fatura duas vezes. Com as duas na mesma
pasta, `faturas-itau/` deixa de ser importável de uma vez.

Nada é apagado: a foto do ciclo aberto é a procedência do número que estava
gravado antes de a fatura fechada chegar.

| Arquivo | Substituído por | Por quê |
|---|---|---|
| `faturaabertafinal_0442setembro2026.xlsx` | `fatura_0442_setembro2026_paga.xlsx` | ciclo aberto: 8 lançamentos e R$ 2.305,23 contra 19 e R$ 1.604,01 |
| `fatura_4846_outubro2026.xlsx` | `fatura_4846_outubro2026_nao_paga.xlsx` | ciclo aberto: 32 lançamentos e R$ 11.911,63 contra 58 e R$ 18.358,98 |
| `faturafechadafinal_0442agosto2026.xlsx` | `fatura_0442_agosto2026_paga.xlsx` | mesmo conteúdo; o rótulo passou de "fechada" para "paga" |
| `fatura_4846_setembro2026.xlsx` | `fatura_4846_setembro2026_paga.xlsx` | mesmo conteúdo; o rótulo passou de "paga_parcial" para "paga" |
