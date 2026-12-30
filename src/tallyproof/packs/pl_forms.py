"""Sums printed on the Polish income statement layouts (rows ``rzis.<letter>``).

Generated once from the formulas printed in the sources listed in the pack.
"""

from __future__ import annotations

from ..model import Relation

LARGE_BY_NATURE = (
    Relation(
        total="rzis.C", plus=("rzis.A",), minus=("rzis.B",), label="Zysk (strata) ze sprzedaży"
    ),
    Relation(
        total="rzis.F",
        plus=("rzis.C", "rzis.D"),
        minus=("rzis.E",),
        label="Zysk (strata) z działalności operacyjnej",
    ),
    Relation(
        total="rzis.I", plus=("rzis.F", "rzis.G"), minus=("rzis.H",), label="Zysk (strata) brutto"
    ),
    Relation(
        total="rzis.L", plus=("rzis.I",), minus=("rzis.J", "rzis.K"), label="Zysk (strata) netto"
    ),
)

LARGE_BY_FUNCTION = (
    Relation(
        total="rzis.C",
        plus=("rzis.A",),
        minus=("rzis.B",),
        label="Zysk (strata) brutto ze sprzedaży",
    ),
    Relation(
        total="rzis.F",
        plus=("rzis.C",),
        minus=("rzis.D", "rzis.E"),
        label="Zysk (strata) ze sprzedaży",
    ),
    Relation(
        total="rzis.I",
        plus=("rzis.F", "rzis.G"),
        minus=("rzis.H",),
        label="Zysk (strata) z działalności operacyjnej",
    ),
    Relation(
        total="rzis.L", plus=("rzis.I", "rzis.J"), minus=("rzis.K",), label="Zysk (strata) brutto"
    ),
    Relation(
        total="rzis.O", plus=("rzis.L",), minus=("rzis.M", "rzis.N"), label="Zysk (strata) netto"
    ),
)

MICRO_INCOME = (
    Relation(
        total="rzis.F",
        plus=("rzis.A", "rzis.C"),
        minus=("rzis.B", "rzis.D", "rzis.E"),
        label="Zysk/strata netto",
    ),
)

SMALL_BY_NATURE = (
    Relation(
        total="rzis.C", plus=("rzis.A",), minus=("rzis.B",), label="Zysk (strata) ze sprzedaży"
    ),
    Relation(
        total="rzis.H",
        plus=("rzis.C", "rzis.D", "rzis.F"),
        minus=("rzis.E", "rzis.G"),
        label="Zysk (strata) brutto",
    ),
    Relation(total="rzis.J", plus=("rzis.H",), minus=("rzis.I",), label="Zysk (strata) netto"),
)

SMALL_BY_FUNCTION = (
    Relation(
        total="rzis.E",
        plus=("rzis.A",),
        minus=("rzis.B", "rzis.C", "rzis.D"),
        label="Zysk (strata) ze sprzedaży",
    ),
    Relation(
        total="rzis.J",
        plus=("rzis.E", "rzis.F", "rzis.H"),
        minus=("rzis.G", "rzis.I"),
        label="Zysk (strata) brutto",
    ),
    Relation(total="rzis.L", plus=("rzis.J",), minus=("rzis.K",), label="Zysk (strata) netto"),
)
