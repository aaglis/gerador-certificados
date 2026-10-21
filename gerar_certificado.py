#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gerador de certificados de conclusão de curso (PDF).

Uso:
    python gerar_certificado.py "Nome Completo da Pessoa"
    python gerar_certificado.py --planilha modelo_planilha.csv

O certificado é um template HTML+CSS convertido para PDF com o WeasyPrint.
As cores e logos definidos no .env (ao lado deste script) são injetados no
template. Caminhos relativos resolvem a partir do diretório de execução,
então rode o comando de dentro desta pasta.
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
    """Lê um .env simples (KEY=VALUE) e devolve um dicionário."""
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

    # Logo do cabeçalho (ProGestores · Diálogos em Rede). Vazio = mostra o
    # nome da instituição em texto.
    CAMINHO_LOGO = "assets/progestores/logo-progestores-dialogos.svg"
    NOME_INSTITUICAO = "ProGestores"

    NOME_CURSO = "Liderança Feminina na Gestão Pública"
    CARGA_HORARIA = "2 horas"
    MENSAGEM = ("Certificamos que {nome} participou do webinário “{curso}”, "
                "integrante da iniciativa ProGestores – Diálogos em Rede, "
                "realizado em 26 de agosto de 2026, com carga horária de {carga}.")
    # Linha de local e data abaixo do texto. Aceita {data} (data de execução).
    LOCAL_DATA = "Brasília, 01 de setembro de 2026."
    TITULO = "CERTIFICADO"

    ASSINATURA_NOME = "Marcelo Bregagnoli"
    ASSINATURA_CARGO = "Secretário de Educação Profissional e Tecnológica"
    # Rubrica (assinatura digitalizada) impressa sobre a linha de assinatura.
    # Vazio = apenas a linha, para assinar à mão.
    CAMINHO_ASSINATURA = "assets/progestores/assinatura-marcelo.png"

    # Logos do rodapé (lista separada por vírgula), alinhadas à direita. Cada
    # item aceita uma altura própria no formato "caminho|altura"; o item
    # "divisor" insere a linha vertical entre duas logos.
    LOGOS_RODAPE = ("assets/progestores/logo-progestores.svg|8.09mm,assets/progestores/logo-plafor.png|9.22mm,"
                    "divisor,assets/progestores/logo-mec.svg|9.51mm")

    COR_FUNDO = "#20B176"      # verde da página
    COR_CARTAO = "#F5F5F5"     # cartão central
    COR_DESTAQUE = "#2166B1"   # azul do bloco do canto
    COR_MOLDURA = "#2E6699"    # linha da moldura do canto superior esquerdo
    COR_TITULO = "#336699"
    COR_TEXTO = "#000000"
    COR_ASSINATURA = "#404040"  # nome e cargo de quem assina

    # Textura do cartão (PNG da página inteira). Vazio = cartão liso.
    CAMINHO_TEXTURA = ""

    # Fontes (.ttf/.otf). Vazio = fonte do sistema.
    CAMINHO_FONTE = "assets/progestores/fonts/Raleway-Regular.ttf"  # título
    CAMINHO_FONTE_TEXTO = "assets/progestores/fonts/Aptos.ttf"      # corpo
    CAMINHO_FONTE_TEXTO_NEGRITO = "assets/progestores/fonts/Aptos-Bold.ttf"
    CAMINHO_FONTE_ASSINATURA = "assets/progestores/fonts/Raleway-Regular.ttf"
    PASTA_SAIDA = "saida"

    def __init__(self, env):
        for chave, valor in env.items():
            if hasattr(self, chave) and valor != "":
                setattr(self, chave, valor)


def data_extenso(hoje=None):
    """Data por extenso, ex.: '01 de setembro de 2026'."""
    hoje = hoje or date.today()
    return f"{hoje.day:02d} de {MESES_PT[hoje.month - 1]} de {hoje.year}"


def slug(texto):
    """Normaliza um nome para uso seguro em nome de arquivo."""
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    texto = re.sub(r"[^\w\s-]", "", texto).strip().replace(" ", "_")
    return texto or "certificado"


def resolver_asset(caminho):
    """Resolve o caminho do arquivo: testa extensões alternativas (.svg/.png) e
    faz correspondência sem diferenciar maiúsculas/minúsculas."""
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
    """Codifica um arquivo como data: URI base64 para embutir no HTML."""
    mime, _ = mimetypes.guess_type(caminho)
    mime = mime or "application/octet-stream"
    with open(caminho, "rb") as arquivo:
        dados = base64.b64encode(arquivo.read()).decode("ascii")
    return f"data:{mime};base64,{dados}"


def img_tag(caminho, classe, estilo=""):
    """<img> com a imagem embutida, ou string vazia se o arquivo não existir."""
    caminho = resolver_asset(caminho)
    if not caminho or not os.path.exists(caminho):
        if caminho:
            print(f"[aviso] Logo não encontrada, ignorando: {caminho}")
        return ""
    estilo_attr = f' style="{estilo}"' if estilo else ""
    return f'<img class="{classe}" src="{data_uri(caminho)}" alt=""{estilo_attr}>'


def font_face(familia, caminho, peso=400):
    """@font-face com a fonte embutida, ou string vazia se o arquivo não existir."""
    if not caminho:
        return ""
    if not os.path.exists(caminho):
        print(f"[aviso] Fonte não encontrada, usando a do sistema: {caminho}")
        return ""
    return (f"@font-face {{ font-family: '{familia}'; font-weight: {peso}; "
            f"src: url('{data_uri(caminho)}'); }}")


def montar_html(nome_pessoa, cfg):
    """Monta o HTML completo do certificado a partir da configuração."""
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

    # A rubrica é posicionada sobre a linha; sem ela, fica só a linha.
    rubrica_html = img_tag(cfg.CAMINHO_ASSINATURA, "rubrica") if cfg.CAMINHO_ASSINATURA else ""

    # Cada entrada do rodapé pode trazer uma altura própria: "caminho|altura".
    # "divisor" insere a linha vertical na posição em que aparece.
    itens = []
    for entrada in cfg.LOGOS_RODAPE.split(","):
        entrada = entrada.strip()
        if not entrada:
            continue
        if entrada.lower() == "divisor":
            itens.append('<span class="divisor"></span>')
            continue
        caminho, _, altura = entrada.partition("|")
        estilo = f"height: {altura.strip()};" if altura.strip() else ""
        tag = img_tag(caminho.strip(), "logo-rodape", estilo)
        if tag:
            itens.append(tag)
    rodape_logos = "".join(itens)

    # Textura opcional do cartão: PNG da página inteira, posicionado de modo
    # que o recorte visível no cartão coincida com a página.
    tex_path = resolver_asset(cfg.CAMINHO_TEXTURA)
    if tex_path and os.path.exists(tex_path):
        textura_css = (f"background-image: url('{data_uri(tex_path)}'); "
                       "background-size: 297mm 210mm; "
                       "background-position: -20.63mm -20.37mm; "
                       "background-repeat: no-repeat;")
    else:
        textura_css = ""

    # Medidas em mm extraídas do certificado de referência (A4 paisagem).
    return f"""<!DOCTYPE html>
<html lang="pt-br">
<head>
<meta charset="utf-8">
<style>
  @page {{ size: A4 landscape; margin: 0; }}
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}

  :root {{
    --fundo: {cfg.COR_FUNDO};
    --cartao: {cfg.COR_CARTAO};
    --destaque: {cfg.COR_DESTAQUE};
    --moldura: {cfg.COR_MOLDURA};
    --titulo: {cfg.COR_TITULO};
    --texto: {cfg.COR_TEXTO};
    --assinatura: {cfg.COR_ASSINATURA};
  }}

  {fontes}

  html, body {{ width: 297mm; height: 210mm; }}
  body {{
    background: var(--fundo);
    color: var(--texto);
    font-family: 'FonteTexto', 'Helvetica Neue', Helvetica, Arial, sans-serif;
    position: relative;
    overflow: hidden;
  }}

  /* Bloco azul no canto inferior direito, atrás do cartão */
  .bloco-canto {{
    position: absolute; right: 0; bottom: 0;
    width: 151.09mm; height: 40.59mm;
    background: var(--destaque);
  }}

  .cartao {{
    position: absolute;
    top: 20.37mm; left: 20.63mm; right: 19.37mm; bottom: 20.47mm;
    background-color: var(--cartao);
    {textura_css}
    border-radius: 7.05mm;
  }}

  /* Moldura decorativa do canto superior esquerdo, por cima do cartão */
  .moldura {{
    position: absolute; top: 0; left: 0;
    width: 58.4mm; height: 41.11mm;
    border-right: 0.7mm solid var(--moldura);
    border-bottom: 0.7mm solid var(--moldura);
    border-bottom-right-radius: 8.12mm;
  }}

  .topo {{
    position: absolute; top: 27.35mm; left: 0; right: 0;
    text-align: center;
  }}
  .logo-topo {{ height: 19.74mm; }}
  .instituicao {{
    color: var(--titulo);
    font-family: 'FonteTitulo', sans-serif;
    font-size: 40pt;
  }}

  /* padding-left compensa o espaçamento após a última letra */
  .titulo {{
    position: absolute; top: 64.35mm; left: 0.43mm; right: -0.43mm;
    color: var(--titulo);
    font-family: 'FonteTitulo', 'Helvetica Neue', Helvetica, Arial, sans-serif;
    font-size: 11.754mm; line-height: 1; font-weight: 400;
    letter-spacing: 4.40mm; padding-left: 4.40mm;
    text-align: center;
  }}

  .corpo {{
    position: absolute; top: 88.08mm; left: 0; right: 0;
    width: 206mm; margin: 0 auto;
    text-align: center;
    font-size: 14pt; line-height: 7.05mm;
  }}
  .corpo strong {{ font-weight: 700; }}
  .local-data {{ margin-top: 2.76mm; padding-left: 2mm; }}

  /* Na referência, o bloco da assinatura fica 3 mm à direita do centro */
  .assinatura {{
    position: absolute; top: 149.98mm; left: 3.09mm; right: -3.09mm;
    text-align: center;
    font-family: 'FonteAssinatura', 'Helvetica Neue', Helvetica, Arial, sans-serif;
    color: var(--assinatura);
  }}
  .rubrica {{
    position: absolute; left: 0; right: 0; top: -19.74mm;
    height: 32.23mm; margin: 0 auto;
  }}
  .assinatura .linha {{ width: 51.07mm; margin: 0 auto; border-top: 0.25mm solid #D6D6D6; }}
  .assinatura .nome {{ font-size: 3.52mm; line-height: 1.2; padding-left: 1.2mm; margin-top: 1.4mm; }}
  .assinatura .cargo {{ font-size: 2.65mm; line-height: 1.2; padding-left: 1.2mm; }}

  .rodape {{
    position: absolute; right: 26.65mm; bottom: 27.21mm;
    display: flex; align-items: flex-end;
  }}
  .rodape > * {{ margin-left: 8.06mm; }}
  .rodape > :first-child {{ margin-left: 0; }}
  .rodape > .divisor {{ margin-left: 8.35mm; }}
  .divisor {{ display: block; width: 0.3mm; height: 8.9mm; margin-bottom: 0.3mm; background: #9A9A9A; }}
</style>
</head>
<body>
  <div class="bloco-canto"></div>
  <div class="cartao"></div>
  <div class="moldura"></div>

  <div class="topo">{topo_html}</div>
  <div class="titulo">{html.escape(cfg.TITULO.upper())}</div>
  <div class="corpo">
    <p class="mensagem">{mensagem}</p>
    <p class="local-data">{local_data}</p>
  </div>

  <div class="assinatura">
    <div class="linha"></div>
    <div class="nome">{html.escape(cfg.ASSINATURA_NOME)}</div>
    <div class="cargo">{html.escape(cfg.ASSINATURA_CARGO)}</div>
    {rubrica_html}
  </div>

  <div class="rodape">{rodape_logos}</div>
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
