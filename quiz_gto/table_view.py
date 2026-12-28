"""
Tavolo grafico del quiz: tre posti (BTN, SB, BB) con chi ha fatto cosa.

Questo modulo non usa Streamlit: prende la situazione (stack, posizione di hero,
azione precedente) e restituisce l'HTML del tavolo. Così si prova da solo
(vedi test_table_view.py).

Hero sta sempre in basso. Gli altri due posti stanno in alto: a sinistra chi
parla dopo hero, a destra chi parla prima, come a un tavolo visto dall'alto.

Se la situazione non è a tre giocatori o l'azione precedente non si riesce a
leggere (per esempio in un CSV importato con un testo diverso), build_table()
restituisce None e l'app mostra i riquadri di testo di prima.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass

SEATS = ("BTN", "SB", "BB")          # ordine di gioco preflop a tre
BLINDS = {"SB": 0.5, "BB": 1.0}

COLOR_FOLD = "#4B5563"
COLOR_CALL = "#2F855A"
COLOR_LIMP = "#B7791F"
COLOR_RAISE = "#C53030"
COLOR_ALLIN = "#6B46C1"


@dataclass
class Seat:
    position: str
    is_hero: bool = False
    action: str | None = None     # testo dell'azione fatta, None se non ha ancora parlato
    color: str | None = None      # colore dell'azione
    folded: bool = False
    bet: float | None = 0.0       # fiches davanti al posto, in bui; None = puntata di misura ignota


@dataclass
class Table:
    stack: float
    seats: dict[str, Seat]
    pot: float | None             # None se una puntata ha misura ignota

    @property
    def hero(self) -> Seat:
        return next(s for s in self.seats.values() if s.is_hero)


def _number(text: str) -> float | None:
    m = re.search(r"(\d+(?:[.,]\d+)?)", text)
    return float(m.group(1).replace(",", ".")) if m else None


def build_table(bb_depth: float, hero_position: str, pre_action: str) -> Table | None:
    """Ricostruisce il tavolo dalla riga del database. None se non è leggibile."""
    hero = (hero_position or "").strip().upper()
    if hero not in SEATS:
        return None
    stack = float(bb_depth)
    seats = {p: Seat(p, is_hero=(p == hero), bet=min(BLINDS.get(p, 0.0), stack)) for p in SEATS}
    dead = 0.0                     # bui di chi ha foldato, già nel piatto
    to_call = 1.0                  # puntata più alta finora (il grande buio)
    unknown = False

    text = (pre_action or "").strip()
    tokens = [] if text.lower() in ("", "unopened", "-") else [t.strip() for t in text.split(",")]
    for tok in tokens:
        parts = tok.split(None, 1)
        if len(parts) != 2 or parts[0].upper() not in SEATS:
            return None
        pos, act = parts[0].upper(), parts[1].strip()
        if SEATS.index(pos) >= SEATS.index(hero):
            return None            # qualcuno che parla dopo hero non può aver già agito
        seat, low = seats[pos], act.lower()
        seat.action = act
        if "fold" in low:
            seat.folded, seat.color = True, COLOR_FOLD
            dead += seat.bet or 0.0
            seat.bet = 0.0
        elif any(k in low for k in ("all-in", "allin", "all in", "shove", "jam", "push")):
            seat.color, seat.bet = COLOR_ALLIN, stack
            to_call = max(to_call, stack)
        elif "min" in low and "raise" in low:
            seat.color, seat.bet = COLOR_RAISE, min(2 * to_call, stack)
            to_call = seat.bet
        elif any(k in low for k in ("raise", "bet", "iso", "open")):
            seat.color = COLOR_RAISE
            size = _number(act)
            if size is None:
                seat.bet, unknown = None, True
            else:
                seat.bet = min(size, stack)
                to_call = max(to_call, seat.bet)
        elif any(k in low for k in ("limp", "complete")):
            seat.color, seat.bet = COLOR_LIMP, min(to_call, stack)
        elif "call" in low:
            seat.color, seat.bet = COLOR_CALL, min(to_call, stack)
        elif "check" in low:
            seat.color = COLOR_FOLD
        else:
            return None

    pot = None if unknown else dead + sum(s.bet or 0.0 for s in seats.values())
    return Table(stack=stack, seats=seats, pot=pot)


def _fmt(x: float) -> str:
    return f"{x:g}"


def _chips(seat: Seat, where: str) -> str:
    if seat.bet is None:
        return f'<div class="tv-bet {where}"><i></i><i></i></div>'
    if seat.bet <= 0:
        return ""
    return f'<div class="tv-bet {where}"><i></i>{_fmt(seat.bet)}</div>'


def _seat(seat: Seat, where: str, stack: float) -> str:
    classes = f"tv-seat {where}" + (" hero" if seat.is_hero else "") + (" folded" if seat.folded else "")
    dealer = '<span class="tv-d">D</span>' if seat.position == "BTN" else ""
    if seat.is_hero:
        sub = f'<div class="tv-sub">tu · {_fmt(stack)} BB</div>'
    elif seat.action:
        sub = f'<div class="tv-sub" style="color:{seat.color};filter:brightness(1.5)">{html.escape(seat.action)}</div>'
    else:
        sub = '<div class="tv-sub">deve parlare</div>'
    return f'<div class="{classes}">{dealer}<div class="tv-pos">{seat.position}</div>{sub}</div>'


def html_table(table: Table) -> str:
    """HTML del tavolo, su una riga sola (st.markdown tratterebbe le righe rientrate come codice)."""
    hero = table.hero
    i = SEATS.index(hero.position)
    after = table.seats[SEATS[(i + 1) % 3]]      # parla dopo hero: in alto a sinistra
    before = table.seats[SEATS[(i + 2) % 3]]     # parla prima di hero: in alto a destra
    pot = f'<div class="tv-pot">piatto {_fmt(table.pot)}</div>' if table.pot is not None else ""
    return (
        '<div class="tv">'
        '<div class="tv-felt"></div>'
        f'{pot}'
        f'{_seat(after, "tl", table.stack)}{_chips(after, "tl")}'
        f'{_seat(before, "tr", table.stack)}{_chips(before, "tr")}'
        f'{_seat(hero, "me", table.stack)}{_chips(hero, "me")}'
        '</div>'
    )


# Stile del tavolo: usa le variabili di colore definite in app.py (--surface, --line, --accent...).
CSS = """
.tv { position: relative; height: 206px; margin: 0 2px; }
.tv-felt { position: absolute; left: 7%; right: 7%; top: 26px; bottom: 30px; border-radius: 999px;
  background: radial-gradient(ellipse at center, #1F7A4D 0%, #14532D 75%);
  border: 4px solid #3B2A1A; box-shadow: inset 0 0 18px rgba(0,0,0,.55), 0 4px 14px rgba(0,0,0,.5); }
.tv-pot { position: absolute; left: 50%; top: 43%; transform: translate(-50%, -50%);
  font-size: .8rem; color: #D1FAE5; background: rgba(0,0,0,.28); padding: 1px 10px; border-radius: 999px;
  white-space: nowrap; font-variant-numeric: tabular-nums; }
.tv-seat { position: absolute; min-width: 96px; padding: 3px 10px 4px; text-align: center;
  background: var(--surface); border: 1px solid var(--line); border-radius: 12px;
  box-shadow: 0 3px 10px rgba(0,0,0,.45); }
.tv-seat.tl { left: 0; top: 0; } .tv-seat.tr { right: 0; top: 0; }
.tv-seat.me { left: 50%; bottom: 0; transform: translateX(-50%); min-width: 124px; }
.tv-seat .tv-pos { font-size: 1.15rem; font-weight: 800; line-height: 1.15; color: var(--text); }
.tv-seat .tv-sub { font-size: .78rem; font-weight: 700; line-height: 1.2; color: var(--muted); white-space: nowrap; }
.tv-seat.hero { border: 2px solid var(--accent); }
.tv-seat.hero .tv-pos { color: var(--accent); font-size: 1.5rem; }
.tv-seat.folded { opacity: .45; }
.tv-d { position: absolute; top: -8px; right: -8px; width: 22px; height: 22px; border-radius: 50%;
  background: #F9FAFB; color: #111827; font-size: .72rem; font-weight: 800; line-height: 22px;
  box-shadow: 0 2px 6px rgba(0,0,0,.6); }
.tv-bet { position: absolute; display: flex; align-items: center; gap: 3px; font-size: .85rem; font-weight: 800;
  color: #fff; font-variant-numeric: tabular-nums; text-shadow: 0 1px 2px rgba(0,0,0,.7); }
.tv-bet i { display: inline-block; width: 14px; height: 14px; border-radius: 50%;
  background: #FACC15; border: 3px solid #B45309; box-sizing: border-box;
  box-shadow: 0 1px 3px rgba(0,0,0,.6); }
.tv-bet.tl { left: 21%; top: 64px; } .tv-bet.tr { right: 21%; top: 64px; }
.tv-bet.me { left: 50%; bottom: 68px; transform: translateX(-50%); }
"""
