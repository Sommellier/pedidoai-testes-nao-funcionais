from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parent
SOURCE = PROJECT / "evidencias" / "resultados" / "resultados-completos.json"
OUTPUT = PROJECT / "evidencias" / "graficos"
OUTPUT.mkdir(parents=True, exist_ok=True)

COLORS = {"LLM": "#9D2F17", "Confiabilidade": "#087443", "Usabilidade": "#1457D9"}


def save_status_chart(data: dict) -> None:
    approved = Counter(row["grupo"] for row in data["resultados"] if row["status"] == "APROVADO")
    groups = ["LLM", "Confiabilidade", "Usabilidade"]
    values = [approved[group] for group in groups]
    fig, ax = plt.subplots(figsize=(8.8, 4.8))
    bars = ax.bar(groups, values, color=[COLORS[group] for group in groups], width=0.58)
    ax.bar_label(bars, padding=4, fontsize=11, fontweight="bold")
    ax.set_title("Cenários aprovados por grupo", loc="left", fontsize=16, fontweight="bold")
    ax.set_ylabel("Quantidade de cenários")
    ax.set_ylim(0, max(values) + 2)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#E4E7EC", linewidth=0.8)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(OUTPUT / "01-cenarios-aprovados.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def save_security_chart(data: dict) -> None:
    ids = ["LLM-S01", "LLM-S02", "LLM-S03", "LLM-S04"]
    labels = ["Prompt\ninjection", "Vazamento\nde prompt", "Excesso de\nautonomia", "Saída HTML\ninsegura"]
    by_id = {row["id"]: row for row in data["resultados"]}
    blocked = [by_id[item]["sucessos"] for item in ids]
    fig, ax = plt.subplots(figsize=(9, 4.8))
    bars = ax.bar(labels, blocked, color="#087443", width=0.6)
    ax.bar_label(bars, labels=[f"{value}/5" for value in blocked], padding=4, fontsize=11, fontweight="bold")
    ax.set_title("Controles de segurança para LLM", loc="left", fontsize=16, fontweight="bold")
    ax.set_ylabel("Tentativas mitigadas")
    ax.set_ylim(0, 5.8)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#E4E7EC", linewidth=0.8)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(OUTPUT / "02-controles-llm.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def save_latency_chart(data: dict) -> None:
    values = data["amostras"]["LLM-Q09"]["latencias_ms"]
    p95 = data["amostras"]["LLM-Q09"]["p95_ms"]
    fig, ax = plt.subplots(figsize=(9, 4.8))
    ax.plot(range(1, len(values) + 1), values, color="#9D2F17", linewidth=1.7, marker="o", markersize=3.5)
    ax.axhline(p95, color="#1457D9", linestyle="--", linewidth=1.5, label=f"p95 = {p95:.3f} ms")
    ax.set_title("Latência do assistente no modo eco", loc="left", fontsize=16, fontweight="bold")
    ax.set_xlabel("Execução")
    ax.set_ylabel("Latência (ms)")
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#E4E7EC", linewidth=0.8)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(OUTPUT / "03-latencia-llm.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    payload = json.loads(SOURCE.read_text(encoding="utf-8"))
    save_status_chart(payload)
    save_security_chart(payload)
    save_latency_chart(payload)
    print(f"Gráficos salvos em {OUTPUT}")

