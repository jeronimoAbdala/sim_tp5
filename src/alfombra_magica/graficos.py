"""Gráficos estáticos (PNG) para la documentación."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from .integracion import analitico, euler, A, B, C  # noqa: E402

AZUL = "#257de0"
NARANJA = "#f47230"
TEXTO = "#191919"
TEXTO_2 = "#666666"
GRILLA = "#e6e6e6"
SOMBRA = "#ededed"


def _estilo(ax, titulo: str, xlabel: str, ylabel: str):
    ax.set_title(titulo, loc="left", fontsize=12, color=TEXTO, pad=10)
    ax.set_xlabel(xlabel, color=TEXTO_2)
    ax.set_ylabel(ylabel, color=TEXTO_2)
    ax.tick_params(colors=TEXTO_2, labelsize=9)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#bbbbbb")
    ax.grid(True, color=GRILLA, linewidth=0.8)
    ax.set_axisbelow(True)


def grafico_integracion(destino: Path, h: float = 0.01, largo: float = 120.0):
    import math
    t_e, tabla = euler(largo, h)
    raiz = math.sqrt(4 * A * C - B * B)
    t_exacto = analitico(largo)
    ts = [k * t_exacto / 400 for k in range(401)]
    xs = [((raiz * math.tan(raiz * t / 2 + math.atan(B / raiz))) - B) / (2 * A) for t in ts]

    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
    ax.plot(ts, xs, color=AZUL, linewidth=2, label="Solución exacta")
    ax.plot([f.t_sig for f in tabla], [f.x_sig for f in tabla], color=NARANJA, linewidth=2,
            label=f"Euler (h = {h})")
    ax.axhline(largo, color=TEXTO_2, linewidth=1, linestyle="--")
    ax.text(0.01, largo + 3, "120 m (fin de la alfombra)", color=TEXTO_2, fontsize=9)
    ax.annotate(f"exacta: {t_exacto:.4f} min", (t_exacto, largo), xytext=(t_exacto - 0.33, 85),
                color=TEXTO, fontsize=9, arrowprops=dict(arrowstyle="-", color=TEXTO_2))
    ax.annotate(f"Euler: {t_e:.2f} min", (t_e, min(tabla[-1].x_sig, 180)), xytext=(t_e - 0.25, 150),
                color=TEXTO, fontsize=9, arrowprops=dict(arrowstyle="-", color=TEXTO_2))
    ax.set_ylim(0, 190)
    ax.legend(frameon=False, loc="upper left")
    _estilo(ax, "Posición X(t) de una persona en la alfombra", "t (minutos)", "X (metros)")
    fig.tight_layout()
    fig.savefig(destino)
    plt.close(fig)


def grafico_cola(destino: Path, traza, limpiezas: list[tuple[float, float]], tiempo_fin: float,
                 ventana: tuple[float, float] | None = None, titulo: str = ""):
    fig, ax = plt.subplots(figsize=(10, 4) if ventana is None else (8, 4.5), dpi=150)
    for ini, fin in limpiezas:
        ax.axvspan(ini / (60 if ventana is None else 1), fin / (60 if ventana is None else 1),
                   color=SOMBRA, zorder=0)
    esc = 60 if ventana is None else 1
    xs = [t / esc for t, _ in traza]
    ys = [q for _, q in traza]
    ax.step(xs, ys, where="post", color=AZUL, linewidth=1.6)
    if ventana is None:
        ax.set_xlim(0, tiempo_fin / 60)
        _estilo(ax, titulo or "Personas en cola durante las 40 hs (franjas grises: limpiezas)",
                "Reloj (horas)", "Personas en cola")
    else:
        ax.set_xlim(*ventana)
        _estilo(ax, titulo, "Reloj (minutos)", "Personas en cola")
    ax.set_ylim(0, max(ys) + 1)
    ax.yaxis.get_major_locator().set_params(integer=True)
    fig.tight_layout()
    fig.savefig(destino)
    plt.close(fig)


def grafico_montecarlo(destino: Path, colas: list[int], esperas: list[float]):
    from collections import Counter
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4), dpi=150, gridspec_kw={"width_ratios": [1, 2]})
    cnt = Counter(colas)
    ks = sorted(cnt)
    bars = ax1.bar([str(k) for k in ks], [cnt[k] for k in ks], color=AZUL, width=0.55)
    for b, k in zip(bars, ks):
        ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + 8, f"{cnt[k] / len(colas):.1%}",
                 ha="center", color=TEXTO, fontsize=9)
    ax1.set_ylim(0, max(cnt.values()) * 1.15)
    _estilo(ax1, "Cola máxima por réplica", "Personas", "Réplicas")
    ax1.grid(axis="x", visible=False)
    ax2.hist(esperas, bins=30, color=AZUL, edgecolor="white", linewidth=1)
    _estilo(ax2, "Espera máxima por réplica", "Minutos", "Réplicas")
    ax2.grid(axis="x", visible=False)
    fig.suptitle(f"{len(colas)} réplicas independientes de 40 hs", x=0.01, ha="left", color=TEXTO_2, fontsize=10)
    fig.tight_layout()
    fig.savefig(destino)
    plt.close(fig)
