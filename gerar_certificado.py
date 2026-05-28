#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gerador de certificados de conclusão de curso (PDF).

Uso:
    python gerar_certificado.py "Nome Completo da Pessoa"

O certificado é um template HTML+CSS convertido para PDF com o WeasyPrint.
As cores definidas no .env (ao lado deste script) são injetadas como
variáveis CSS. Caminhos relativos resolvem a partir do diretório de execução,
então rode o comando de dentro desta pasta.
"""

import os
import re
import sys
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

    CAMINHO_LOGO = "assets/logo.png"
    NOME_INSTITUICAO = "PlaforEDU"

    NOME_CURSO = "Desenvolvimento Web Full Stack"
    CARGA_HORARIA = "40 horas"
    MENSAGEM = ("concluiu com êxito o curso {curso}, com carga horária de "
                "{carga}, demonstrando dedicação e excelente aproveitamento.")
    TITULO = "CERTIFICADO DE CONCLUSÃO"
    PRE_NOME = "Certificamos que"

    ASSINATURA_NOME = "Ana Beatriz Costa"
    ASSINATURA_CARGO = "Coordenadora de Ensino"

    COR_PRIMARIA = "#1351B4"    # blue-warm-vivid-70 (govbr)
    COR_SECUNDARIA = "#FFCD07"  # amarelo de destaque (govbr)
    COR_TEXTO = "#333333"
    COR_FUNDO = "#FFFFFF"

    CAMINHO_FONTE = ""  # .ttf opcional para o nome; vazio usa a fonte padrão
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


def data_uri(caminho):
    """Codifica um arquivo como data: URI base64 para embutir no HTML."""
    mime, _ = mimetypes.guess_type(caminho)
    mime = mime or "application/octet-stream"
    with open(caminho, "rb") as arquivo:
        dados = base64.b64encode(arquivo.read()).decode("ascii")
    return f"data:{mime};base64,{dados}"


def bloco_fonte_nome(cfg):
    """Devolve (@font-face, família) para o nome. Sem fonte configurada, usa a padrão."""
    if cfg.CAMINHO_FONTE and os.path.exists(cfg.CAMINHO_FONTE):
        try:
            face = ("@font-face { font-family: 'FonteNome'; "
                    f"src: url('{data_uri(cfg.CAMINHO_FONTE)}'); }}")
            return face, "'FonteNome', serif"
        except Exception as erro:  # noqa: BLE001
            print(f"[aviso] Não foi possível carregar a fonte '{cfg.CAMINHO_FONTE}': {erro}")
    return "", "'Helvetica Neue', Helvetica, Arial, sans-serif"


def montar_html(nome_pessoa, cfg):
    """Monta o HTML completo do certificado a partir da configuração."""
    font_face, familia_nome = bloco_fonte_nome(cfg)

    if cfg.CAMINHO_LOGO and os.path.exists(cfg.CAMINHO_LOGO):
        topo_html = (f'<img class="logo" src="{data_uri(cfg.CAMINHO_LOGO)}" '
                     f'alt="{html.escape(cfg.NOME_INSTITUICAO)}">')
    else:
        topo_html = f'<div class="instituicao">{html.escape(cfg.NOME_INSTITUICAO.upper())}</div>'

    mensagem = cfg.MENSAGEM.format(
        nome=html.escape(nome_pessoa),
        curso=html.escape(cfg.NOME_CURSO),
        carga=html.escape(cfg.CARGA_HORARIA),
        instituicao=html.escape(cfg.NOME_INSTITUICAO),
    )

    return f"""<!DOCTYPE html>
<html lang="pt-br">
<head>
<meta charset="utf-8">
<style>
  @page {{ size: A4 landscape; margin: 0; }}
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}

  :root {{
    --cor-primaria: {cfg.COR_PRIMARIA};
    --cor-secundaria: {cfg.COR_SECUNDARIA};
    --cor-texto: {cfg.COR_TEXTO};
    --cor-fundo: {cfg.COR_FUNDO};
    --cor-suave: #6B7280;
  }}

  {font_face}

  html, body {{ width: 297mm; height: 210mm; }}
  body {{
    background: var(--cor-fundo);
    color: var(--cor-texto);
    font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
    position: relative;
    overflow: hidden;
  }}

  /* Acentos geométricos diagonais nos cantos (azul + sliver amarelo) */
  .canto {{ position: absolute; width: 62mm; height: 62mm; transform: rotate(45deg); }}
  .canto-azul {{ background: var(--cor-primaria); }}
  .canto-amarelo {{ background: var(--cor-secundaria); }}
  .tl-amarelo {{ top: -34mm; left: -17mm; }}
  .tl-azul {{ top: -40mm; left: -23mm; }}
  .br-amarelo {{ bottom: -34mm; right: -17mm; }}
  .br-azul {{ bottom: -40mm; right: -23mm; }}

  .conteudo {{
    position: absolute;
    top: 8mm; bottom: 44mm; left: 11mm; right: 11mm;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-align: center;
    padding: 0 32mm;
  }}

  .logo {{ height: 15mm; margin-bottom: 9mm; }}
  .instituicao {{
    color: var(--cor-primaria);
    font-size: 16pt; font-weight: bold; letter-spacing: 2px;
    margin-bottom: 9mm;
  }}

  .titulo {{
    color: var(--cor-primaria);
    font-size: 20pt; font-weight: bold; letter-spacing: 8px;
  }}
  .titulo-linha {{ width: 26mm; height: 1.4mm; background: var(--cor-secundaria); margin: 4mm 0 10mm; border-radius: 2mm; }}

  .pre-nome {{ font-size: 11pt; color: var(--cor-suave); letter-spacing: 1px; margin-bottom: 4mm; }}
  .nome {{
    color: var(--cor-primaria);
    font-family: {familia_nome};
    font-size: 42pt; font-weight: bold; line-height: 1.1;
    padding: 0 6mm;
  }}
  .nome-linha {{ width: 64mm; height: 0.4mm; background: #E5E7EB; margin: 6mm 0 8mm; }}

  .mensagem {{ font-size: 12pt; line-height: 1.7; max-width: 198mm; }}
  .carga {{
    display: inline-block;
    background: var(--cor-primaria); color: #fff;
    font-weight: bold; font-size: 9.5pt; letter-spacing: 1px;
    padding: 2.6mm 9mm; border-radius: 14mm;
    margin-top: 9mm;
  }}

  .rodape {{
    position: absolute;
    left: 11mm; right: 11mm; bottom: 17mm;
    display: flex;
    justify-content: space-between;
    padding: 0 24mm;
  }}
  .assinatura, .data-emissao {{ width: 34%; }}
  .linha {{ border-top: 0.4mm solid #9CA3AF; padding-top: 2.5mm; }}
  .linha .destaque {{ font-weight: bold; font-size: 10.5pt; color: var(--cor-texto); }}
  .linha .legenda {{ font-size: 9pt; color: var(--cor-suave); }}
</style>
</head>
<body>
  <div class="canto canto-amarelo tl-amarelo"></div>
  <div class="canto canto-azul tl-azul"></div>
  <div class="canto canto-amarelo br-amarelo"></div>
  <div class="canto canto-azul br-azul"></div>

  <div class="conteudo">
    {topo_html}

    <div class="titulo">{html.escape(cfg.TITULO.upper())}</div>
    <div class="titulo-linha"></div>

    <div class="pre-nome">{html.escape(cfg.PRE_NOME)}</div>
    <div class="nome">{html.escape(nome_pessoa)}</div>
    <div class="nome-linha"></div>

    <div class="mensagem">{mensagem}</div>
    <div class="carga">CARGA HORÁRIA: {html.escape(cfg.CARGA_HORARIA.upper())}</div>
  </div>

  <div class="rodape">
    <div class="assinatura">
      <div class="linha">
        <div class="destaque">{html.escape(cfg.ASSINATURA_NOME)}</div>
        <div class="legenda">{html.escape(cfg.ASSINATURA_CARGO)}</div>
      </div>
    </div>
    <div class="data-emissao">
      <div class="linha">
        <div class="destaque">{html.escape(data_extenso())}</div>
        <div class="legenda">Data de emissão</div>
      </div>
    </div>
  </div>
</body>
</html>"""


def gerar_certificado(nome_pessoa, cfg):
    os.makedirs(cfg.PASTA_SAIDA, exist_ok=True)
    saida = os.path.join(cfg.PASTA_SAIDA, f"certificado_{slug(nome_pessoa)}.pdf")
    HTML(string=montar_html(nome_pessoa, cfg)).write_pdf(saida)
    return saida


def main():
    if len(sys.argv) < 2 or not sys.argv[1].strip():
        print('Uso: python gerar_certificado.py "Nome Completo da Pessoa"')
        sys.exit(1)

    nome_pessoa = " ".join(sys.argv[1:]).strip()
    cfg = Config(carregar_env(".env"))
    saida = gerar_certificado(nome_pessoa, cfg)
    print(f"✓ Certificado gerado: {saida}")


if __name__ == "__main__":
    main()
