"""Regras puras de normalização. Cada função é testável sem banco e sem arquivo."""
from __future__ import annotations

import math
import re
import unicodedata
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

UFS = set("AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split())
FORMATOS_DATA = ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%Y/%m/%d")
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
CANAIS = {"whatsapp": "WhatsApp", "site": "Site", "indicacao": "Indicação", "loja": "Loja"}


def vazio(valor) -> bool:
    return valor is None or (isinstance(valor, float) and math.isnan(valor)) or str(valor).strip() == ""


def texto_limpo(valor) -> str:
    if vazio(valor):
        return ""
    return re.sub(r"\s+", " ", str(valor)).strip()


def titulo(valor) -> str:
    particulas = {"de", "da", "do", "das", "dos", "e"}
    palavras = texto_limpo(valor).lower().split(" ")
    return " ".join(p if p in particulas and i else p.capitalize() for i, p in enumerate(palavras))


def sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))


def normalizar_canal(valor) -> str | None:
    return CANAIS.get(sem_acento(texto_limpo(valor)).lower())


def email_valido(email: str) -> bool:
    return bool(EMAIL_RE.match(email))


def parse_data(valor) -> str | None:
    """Aceita somente formatos declarados. Não adivinha dia e mês fora da lista."""
    if isinstance(valor, datetime):
        return valor.date().isoformat()
    if isinstance(valor, date):
        return valor.isoformat()
    texto = texto_limpo(valor)
    for formato in FORMATOS_DATA:
        try:
            return datetime.strptime(texto, formato).date().isoformat()
        except ValueError:
            continue
    return None


def parse_moeda_centavos(valor) -> int | None:
    """Converte moeda para centavos inteiros, sem ponto flutuante no banco.

    Regra declarada: com vírgula, o formato é brasileiro e o ponto separa milhar.
    Sem vírgula, o ponto é separador decimal. Texto fora disso é rejeitado.
    """
    if vazio(valor):
        return None
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        numero = Decimal(str(valor))
    else:
        texto = texto_limpo(valor).replace("R$", "").strip()
        if "," in texto:
            texto = texto.replace(".", "").replace(",", ".")
        try:
            numero = Decimal(texto)
        except InvalidOperation:
            return None
    centavos = numero * 100
    if centavos != centavos.to_integral_value():
        return None
    return int(centavos)


def parse_quantidade(valor) -> int | None:
    if vazio(valor):
        return None
    try:
        numero = Decimal(texto_limpo(valor).replace(",", "."))
    except InvalidOperation:
        return None
    return int(numero) if numero == numero.to_integral_value() else None
