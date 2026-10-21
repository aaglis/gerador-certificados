# Gerador de Certificados

Gera certificados de conclusão em PDF a partir de um template HTML+CSS,
com cores e logos configuráveis. A conversão HTML → PDF é feita pelo
[WeasyPrint](https://weasyprint.org/).

## Requisitos

- Python 3.10+
- Bibliotecas nativas do WeasyPrint: **Pango**, **Cairo** e **GObject**
  (no Debian/Ubuntu: `sudo apt install libpango-1.0-0 libpangocairo-1.0-0 libcairo2`)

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
ajuste `MENSAGEM` antes de gerar certificados para outro cliente. Se usar
`{data}` em `MENSAGEM`, o script insere a data em que for executado.

Nomes longos podem empurrar o texto para cima da assinatura. Nesse caso o
script alarga a caixa do texto de 205 para 220 mm e, se ainda não couber,
reduz a fonte do corpo em passos de 0,5 pt (até 14 pt). Certificados que já
cabem no layout padrão saem sem nenhuma mudança.

## Configuração

Edite o arquivo `.env` para ajustar logos, cores, conteúdo e assinatura.
Use `.env.example` como referência.

| Variável                          | Descrição                                      |
| --------------------------------- | ---------------------------------------------- |
| `CAMINHO_LOGO`                    | Logo do cabeçalho (vazio = usa o nome da instituição) |
| `NOME_INSTITUICAO`                | Nome exibido quando não há logo                |
| `NOME_CURSO` / `CARGA_HORARIA`    | Dados do curso                                 |
| `MENSAGEM`                        | Texto do corpo (`{nome}`, `{curso}`, `{carga}`, `{instituicao}`, `{data}`; `{nome}` sai em negrito) |
| `LOCAL_DATA`                      | Linha opcional de local e data abaixo do texto (aceita `{data}`; vazio = sem a linha) |
| `TITULO`                          | Título em destaque                             |
| `ASSINATURA_NOME` / `ASSINATURA_CARGO` | Assinatura do rodapé                      |
| `CAMINHO_ASSINATURA`              | Rubrica digitalizada impressa acima do nome (vazio = espaço em branco + linha para assinar à mão) |
| `LOGOS_RODAPE`                    | Logos do rodapé, caminhos separados por vírgula; cada item aceita altura própria via `caminho\|altura` |
| `COR_FUNDO` / `COR_CARTAO` / `COR_DESTAQUE` / `COR_TEXTO` | Cores (hex) injetadas no CSS |
| `CAMINHO_TEXTURA`                 | PNG da textura do cartão, página inteira (vazio = textura de ondas via SVG) |
| `CAMINHO_FONTE`                   | `.ttf` opcional para o título (vazio = fonte padrão) |
| `CAMINHO_FONTE_TEXTO` / `CAMINHO_FONTE_TEXTO_NEGRITO` | `.ttf` do corpo (regular e negrito), embutidos no PDF (vazio = Open Sans instalada no sistema) |
| `PASTA_SAIDA`                     | Pasta de destino dos PDFs                      |
