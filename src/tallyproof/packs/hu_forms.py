"""Sums printed on the Hungarian statement layouts.

Generated once from the formulas printed in the sources listed in the pack.
"""

from __future__ import annotations

from ..model import Relation

BALANCE_B = (
    Relation(
        total="merleg.F",
        plus=("merleg.B", "merleg.C"),
        minus=("merleg.D", "merleg.E"),
        label="Forgóeszközök – rövid lejáratú kötelezettségek különbözete",
    ),
    Relation(
        total="merleg.G",
        plus=("merleg.A", "merleg.F"),
        minus=(),
        label="Az eszközök összértéke az egy éven belül esedékes kötelezettségek levonása után",
    ),
)

INCOME_BY_NATURE = (
    Relation(total="er.I", plus=("er.01", "er.02"), minus=(), label="Értékesítés nettó árbevétele"),
    Relation(
        total="er.II",
        plus=("er.03", "er.04"),
        minus=(),
        label="Aktivált saját teljesítmények értéke",
    ),
    Relation(
        total="er.IV",
        plus=("er.05", "er.06", "er.07", "er.08", "er.09"),
        minus=(),
        label="Anyagjellegű ráfordítások",
    ),
    Relation(
        total="er.V",
        plus=("er.10", "er.11", "er.12"),
        minus=(),
        label="Személyi jellegű ráfordítások",
    ),
    Relation(
        total="er.A",
        plus=("er.I", "er.II", "er.III"),
        minus=("er.IV", "er.V", "er.VI", "er.VII"),
        label="Üzemi (üzleti) tevékenység eredménye",
    ),
    Relation(
        total="er.VIII",
        plus=("er.13", "er.14", "er.15", "er.16", "er.17"),
        minus=(),
        label="Pénzügyi műveletek bevételei",
    ),
    Relation(
        total="er.IX",
        plus=("er.18", "er.19", "er.20", "er.21", "er.22"),
        minus=(),
        label="Pénzügyi műveletek ráfordításai",
    ),
    Relation(
        total="er.B", plus=("er.VIII",), minus=("er.IX",), label="Pénzügyi műveletek eredménye"
    ),
    Relation(total="er.C", plus=("er.A", "er.B"), minus=(), label="Adózás előtti eredmény"),
    Relation(total="er.D", plus=("er.C",), minus=("er.X",), label="Adózott eredmény"),
)

INCOME_BY_FUNCTION = (
    Relation(total="er.I", plus=("er.01", "er.02"), minus=(), label="Értékesítés nettó árbevétele"),
    Relation(
        total="er.II",
        plus=("er.03", "er.04", "er.05"),
        minus=(),
        label="Értékesítés közvetlen költségei",
    ),
    Relation(
        total="er.III", plus=("er.I",), minus=("er.II",), label="Értékesítés bruttó eredménye"
    ),
    Relation(
        total="er.IV",
        plus=("er.06", "er.07", "er.08"),
        minus=(),
        label="Értékesítés közvetett költségei",
    ),
    Relation(
        total="er.A",
        plus=("er.III", "er.V"),
        minus=("er.IV", "er.VI"),
        label="Üzemi (üzleti) tevékenység eredménye",
    ),
    Relation(
        total="er.VIII",
        plus=("er.13", "er.14", "er.15", "er.16", "er.17"),
        minus=(),
        label="Pénzügyi műveletek bevételei",
    ),
    Relation(
        total="er.IX",
        plus=("er.18", "er.19", "er.20", "er.21", "er.22"),
        minus=(),
        label="Pénzügyi műveletek ráfordításai",
    ),
    Relation(
        total="er.B", plus=("er.VIII",), minus=("er.IX",), label="Pénzügyi műveletek eredménye"
    ),
    Relation(total="er.C", plus=("er.A", "er.B"), minus=(), label="Adózás előtti eredmény"),
    Relation(total="er.D", plus=("er.C",), minus=("er.X",), label="Adózott eredmény"),
)
