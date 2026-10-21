# Gerador de Certificados

Gera certificados de conclusão em PDF a partir de um template HTML+CSS,
com cores e logos configuráveis. A conversão HTML → PDF é feita pelo
[WeasyPrint](https://weasyprint.org/).

## Requisitos

- Python 3.10+
- Bibliotecas nativas do WeasyPrint: **Pango**, **Cairo** e **GObject**
  (no Debian/Ubuntu: `sudo apt install libpango-1.0-0 libpangocairo-1.0-0 libcairo2`;
  no macOS: `brew install pango`)

## Instalação

```bash
cd gerador-certificados
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Uso

Rode **de dentro da pasta `gerador-certificados/`** (os caminhos são relativos a ela):

```bash
python gerar_certificado.py "Nome Completo da Pessoa"
python gerar_certificado.py --planilha modelo_planilha.csv
```

O primeiro comando gera um certificado. O segundo gera um PDF por linha da
planilha, em `saida/certificado_<nome>.pdf`.

### Modelo da planilha

Use [modelo_planilha.csv](modelo_planilha.csv) como exemplo. É um CSV UTF-8
que pode ser aberto e editado no Excel, LibreOffice ou Google Sheets.
A primeira linha deve conter somente `nome`; cada linha seguinte contém o
nome completo de uma pessoa. Linhas vazias são ignoradas. Não repita nomes,
pois eles produziriam o mesmo arquivo PDF. Ao exportar, mantenha o formato
CSV UTF-8 com separador `;`.

Os dados do curso, carga horária, texto, identidade visual e assinatura são
iguais para todos os certificados da planilha e vêm do `.env` ou dos valores
padrão do script. O texto padrão menciona um evento e uma data específicos:
ajuste `MENSAGEM` e `LOCAL_DATA` antes de gerar certificados para outro
evento. Se usar `{data}` em `MENSAGEM` ou `LOCAL_DATA`, o script insere a data
em que for executado (ex.: `01 de setembro de 2026`).

## Configuração

Edite o arquivo `.env` para ajustar logos, cores, conteúdo e assinatura.
Use `.env.example` como referência.

| Variável                          | Descrição                                      |
| --------------------------------- | ---------------------------------------------- |
| `CAMINHO_LOGO`                    | Logo do cabeçalho (vazio = usa o nome da instituição) |
| `NOME_INSTITUICAO`                | Nome exibido quando não há logo                |
| `NOME_CURSO` / `CARGA_HORARIA`    | Dados do curso                                 |
| `MENSAGEM`                        | Texto do corpo (`{nome}`, `{curso}`, `{carga}`, `{instituicao}`, `{data}`; `{nome}` sai em negrito) |
| `LOCAL_DATA`                      | Linha de local e data abaixo do texto (aceita `{data}`) |
| `TITULO`                          | Título em destaque                             |
| `ASSINATURA_NOME` / `ASSINATURA_CARGO` | Assinatura do rodapé                      |
| `CAMINHO_ASSINATURA`              | Rubrica digitalizada (PNG transparente) impressa sobre a linha de assinatura (vazio = só a linha, para assinar à mão) |
| `LOGOS_RODAPE`                    | Logos do rodapé, alinhadas à direita e separadas por vírgula; cada item aceita altura própria via `caminho\|altura`, e `divisor` insere a linha vertical |
| `COR_FUNDO` / `COR_CARTAO`        | Verde da página e cinza do cartão              |
| `COR_DESTAQUE` / `COR_MOLDURA`    | Azul do bloco do canto e da linha da moldura   |
| `COR_TITULO` / `COR_TEXTO` / `COR_ASSINATURA` | Cores do título, do corpo e do nome/cargo de quem assina |
| `CAMINHO_TEXTURA`                 | PNG opcional da textura do cartão, página inteira (vazio = cartão liso) |
| `CAMINHO_FONTE`                   | Fonte do título (Raleway Regular)              |
| `CAMINHO_FONTE_TEXTO` / `CAMINHO_FONTE_TEXTO_NEGRITO` | Fontes do corpo (Aptos e Aptos Bold) |
| `CAMINHO_FONTE_ASSINATURA`        | Fonte do nome e cargo de quem assina (Raleway Regular) |
| `PASTA_SAIDA`                     | Pasta de destino dos PDFs                      |

## Assets

A pasta `assets/` não é versionada. O layout ProGestores · Diálogos em Rede
espera estes arquivos em `assets/progestores/` (assim eles não se misturam
com os assets de outros modelos de certificado):

| Arquivo                                | Origem |
| -------------------------------------- | ------ |
| `logo-progestores-dialogos.svg`        | Logo do topo: texto em curvas (Raleway ExtraBold e Light) |
| `logo-progestores.svg`                 | Logo do rodapé: texto em curvas (Raleway ExtraBold) |
| `logo-plafor.png`                      | `logo-plafor-blue.png` do projeto plaforedu (8292×2175) |
| `logo-mec.svg`                         | Assinatura do MEC com bandeira, extraída do manual oficial da Secom ([PDF](https://www.gov.br/secom/pt-br/acompanhe-a-secom/central-de-conteudo/guias-e-manuais/260623_manual_assinatura-governo-federal_defeso.pdf), p. 6) |
| `assinatura-marcelo.png`               | Rubrica em alta resolução, em tom azul-acinzentado |
| `fonts/Raleway-Regular.ttf`            | [Google Fonts](https://fonts.google.com/specimen/Raleway) (licença OFL) |
| `fonts/Aptos.ttf`, `fonts/Aptos-Bold.ttf` | [Microsoft Aptos Fonts](https://www.microsoft.com/en-us/download/details.aspx?id=106087) |
