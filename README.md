# Gerador de Certificados

Gera certificados de conclusão em PDF a partir de um template HTML+CSS,
no padrão de cores govbr. A conversão HTML → PDF é feita pelo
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

Edite o arquivo `.env` para ajustar logo, cores, curso, carga horária,
mensagem e assinatura. Use `.env.example` como referência.

| Variável                          | Descrição                                      |
| --------------------------------- | ---------------------------------------------- |
| `CAMINHO_LOGO`                    | Caminho da logo (vazio = usa o nome da instituição) |
| `NOME_INSTITUICAO`                | Nome exibido quando não há logo                |
| `NOME_CURSO` / `CARGA_HORARIA`    | Dados do curso                                 |
| `MENSAGEM`                        | Texto do corpo (`{curso}`, `{carga}`, `{instituicao}`) |
| `TITULO` / `PRE_NOME`             | Título e texto antes do nome                   |
| `ASSINATURA_NOME` / `ASSINATURA_CARGO` | Assinatura do rodapé                      |
| `COR_PRIMARIA` / `COR_SECUNDARIA` / `COR_TEXTO` / `COR_FUNDO` | Cores (hex) injetadas no CSS |
| `CAMINHO_FONTE`                   | `.ttf` opcional para o nome (vazio = fonte padrão) |
| `PASTA_SAIDA`                     | Pasta de destino dos PDFs                      |
