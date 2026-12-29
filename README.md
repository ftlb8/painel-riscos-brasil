# Quem se Prepara

Site gratuito com guias de preparação para emergências no Brasil e um painel de riscos por estado.

- `site/index.html`: página inicial.
- `site/emergencias.html`, `crises.html`, `digital.html`, `financeiro.html`, `treino.html` e `apoio.html`: guias, que também podem ser baixados. No site, o endereço vai sem `.html`.
- `site/guia-*.html` e `site/mulheres.html`: só levam os endereços antigos aos novos.
- `site/resumo-*.pdf`: resumo de uma folha para imprimir.
- `site/riscos.html`: painel de riscos.
- `coletar.py`: lê as fontes oficiais e grava `site/data.json`. Usa só a biblioteca padrão do Python.
- `noticias.json`: leituras de notícias e boletins, editadas à parte, com data e fonte.
- `.github/workflows/atualizar.yml`: coleta os dados, troca `__BASE__` pelo endereço do site e atualiza as páginas.

Fontes do painel: Inmet, InfoDengue (Fiocruz e FGV), ONS, Sabesp, IBGE pelo Banco Central.

O site não substitui os alertas da Defesa Civil. Em emergência, ligue 199, 193 ou 192.

## Licença

Conteúdo sob CC BY-NC-SA 4.0. Veja [LICENSE.md](LICENSE.md).
