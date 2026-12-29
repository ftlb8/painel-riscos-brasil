# Painel de riscos Brasil

Página que reúne sinais de risco para o Brasil: avisos de tempo, dengue, energia, água, preço da comida e leituras de notícias.

- `site/index.html`: a página.
- `coletar.py`: lê as fontes oficiais e grava `site/data.json`. Usa só a biblioteca padrão do Python.
- `noticias.json`: leituras de notícias e boletins, editadas à parte, com data e fonte.
- `.github/workflows/atualizar.yml`: roda a coleta a cada 30 minutos e atualiza a página.

Fontes: Inmet, InfoDengue (Fiocruz e FGV), ONS, Sabesp, IBGE pelo Banco Central.

O painel não substitui os alertas da Defesa Civil. Em emergência, ligue 199, 193 ou 192.
