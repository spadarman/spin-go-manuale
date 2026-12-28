"""Prove del tavolo grafico. Avvio: python test_table_view.py (oppure pytest)."""

from table_view import build_table, html_table


def test_btn_unopened():
    t = build_table(25, "BTN", "Unopened")
    assert t.hero.position == "BTN"
    assert t.seats["SB"].bet == 0.5 and t.seats["BB"].bet == 1
    assert t.seats["SB"].action is None and t.pot == 1.5


def test_sb_after_btn_fold():
    t = build_table(25, "SB", "BTN Fold")
    assert t.seats["BTN"].folded and t.hero.bet == 0.5 and t.pot == 1.5


def test_bb_vs_min_raise():
    t = build_table(25, "BB", "BTN Min-Raise, SB Fold")
    assert t.seats["BTN"].bet == 2 and t.seats["SB"].folded
    assert t.pot == 3.5                      # 2 + 0.5 del piccolo buio foldato + 1


def test_bb_vs_limp():
    t = build_table(25, "BB", "BTN Limp, SB Fold")
    assert t.seats["BTN"].bet == 1 and t.pot == 2.5


def test_raise_without_size_has_no_invented_numbers():
    t = build_table(25, "BB", "BTN Fold, SB Raise")
    assert t.seats["SB"].bet is None and t.pot is None
    assert "piatto" not in html_table(t)


def test_raise_with_size_and_all_in():
    assert build_table(25, "BB", "BTN Fold, SB Raise 3").pot == 4
    assert build_table(10, "BB", "BTN All-in, SB Fold").seats["BTN"].bet == 10


def test_seats_around_hero():
    h = html_table(build_table(25, "BB", "BTN Fold, SB Raise"))
    assert h.index(">BTN<") < h.index(">SB<") < h.index(">BB<")   # sinistra, destra, hero
    h = html_table(build_table(25, "SB", "BTN Fold"))
    assert h.index(">BB<") < h.index(">BTN<") < h.index(">SB<")


def test_unreadable_spots_fall_back():
    assert build_table(25, "UTG", "Unopened") is None            # non è a tre giocatori
    assert build_table(25, "BB", "qualcosa di strano") is None
    assert build_table(25, "SB", "BB Raise") is None             # il BB non parla prima dello SB


def test_text_is_escaped():
    assert "<script>" not in html_table(build_table(25, "BB", "BTN Raise <script>, SB Fold"))


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
