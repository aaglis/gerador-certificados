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

## Layout

O layout reproduz o modelo ProGestores · Diálogos em Rede feito no Canva:
página 16:9 de 1200×675 pt (≈ 423×238 mm), com as posições, tamanhos e cores
tirados do PDF do modelo. As medidas ficam em pt no CSS de `montar_html()`.
O texto do corpo é um bloco que cresce para baixo: nomes longos quebram em
mais uma linha sem encostar na assinatura.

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
| `CAMINHO_ASSINATURA`              | Rubrica digitalizada (PNG transparente) impressa acima da linha (vazio = só a linha, como no modelo) |
| `LOGOS_RODAPE`                    | Logos do rodapé separadas por vírgula, cada uma como `caminho\|x\|y\|altura\|largura` em pt a partir do canto superior esquerdo da página (sem a largura, ela segue a proporção da imagem); `divisor\|x\|y\|altura` desenha a linha vertical |
| `COR_FUNDO` / `COR_CARTAO`        | Verde da página e branco do cartão             |
| `COR_DESTAQUE` / `COR_MOLDURA`    | Azul do bloco do canto e da linha da moldura   |
| `COR_TITULO` / `COR_TEXTO` / `COR_ASSINATURA` / `COR_DIVISOR` | Cores do título, do corpo, da assinatura (linha, nome e cargo) e do divisor do rodapé |
| `CAMINHO_TEXTURA`                 | PNG opcional da textura do cartão, página inteira (vazio = cartão liso) |
| `CAMINHO_FONTE`                   | Fonte do título (Raleway Light)                |
| `CAMINHO_FONTE_TEXTO` / `CAMINHO_FONTE_TEXTO_NEGRITO` | Fontes do corpo (Open Sauce One Regular e Bold) |
| `CAMINHO_FONTE_ASSINATURA`        | Fonte do nome e cargo de quem assina (Raleway Medium) |
| `PASTA_SAIDA`                     | Pasta de destino dos PDFs                      |

## Assets

A pasta `assets/` não é versionada. O layout ProGestores · Diálogos em Rede
espera estes arquivos em `assets/progestores/` (assim eles não se misturam
com os assets de outros modelos de certificado):

| Arquivo                                | Origem |
| -------------------------------------- | ------ |
| `logo-topo-progestores-dialogos.png`  | Logo do topo, extraído do PDF do modelo (674×172 px) |
| `logo-rodape-progestores.png`          | Logo ProGestores do rodapé, extraído do PDF do modelo (1087×162 px) |
| `logo-plafor.png`                      | `logo-plafor-blue.png` do projeto plaforedu (8292×2175), mesma arte do modelo |
| `logo-rodape-mec-governo.png`          | Ministério da Educação · Governo do Brasil, extraído do PDF do modelo (460×117 px) |
| `fonts/Raleway-Light.ttf`, `fonts/Raleway-Medium.ttf` | Pesos 300 e 500 da Raleway variável do [Google Fonts](https://fonts.google.com/specimen/Raleway) (licença OFL) |
| `fonts/OpenSauceOne-Regular.ttf`, `fonts/OpenSauceOne-Bold.ttf` | [Open Sauce Fonts](https://github.com/marcologous/Open-Sauce-Fonts) (licença OFL) |

Os logos extraídos do PDF têm a resolução que o Canva exportou: na tela e
impressos em A4 ficam nítidos, mas vale trocá-los pelos arquivos originais
(SVG ou PNG grande) quando o design enviar. Ao trocar, mantenha a caixa do
logo do topo (314,89×80,1 pt) ou ajuste `.logo-topo` no CSS.
