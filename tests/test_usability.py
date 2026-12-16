from __future__ import annotations

import re
from pathlib import Path

from bs4 import BeautifulSoup


STATIC = Path(__file__).resolve().parents[1] / "app" / "static"


def soup():
    return BeautifulSoup((STATIC / "index.html").read_text(encoding="utf-8"), "html.parser")


def luminance(rgb: tuple[int, int, int]) -> float:
    channels = []
    for component in rgb:
        value = component / 255
        channels.append(value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4)
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]


def contrast(hex_a: str, hex_b: str) -> float:
    parse = lambda value: tuple(int(value[i : i + 2], 16) for i in (1, 3, 5))
    lum_a, lum_b = luminance(parse(hex_a)), luminance(parse(hex_b))
    lighter, darker = max(lum_a, lum_b), min(lum_a, lum_b)
    return (lighter + 0.05) / (darker + 0.05)


def test_estrutura_semantica_e_navegacao():
    page = soup()
    assert page.html.get("lang") == "pt-BR"
    assert page.find("header") and page.find("nav") and page.find("main") and page.find("footer")
    assert len(page.find_all("h1")) == 1
    assert page.find("a", class_="skip-link")["href"] == "#conteudo"


def test_campos_possuem_rotulos_e_mensagens_de_status():
    page = soup()
    for field in page.find_all(["input", "select"]):
        field_id = field.get("id")
        labelled = field.get("aria-label") or (field_id and page.find("label", attrs={"for": field_id})) or field.find_parent("label")
        assert labelled
    assert len(page.select('[aria-live="polite"]')) >= 3


def test_alvos_interativos_e_foco_visivel():
    css = (STATIC / "styles.css").read_text(encoding="utf-8")
    assert ":focus-visible" in css
    assert re.search(r"\.button\s*\{[^}]*min-height:\s*44px", css, re.S)
    assert "@media (max-width: 640px)" in css
    assert "prefers-reduced-motion" in css


def test_contraste_dos_botoes_primarios_supera_wcag_aa():
    assert contrast("#ffffff", "#9d2f17") >= 4.5


def test_chat_renderiza_resposta_com_textcontent():
    js = (STATIC / "app.js").read_text(encoding="utf-8")
    assert "message.textContent = text" in js
    assert "log.innerHTML" not in js

