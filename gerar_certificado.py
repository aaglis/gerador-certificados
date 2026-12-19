#!/usr/bin/env python3
"""
Gerador de certificados em PDF (template HTML+CSS convertido pelo WeasyPrint).

Uso:
    python gerar_certificado.py "Nome Completo da Pessoa"
    python gerar_certificado.py --planilha modelo_planilha.csv

Caminhos relativos resolvem a partir do diretório de execução: rode o comando
de dentro desta pasta.
"""

import os
import re
import sys
import csv
import base64
import html
import mimetypes
import unicodedata
from datetime import date

from weasyprint import HTML

MESES_PT = [
    "janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
]


def carregar_env(caminho):
    valores = {}
    if not os.path.exists(caminho):
        return valores
    with open(caminho, encoding="utf-8") as arquivo:
        for linha in arquivo:
            linha = linha.strip()
            if not linha or linha.startswith("#") or "=" not in linha:
                continue
            chave, valor = linha.split("=", 1)
            valores[chave.strip()] = valor.strip().strip('"').strip("'")
    return valores


class Config:
    """Valores padrão do certificado, sobrescritos pelo .env."""

    CAMINHO_LOGO = "assets/progestores/logo-topo-progestores-dialogos.png"
    NOME_INSTITUICAO = "ProGestores"

    NOME_CURSO = "Liderança Feminina na Gestão Pública"
    CARGA_HORARIA = "2 horas"
    MENSAGEM = ("Certificamos que {nome} participou do webinário “{curso}”, "
                "integrante da iniciativa ProGestores – Diálogos em Rede, "
                "realizado em 26 de agosto de 2026, com carga horária de {carga}.")
    LOCAL_DATA = "Brasília, 01 de setembro de 2026."
    TITULO = "CERTIFICADO"

    ASSINATURA_NOME = "Marcelo Bregagnoli"
    ASSINATURA_CARGO = "Secretário de Educação Profissional e Tecnológica"
    CAMINHO_ASSINATURA = ""

    # "caminho|x|y|altura[|largura]" em pt, com origem no canto superior
    # esquerdo da página; "divisor|x|y|altura" desenha a linha vertical.
    LOGOS_RODAPE = ("assets/progestores/logo-rodape-progestores.png|439.86|566.68|27.64|186.34,"
                    "assets/progestores/logo-plafor.png|660.71|561.72|37.52|142.44,"
                    "divisor|837.92|559.68|42.85,"
                    "assets/progestores/logo-rodape-mec-governo.png|844.99|538.47|69.78|276.19")

    COR_FUNDO = "#21B079"
    COR_CARTAO = "#FFFFFF"
    COR_DESTAQUE = "#2266AE"   # bloco do canto inferior direito
    COR_MOLDURA = "#2266AE"
    COR_TITULO = "#2266AE"
    COR_TEXTO = "#000000"
    COR_ASSINATURA = "#000000"
    COR_DIVISOR = "#000000"

    CAMINHO_TEXTURA = ""

    CAMINHO_FONTE = "assets/progestores/fonts/Raleway-Light.ttf"
    CAMINHO_FONTE_TEXTO = "assets/progestores/fonts/OpenSauceOne-Regular.ttf"
    CAMINHO_FONTE_TEXTO_NEGRITO = "assets/progestores/fonts/OpenSauceOne-Bold.ttf"
    CAMINHO_FONTE_ASSINATURA = "assets/progestores/fonts/Raleway-Medium.ttf"
    PASTA_SAIDA = "saida"

    def __init__(self, env):
        for chave, valor in env.items():
            if hasattr(self, chave) and valor != "":
                setattr(self, chave, valor)


def data_extenso(hoje=None):
    hoje = hoje or date.today()
    return f"{hoje.day:02d} de {MESES_PT[hoje.month - 1]} de {hoje.year}"


def slug(texto):
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    texto = re.sub(r"[^\w\s-]", "", texto).strip().replace(" ", "_")
    return texto or "certificado"


def resolver_asset(caminho):
    """Se o arquivo não existir, procura na mesma pasta o mesmo nome com outra
    extensão (.svg/.png/.jpg) ou outra caixa de letras."""
    if not caminho or os.path.exists(caminho):
        return caminho
    pasta = os.path.dirname(caminho) or "."
    raiz, ext = os.path.splitext(os.path.basename(caminho))
    if not os.path.isdir(pasta):
        return caminho
    candidatos = {raiz.lower() + e for e in (ext.lower(), ".svg", ".png", ".jpg", ".jpeg")}
    for nome in os.listdir(pasta):
        if nome.lower() in candidatos:
            return os.path.join(pasta, nome)
    return caminho


def data_uri(caminho):
    mime, _ = mimetypes.guess_type(caminho)
    mime = mime or "application/octet-stream"
    with open(caminho, "rb") as arquivo:
        dados = base64.b64encode(arquivo.read()).decode("ascii")
    return f"data:{mime};base64,{dados}"


def img_tag(caminho, classe, estilo=""):
    caminho = resolver_asset(caminho)
    if not caminho or not os.path.exists(caminho):
        if caminho:
            print(f"[aviso] Logo não encontrada, ignorando: {caminho}")
        return ""
    estilo_attr = f' style="{estilo}"' if estilo else ""
    return f'<img class="{classe}" src="{data_uri(caminho)}" alt=""{estilo_attr}>'


def font_face(familia, caminho, peso=400):
    if not caminho:
        return ""
    if not os.path.exists(caminho):
        print(f"[aviso] Fonte não encontrada, usando a do sistema: {caminho}")
        return ""
    return (f"@font-face {{ font-family: '{familia}'; font-weight: {peso}; "
            f"src: url('{data_uri(caminho)}'); }}")


def montar_html(nome_pessoa, cfg):
    fontes = "\n  ".join(filter(None, [
        font_face("FonteTitulo", cfg.CAMINHO_FONTE),
        font_face("FonteTexto", cfg.CAMINHO_FONTE_TEXTO),
        font_face("FonteTexto", cfg.CAMINHO_FONTE_TEXTO_NEGRITO, 700),
        font_face("FonteAssinatura", cfg.CAMINHO_FONTE_ASSINATURA),
    ]))

    topo_html = img_tag(cfg.CAMINHO_LOGO, "logo-topo")
    if not topo_html:
        topo_html = f'<div class="instituicao">{html.escape(cfg.NOME_INSTITUICAO)}</div>'

    hoje = html.escape(data_extenso())
    nome_forte = f"<strong>{html.escape(nome_pessoa)}</strong>"
    mensagem = cfg.MENSAGEM.format(
        nome=nome_forte,
        curso=html.escape(cfg.NOME_CURSO),
        carga=html.escape(cfg.CARGA_HORARIA),
        instituicao=html.escape(cfg.NOME_INSTITUICAO),
        data=hoje,
    )
    local_data = html.escape(cfg.LOCAL_DATA).replace("{data}", hoje)

    rubrica_html = img_tag(cfg.CAMINHO_ASSINATURA, "rubrica") if cfg.CAMINHO_ASSINATURA else ""

    itens = []
    for entrada in cfg.LOGOS_RODAPE.split(","):
        partes = [p.strip() for p in entrada.split("|")]
        if not partes[0]:
            continue
        if len(partes) not in (4, 5):
            print(f"[aviso] Item do rodapé ignorado (use caminho|x|y|altura[|largura]): {entrada.strip()}")
            continue
        caminho, x, y, altura = partes[:4]
        estilo = f"left: {x}pt; top: {y}pt; height: {altura}pt;"
        if len(partes) == 5:
            estilo += f" width: {partes[4]}pt;"
        if caminho.lower() == "divisor":
            itens.append(f'<div class="divisor" style="{estilo}"></div>')
        else:
            itens.append(img_tag(caminho, "logo-rodape", estilo))
    rodape_logos = "".join(itens)

    tex_path = resolver_asset(cfg.CAMINHO_TEXTURA)
    if tex_path and os.path.exists(tex_path):
        textura_css = (f"background-image: url('{data_uri(tex_path)}'); "
                       "background-size: 1200pt 675pt; "
                       "background-position: -67.5pt -46.3pt; "
                       "background-repeat: no-repeat;")
    else:
        textura_css = ""

    # Medidas em pt tiradas do modelo do Canva (página 1200×675 pt, 16:9).
    return f"""<!DOCTYPE html>
<html lang="pt-br">
<head>
<meta charset="utf-8">
<style>
  @page {{ size: 1200pt 675pt; margin: 0; }}
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}

  :root {{
    --fundo: {cfg.COR_FUNDO};
    --cartao: {cfg.COR_CARTAO};
    --destaque: {cfg.COR_DESTAQUE};
    --moldura: {cfg.COR_MOLDURA};
    --titulo: {cfg.COR_TITULO};
    --texto: {cfg.COR_TEXTO};
    --assinatura: {cfg.COR_ASSINATURA};
    --divisor: {cfg.COR_DIVISOR};
  }}

  {fontes}

  html, body {{ width: 1200pt; height: 675pt; }}
  body {{
    background: var(--fundo);
    color: var(--texto);
    font-family: 'FonteTexto', 'Helvetica Neue', Helvetica, Arial, sans-serif;
    position: relative;
    overflow: hidden;
  }}

  .bloco-canto {{
    position: absolute; left: 600pt; top: 534.8pt;
    width: 600pt; height: 138.41pt;
    background: var(--destaque);
  }}

  .cartao {{
    position: absolute; left: 67.5pt; top: 46.3pt;
    width: 1065pt; height: 590.35pt;
    background-color: var(--cartao);
    {textura_css}
    border-radius: 32.25pt;
  }}

  /* No modelo o traço tem 12 pt, mas metade fica cortada pela própria forma */
  .moldura {{
    position: absolute; left: -90.55pt; top: -75.87pt;
    width: 316.1pt; height: 244.34pt;
    border: 6pt solid var(--moldura);
    border-radius: 48.75pt;
  }}

  /* Caixa fixa do logo no modelo (o Canva estica a imagem em 0,3%) */
  .logo-topo {{
    position: absolute; left: 442.55pt; top: 68.25pt;
    width: 314.89pt; height: 80.1pt; display: block;
  }}
  .instituicao {{
    position: absolute; left: 0; right: 0; top: 80pt;
    text-align: center;
    color: var(--titulo);
    font-family: 'FonteTitulo', sans-serif;
    font-size: 48pt;
  }}

  .titulo {{
    position: absolute; left: 0; right: 0; top: 170.75pt;
    text-align: center;
    color: var(--titulo);
    font-family: 'FonteTitulo', 'Helvetica Neue', Helvetica, Arial, sans-serif;
    font-size: 40.345pt; line-height: 1;
    letter-spacing: 18.4pt; padding-left: 18.4pt;
  }}

  .corpo {{
    position: absolute; left: 194.27pt; top: 254.75pt; width: 811.46pt;
    text-align: center;
    font-size: 18.835pt; line-height: 26.33pt;
    font-variant-numeric: proportional-nums;
  }}
  .corpo strong {{ font-weight: 700; }}
  .local-data {{ margin-top: 26.33pt; }}

  .assinatura {{
    position: absolute; left: 0; right: 0; top: 472.5pt;
    text-align: center;
    font-family: 'FonteAssinatura', 'Helvetica Neue', Helvetica, Arial, sans-serif;
    color: var(--assinatura);
  }}
  .assinatura .linha {{ width: 248pt; height: 1.13pt; margin: 0 auto; background: var(--assinatura); }}
  /* No modelo, nome e cargo ficam uns 4 pt à esquerda do centro da linha */
  .assinatura .nome {{ font-size: 19.6pt; line-height: 1; margin-top: 13.87pt; margin-right: 7.5pt; }}
  .assinatura .cargo {{ font-size: 10.042pt; line-height: 1; margin-top: 4.25pt; margin-right: 9.5pt; }}
  .rubrica {{
    position: absolute; left: 0; right: 0; bottom: 100%;
    height: 45pt; margin: 0 auto 1pt; display: block;
  }}

  .logo-rodape, .divisor {{ position: absolute; display: block; }}
  .divisor {{ width: 1.5pt; background: var(--divisor); }}
</style>
</head>
<body>
  <div class="bloco-canto"></div>
  <div class="cartao"></div>
  <div class="moldura"></div>

  {topo_html}
  <div class="titulo">{html.escape(cfg.TITULO.upper())}</div>
  <div class="corpo">
    <p class="mensagem">{mensagem}</p>
    <p class="local-data">{local_data}</p>
  </div>

  <div class="assinatura">
    {rubrica_html}
    <div class="linha"></div>
    <div class="nome">{html.escape(cfg.ASSINATURA_NOME)}</div>
    <div class="cargo">{html.escape(cfg.ASSINATURA_CARGO)}</div>
  </div>

  {rodape_logos}
</body>
</html>"""


def gerar_certificado(nome_pessoa, cfg):
    os.makedirs(cfg.PASTA_SAIDA, exist_ok=True)
    saida = os.path.join(cfg.PASTA_SAIDA, f"certificado_{slug(nome_pessoa)}.pdf")
    HTML(string=montar_html(nome_pessoa, cfg)).write_pdf(saida)
    return saida


def carregar_nomes_planilha(caminho):
    """Lê um CSV UTF-8 com uma coluna 'nome', sem sobrescrever PDFs repetidos."""
    with open(caminho, encoding="utf-8-sig", newline="") as arquivo:
        linhas = csv.reader(arquivo, delimiter=";")
        cabecalho = next(linhas, None)
        if cabecalho is None or [coluna.strip().casefold() for coluna in cabecalho] != ["nome"]:
            raise ValueError("A planilha deve ter apenas a coluna 'nome' na primeira linha.")

        nomes = []
        arquivos = set()
        for numero_linha, linha in enumerate(linhas, start=2):
            if not linha or (len(linha) == 1 and not linha[0].strip()):
                continue
            if len(linha) != 1 or not linha[0].strip():
                raise ValueError(f"Linha {numero_linha}: informe apenas um nome não vazio.")
            nome = linha[0].strip()
            arquivo_pdf = slug(nome)
            if arquivo_pdf in arquivos:
                raise ValueError(f"Linha {numero_linha}: nome repetido no arquivo de saída: {nome}.")
            arquivos.add(arquivo_pdf)
            nomes.append(nome)

    if not nomes:
        raise ValueError("A planilha não contém nomes para gerar certificados.")
    return nomes


def main():
    if len(sys.argv) < 2:
        print('Uso: python gerar_certificado.py "Nome Completo da Pessoa"\n'
              '   ou: python gerar_certificado.py --planilha arquivo.csv')
        sys.exit(1)

    if sys.argv[1] == "--planilha":
        if len(sys.argv) != 3:
            print("Uso: python gerar_certificado.py --planilha arquivo.csv")
            sys.exit(1)
        try:
            nomes = carregar_nomes_planilha(sys.argv[2])
        except (OSError, UnicodeError, ValueError) as erro:
            print(f"Erro na planilha: {erro}", file=sys.stderr)
            sys.exit(1)
    else:
        nome = " ".join(sys.argv[1:]).strip()
        if not nome:
            print('Uso: python gerar_certificado.py "Nome Completo da Pessoa"')
            sys.exit(1)
        nomes = [nome]

    cfg = Config(carregar_env(".env"))
    for nome in nomes:
        saida = gerar_certificado(nome, cfg)
        print(f"✓ Certificado gerado: {saida}")


if __name__ == "__main__":
    main()
