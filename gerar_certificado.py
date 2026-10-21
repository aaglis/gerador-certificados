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

    CAMINHO_LOGO = "assets/logo-central-prodiversidade.png"
    NOME_INSTITUICAO = "PlaforEDU"

    NOME_CURSO = "Seminário de Lançamento do ProDiversidade"
    CARGA_HORARIA = "8 (oito) horas"
    MENSAGEM = ("Certifico que {nome} participou do Seminário de Lançamento do "
                "Programa de Formação Continuada para a Diversidade, Inclusão e "
                "Acessibilidade, realizado em 10 de junho de 2026, com carga "
                "horária total de {carga}.")
    # Linha opcional de local e data abaixo do texto, ex.: "Brasília, 19 de
    # outubro de 2026." Aceita {data} (data de execução). Vazio = sem a linha.
    LOCAL_DATA = ""
    TITULO = "CERTIFICADO"

    ASSINATURA_NOME = "Marcelo Bregagnoli"
    ASSINATURA_CARGO = "Secretário de Educação Profissional e Tecnológica"
    # Rubrica (assinatura digitalizada) impressa acima do nome. Vazio = apenas
    # uma linha em branco para assinar à mão.
    CAMINHO_ASSINATURA = "assets/assinatura-marcelo.png"

    # Logos do rodapé (lista separada por vírgula). Cada item aceita uma altura
    # própria no formato "caminho|altura" para equilibrar logos com margens
    # internas diferentes.
    LOGOS_RODAPE = ("assets/logo-plafor-edu-blue.png|8.5mm,assets/logo-ifce.png|28mm,"
                    "assets/mec-govbr-logo.png|16mm")

    COR_FUNDO = "#CE5F15"      # laranja da página
    COR_CARTAO = "#FFFFFF"     # cartão central
    COR_DESTAQUE = "#823808"   # marrom: título, moldura e bloco do canto
    COR_TEXTO = "#333333"

    # Textura do cartão (PNG da página inteira, alinhado ao certificado de
    # referência). Vazio = usa a textura de ondas gerada via SVG.
    CAMINHO_TEXTURA = "assets/textura-cartao.png"

    CAMINHO_FONTE = ""  # .ttf opcional para o título; vazio usa a fonte padrão
    # .ttf opcionais do corpo (regular e negrito), embutidos no PDF. Vazio =
    # Open Sans instalada no sistema.
    CAMINHO_FONTE_TEXTO = ""
    CAMINHO_FONTE_TEXTO_NEGRITO = ""
    PASTA_SAIDA = "saida"

    def __init__(self, env):
        for chave, valor in env.items():
            if hasattr(self, chave) and valor != "":
                setattr(self, chave, valor)


def data_extenso(hoje=None):
    """Data por extenso, ex.: '28 de maio de 2026'."""
    hoje = hoje or date.today()
    return f"{hoje.day} de {MESES_PT[hoje.month - 1]} de {hoje.year}"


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


def bloco_fonte_titulo(cfg):
    """Devolve (@font-face, família) para o título. Sem fonte configurada, usa a padrão."""
    if cfg.CAMINHO_FONTE and os.path.exists(cfg.CAMINHO_FONTE):
        try:
            face = ("@font-face { font-family: 'FonteTitulo'; "
                    f"src: url('{data_uri(cfg.CAMINHO_FONTE)}'); }}")
            return face, "'FonteTitulo', serif"
        except Exception as erro:  # noqa: BLE001
            print(f"[aviso] Não foi possível carregar a fonte '{cfg.CAMINHO_FONTE}': {erro}")
    return "", "'Helvetica Neue', Helvetica, Arial, sans-serif"


def bloco_fonte_texto(cfg):
    """@font-face do corpo (regular e negrito). Sem fonte configurada, usa a do sistema."""
    faces = []
    for caminho, peso in ((cfg.CAMINHO_FONTE_TEXTO, 400), (cfg.CAMINHO_FONTE_TEXTO_NEGRITO, 700)):
        if not caminho:
            continue
        if not os.path.exists(caminho):
            print(f"[aviso] Fonte não encontrada, usando a do sistema: {caminho}")
            continue
        faces.append(f"@font-face {{ font-family: 'FonteTexto'; font-weight: {peso}; "
                     f"src: url('{data_uri(caminho)}'); }}")
    return "\n  ".join(faces)


def textura_cartao(cor):
    """Padrão SVG sutil de ondas para o fundo do cartão (data URI)."""
    svg = (f"<svg xmlns='http://www.w3.org/2000/svg' width='54' height='16'>"
           f"<path d='M0 8 Q 13.5 2 27 8 T 54 8' fill='none' "
           f"stroke='{cor}' stroke-width='0.7'/></svg>")
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def montar_html(nome_pessoa, cfg, largura_texto=205, tamanho_texto=16):
    """Monta o HTML completo do certificado a partir da configuração.

    largura_texto (mm) e tamanho_texto (pt) controlam a caixa do texto do
    corpo; gerar_certificado() os ajusta quando um nome longo empurra o texto
    para cima da assinatura.
    """
    font_face, familia_titulo = bloco_fonte_titulo(cfg)
    fonte_texto = bloco_fonte_texto(cfg)

    topo_html = img_tag(cfg.CAMINHO_LOGO, "logo-topo")
    if not topo_html:
        topo_html = (f'<div class="instituicao">'
                     f'{html.escape(cfg.NOME_INSTITUICAO.upper())}</div>')

    nome_forte = f"<strong>{html.escape(nome_pessoa)}</strong>"
    mensagem = cfg.MENSAGEM.format(
        nome=nome_forte,
        curso=html.escape(cfg.NOME_CURSO),
        carga=html.escape(cfg.CARGA_HORARIA),
        instituicao=html.escape(cfg.NOME_INSTITUICAO),
        data=html.escape(data_extenso()),
    )
    local_data_html = ""
    if cfg.LOCAL_DATA:
        local_data = html.escape(cfg.LOCAL_DATA).replace("{data}", html.escape(data_extenso()))
        local_data_html = f'<div class="local-data">{local_data}</div>'

    rubrica_html = img_tag(cfg.CAMINHO_ASSINATURA, "rubrica") if cfg.CAMINHO_ASSINATURA else ""
    if rubrica_html:
        # Rubrica digitalizada presente: igual ao certificado de referência,
        # a assinatura paira sobre o nome, sem linha.
        assinatura_classe = "assinatura com-rubrica"
    else:
        # Sem rubrica: espaço em branco + linha para assinar à mão.
        rubrica_html = '<div class="espaco-rubrica"></div>'
        assinatura_classe = "assinatura sem-rubrica"

    # Cada entrada do rodapé pode trazer uma altura própria: "caminho|altura".
    itens = []
    for entrada in cfg.LOGOS_RODAPE.split(","):
        entrada = entrada.strip()
        if not entrada:
            continue
        caminho, _, altura = entrada.partition("|")
        estilo = f"height: {altura.strip()};" if altura.strip() else ""
        tag = img_tag(caminho.strip(), "logo-rodape", estilo)
        if tag:
            itens.append(tag)
    # Apenas um divisor: entre a 1ª e a 2ª logo. As demais ficam só com o
    # espaçamento das margens (igual ao certificado de referência).
    divisor = '<span class="divisor"></span>'
    if len(itens) >= 2:
        rodape_logos = itens[0] + divisor + "".join(itens[1:])
    else:
        rodape_logos = "".join(itens)

    # Textura do cartão: PNG da página inteira (igual à referência) posicionado
    # de modo que o recorte visível no cartão coincida com o do certificado de
    # exemplo. Sem o PNG, cai na textura de ondas gerada via SVG.
    tex_path = resolver_asset(cfg.CAMINHO_TEXTURA)
    if tex_path and os.path.exists(tex_path):
        textura_css = (f"background-image: url('{data_uri(tex_path)}'); "
                       "background-size: 297mm 210mm; "
                       "background-position: -20mm -20mm; "
                       "background-repeat: no-repeat;")
    else:
        textura_css = (f"background-image: url('{textura_cartao('#F3ECE4')}'); "
                       "background-repeat: repeat;")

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
    --texto: {cfg.COR_TEXTO};
    --suave: #6B6157;
  }}

  {font_face}
  {fonte_texto}

  html, body {{ width: 297mm; height: 210mm; }}
  body {{
    background: var(--fundo);
    color: var(--texto);
    font-family: 'FonteTexto', 'Open Sans', 'Helvetica Neue', Helvetica, Arial, sans-serif;
    position: relative;
    overflow: hidden;
  }}

  /* Bloco marrom no canto inferior direito, atrás do cartão */
  .bloco-canto {{
    position: absolute; right: 0; bottom: 0;
    width: 152mm; height: 41mm;
    background: var(--destaque);
    z-index: 1;
  }}

  .cartao {{
    position: absolute;
    top: 20mm; left: 20mm; right: 20mm; bottom: 20mm;
    background-color: var(--cartao);
    {textura_css}
    border-radius: 7mm;
    z-index: 2;
  }}

  /* Moldura decorativa do canto superior esquerdo, por cima do cartão */
  .moldura {{
    position: absolute; top: 0; left: 0;
    width: 57mm; height: 41mm;
    border-right: 0.6mm solid var(--destaque);
    border-bottom: 0.6mm solid var(--destaque);
    border-bottom-right-radius: 12mm;
    z-index: 3;
  }}

  .conteudo {{
    position: absolute;
    top: 33mm; left: 24mm; right: 24mm; bottom: 50mm;
    z-index: 4;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: flex-start;
    text-align: center;
  }}

  .logo-topo {{ height: 23.5mm; margin-bottom: 12.5mm; }}
  .instituicao {{
    color: var(--destaque);
    font-size: 22pt; font-weight: bold; letter-spacing: 1px;
    margin-bottom: 11mm;
  }}

  .titulo {{
    color: var(--destaque);
    font-family: {familia_titulo};
    font-style: italic; font-weight: bold;
    font-size: 30pt; letter-spacing: 20px;
    margin-bottom: 10mm;
  }}

  .mensagem {{
    font-size: {tamanho_texto}pt; line-height: 1.36;
    max-width: {largura_texto}mm; color: #1a1a1a;
  }}
  .local-data {{ font-size: {tamanho_texto}pt; line-height: 1.36; color: #1a1a1a; margin-top: 3mm; }}

  .assinatura {{
    position: absolute;
    left: 0; right: 0; bottom: 52mm;
    z-index: 4;
    text-align: center;
  }}
  .rubrica {{ display: block; height: 17mm; width: auto; margin: 0 auto 1mm; }}
  .espaco-rubrica {{ height: 15mm; }}
  .assinatura .nome {{
    font-weight: bold; font-size: 11pt; color: var(--texto);
    display: inline-block; padding: 0 14mm;
  }}
  /* Linha de assinatura só no modo manual (sem rubrica digitalizada). */
  .sem-rubrica .nome {{ border-top: 0.3mm solid #9C8E80; padding-top: 1.5mm; }}
  .assinatura .cargo {{ font-size: 9pt; color: var(--suave); margin-top: 0.5mm; }}

  .rodape {{
    position: absolute;
    left: 24mm; right: 24mm; bottom: 25mm;
    z-index: 4;
    display: flex;
    align-items: center;
    justify-content: center;
  }}
  .logo-rodape {{ height: 14mm; margin: 0 7mm; }}
  .divisor {{ width: 0.3mm; height: 12mm; background: #C9BCAE; }}
</style>
</head>
<body>
  <div class="bloco-canto"></div>
  <div class="cartao"></div>
  <div class="moldura"></div>

  <div class="conteudo">
    {topo_html}
    <div class="titulo">{html.escape(cfg.TITULO.upper())}</div>
    <div class="mensagem">{mensagem}</div>
    {local_data_html}
  </div>

  <div class="{assinatura_classe}">
    {rubrica_html}
    <div class="nome">{html.escape(cfg.ASSINATURA_NOME)}</div>
    <div class="cargo">{html.escape(cfg.ASSINATURA_CARGO)}</div>
  </div>

  <div class="rodape">{rodape_logos}</div>
</body>
</html>"""


# Tentativas (largura do texto em mm, tamanho em pt), em ordem, para nomes
# longos que fariam o texto invadir a assinatura: primeiro alarga a caixa do
# texto até a largura do layout do Figma, depois reduz a fonte aos poucos.
AJUSTES_TEXTO = [(205, 16), (220, 16), (220, 15.5), (220, 15), (220, 14.5), (220, 14)]
FOLGA_ASSINATURA_MM = 2


def _caixas(caixa):
    yield caixa
    for filha in getattr(caixa, "children", None) or []:
        yield from _caixas(filha)


def texto_invade_assinatura(documento):
    """True se o fim do texto do corpo ficar a menos de FOLGA_ASSINATURA_MM da assinatura."""
    fim_texto = topo_assinatura = None
    for caixa in _caixas(documento.pages[0]._page_box):
        elemento = getattr(caixa, "element", None)
        classes = (elemento.get("class") or "").split() if elemento is not None else []
        if "mensagem" in classes or "local-data" in classes:
            fim = caixa.border_box_y() + caixa.border_height()
            fim_texto = fim if fim_texto is None else max(fim_texto, fim)
        elif "assinatura" in classes and topo_assinatura is None:
            topo_assinatura = caixa.border_box_y()
    if fim_texto is None or topo_assinatura is None:
        return False
    return (topo_assinatura - fim_texto) * 25.4 / 96 < FOLGA_ASSINATURA_MM


def gerar_certificado(nome_pessoa, cfg):
    os.makedirs(cfg.PASTA_SAIDA, exist_ok=True)
    saida = os.path.join(cfg.PASTA_SAIDA, f"certificado_{slug(nome_pessoa)}.pdf")
    for largura, tamanho in AJUSTES_TEXTO:
        documento = HTML(string=montar_html(nome_pessoa, cfg, largura, tamanho)).render()
        if not texto_invade_assinatura(documento):
            break
    else:
        print(f"[aviso] Texto encosta na assinatura mesmo com a fonte reduzida: {nome_pessoa}")
    documento.write_pdf(saida)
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
