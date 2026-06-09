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
cd certificados
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Uso

Rode **de dentro da pasta `certificados/`** (os caminhos são relativos a ela):

```bash
python gerar_certificado.py "Nome Completo da Pessoa"
```

O PDF é salvo em `saida/certificado_<Nome>.pdf`.

## Configuração

Edite o arquivo `.env` para ajustar logos, cores, conteúdo e assinatura.
Use `.env.example` como referência.

| Variável                          | Descrição                                      |
| --------------------------------- | ---------------------------------------------- |
| `CAMINHO_LOGO`                    | Logo do cabeçalho (vazio = usa o nome da instituição) |
| `NOME_INSTITUICAO`                | Nome exibido quando não há logo                |
| `NOME_CURSO` / `CARGA_HORARIA`    | Dados do curso                                 |
| `MENSAGEM`                        | Texto do corpo (`{nome}`, `{curso}`, `{carga}`, `{instituicao}`, `{data}`; `{nome}` sai em negrito) |
| `TITULO`                          | Título em destaque                             |
| `ASSINATURA_NOME` / `ASSINATURA_CARGO` | Assinatura do rodapé                      |
| `CAMINHO_ASSINATURA`              | Rubrica digitalizada impressa acima do nome (vazio = espaço em branco + linha para assinar à mão) |
| `LOGOS_RODAPE`                    | Logos do rodapé, caminhos separados por vírgula; cada item aceita altura própria via `caminho\|altura` |
| `COR_FUNDO` / `COR_CARTAO` / `COR_DESTAQUE` / `COR_TEXTO` | Cores (hex) injetadas no CSS |
| `CAMINHO_TEXTURA`                 | PNG da textura do cartão, página inteira (vazio = textura de ondas via SVG) |
| `CAMINHO_FONTE`                   | `.ttf` opcional para o título (vazio = fonte padrão) |
| `PASTA_SAIDA`                     | Pasta de destino dos PDFs                      |
