"""Control formulas of the Ukrainian statement templates (rows ``f1.<code>``, ``f2.<code>``).

A profit row and its loss row form one relation: profit - loss = expression.

Generated once from the "Контролі" sheet of the source listed in the pack.
"""

from __future__ import annotations

from ..model import Relation

BALANCE = (
    Relation(total="f1.1000", plus=("f1.1001",), minus=("f1.1002",), label="Нематеріальні активи"),
    Relation(total="f1.1010", plus=("f1.1011",), minus=("f1.1012",), label="Основні засоби"),
    Relation(
        total="f1.1095",
        plus=(
            "f1.1000",
            "f1.1005",
            "f1.1010",
            "f1.1015",
            "f1.1020",
            "f1.1030",
            "f1.1035",
            "f1.1036",
            "f1.1040",
            "f1.1045",
            "f1.1050",
            "f1.1060",
            "f1.1065",
            "f1.1090",
        ),
        minus=(),
        label="Усього за розділом I (необоротні активи)",
    ),
    Relation(
        total="f1.1195",
        plus=(
            "f1.1100",
            "f1.1110",
            "f1.1115",
            "f1.1120",
            "f1.1125",
            "f1.1130",
            "f1.1135",
            "f1.1140",
            "f1.1145",
            "f1.1155",
            "f1.1160",
            "f1.1165",
            "f1.1170",
            "f1.1180",
            "f1.1190",
        ),
        minus=(),
        label="Усього за розділом II (оборотні активи)",
    ),
    Relation(
        total="f1.1300", plus=("f1.1095", "f1.1195", "f1.1200"), minus=(), label="Баланс (актив)"
    ),
    Relation(
        total="f1.1495",
        plus=("f1.1400", "f1.1401", "f1.1405", "f1.1410", "f1.1415", "f1.1420", "f1.1435"),
        minus=("f1.1425", "f1.1430"),
        label="Усього за розділом I (власний капітал)",
    ),
    Relation(
        total="f1.1595",
        plus=(
            "f1.1500",
            "f1.1505",
            "f1.1510",
            "f1.1515",
            "f1.1520",
            "f1.1525",
            "f1.1530",
            "f1.1535",
            "f1.1540",
            "f1.1545",
        ),
        minus=(),
        label="Усього за розділом II (довгострокові зобов'язання)",
    ),
    Relation(
        total="f1.1695",
        plus=(
            "f1.1600",
            "f1.1605",
            "f1.1610",
            "f1.1615",
            "f1.1620",
            "f1.1625",
            "f1.1630",
            "f1.1635",
            "f1.1640",
            "f1.1645",
            "f1.1650",
            "f1.1660",
            "f1.1665",
            "f1.1670",
            "f1.1690",
        ),
        minus=(),
        label="Усього за розділом III (поточні зобов'язання)",
    ),
    Relation(
        total="f1.1900",
        plus=("f1.1495", "f1.1595", "f1.1695", "f1.1700", "f1.1800"),
        minus=(),
        label="Баланс (пасив)",
    ),
    Relation(total="f1.1900", plus=("f1.1300",), minus=(), label="Баланс: пасив = актив"),
)

INCOME = (
    Relation(
        total="f2.2090",
        plus=("f2.2000", "f2.2010", "f2.2095"),
        minus=("f2.2050", "f2.2070"),
        label="Валовий: прибуток",
    ),
    Relation(
        total="f2.2190",
        plus=("f2.2090", "f2.2105", "f2.2110", "f2.2120", "f2.2195"),
        minus=("f2.2095", "f2.2130", "f2.2150", "f2.2180"),
        label="Фінансовий результат від операційної діяльності: прибуток",
    ),
    Relation(
        total="f2.2290",
        plus=("f2.2190", "f2.2200", "f2.2220", "f2.2240", "f2.2275", "f2.2295"),
        minus=("f2.2195", "f2.2250", "f2.2255", "f2.2270"),
        label="Фінансовий результат до оподаткування: прибуток",
    ),
    Relation(
        total="f2.2350",
        plus=("f2.2290", "f2.2300", "f2.2305", "f2.2355"),
        minus=("f2.2295",),
        label="Чистий фінансовий результат: прибуток",
    ),
    Relation(
        total="f2.2450",
        plus=("f2.2400", "f2.2405", "f2.2410", "f2.2415", "f2.2445"),
        minus=(),
        label="Інший сукупний дохід до оподаткування",
    ),
    Relation(
        total="f2.2460",
        plus=("f2.2450",),
        minus=("f2.2455",),
        label="Інший сукупний дохід після оподаткування",
    ),
    Relation(
        total="f2.2465", plus=("f2.2350", "f2.2460"), minus=("f2.2355",), label="Сукупний дохід"
    ),
    Relation(
        total="f2.2550",
        plus=("f2.2500", "f2.2505", "f2.2510", "f2.2515", "f2.2520"),
        minus=(),
        label="Разом (елементи операційних витрат)",
    ),
)

BALANCE_SMALL = (
    Relation(total="f1.1000", plus=("f1.1001",), minus=("f1.1002",), label="Нематеріальні активи"),
    Relation(total="f1.1010", plus=("f1.1011",), minus=("f1.1012",), label="Основні засоби"),
    Relation(
        total="f1.1095",
        plus=("f1.1000", "f1.1005", "f1.1010", "f1.1020", "f1.1030", "f1.1090"),
        minus=(),
        label="Усього за розділом I",
    ),
    Relation(
        total="f1.1195",
        plus=(
            "f1.1100",
            "f1.1110",
            "f1.1125",
            "f1.1135",
            "f1.1155",
            "f1.1160",
            "f1.1165",
            "f1.1170",
            "f1.1190",
        ),
        minus=(),
        label="Усього за розділом II",
    ),
    Relation(
        total="f1.1300", plus=("f1.1095", "f1.1195", "f1.1200"), minus=(), label="Баланс (актив)"
    ),
    Relation(
        total="f1.1495",
        plus=("f1.1400", "f1.1410", "f1.1415", "f1.1420"),
        minus=("f1.1425",),
        label="Усього за розділом I (власний капітал)",
    ),
    Relation(
        total="f1.1695",
        plus=(
            "f1.1600",
            "f1.1610",
            "f1.1615",
            "f1.1620",
            "f1.1625",
            "f1.1630",
            "f1.1665",
            "f1.1690",
        ),
        minus=(),
        label="Усього за розділом III",
    ),
    Relation(
        total="f1.1900",
        plus=("f1.1495", "f1.1595", "f1.1695", "f1.1700"),
        minus=(),
        label="Баланс (пасив)",
    ),
    Relation(total="f1.1900", plus=("f1.1300",), minus=(), label="Баланс: пасив = актив"),
)

INCOME_SMALL = (
    Relation(
        total="f2.2280", plus=("f2.2000", "f2.2120", "f2.2240"), minus=(), label="Разом доходи"
    ),
    Relation(
        total="f2.2285", plus=("f2.2050", "f2.2180", "f2.2270"), minus=(), label="Разом витрати"
    ),
    Relation(
        total="f2.2290",
        plus=("f2.2280",),
        minus=("f2.2285",),
        label="Фінансовий результат до оподаткування (signed)",
    ),
    Relation(
        total="f2.2350",
        plus=("f2.2290",),
        minus=("f2.2300",),
        label="Чистий прибуток (збиток) (signed)",
    ),
)

BALANCE_MICRO = (
    Relation(total="f1.1010", plus=("f1.1011",), minus=("f1.1012",), label="Основні засоби"),
    Relation(total="f1.1095", plus=("f1.1010", "f1.1090"), minus=(), label="Усього за розділом I"),
    Relation(
        total="f1.1195",
        plus=("f1.1100", "f1.1155", "f1.1165", "f1.1190"),
        minus=(),
        label="Усього за розділом II",
    ),
    Relation(total="f1.1300", plus=("f1.1095", "f1.1195"), minus=(), label="Баланс (актив)"),
    Relation(
        total="f1.1495",
        plus=("f1.1400", "f1.1420"),
        minus=("f1.1425",),
        label="Усього за розділом I (власний капітал)",
    ),
    Relation(
        total="f1.1695",
        plus=("f1.1600", "f1.1615", "f1.1620", "f1.1625", "f1.1630", "f1.1690"),
        minus=(),
        label="Усього за розділом III",
    ),
    Relation(
        total="f1.1900", plus=("f1.1495", "f1.1595", "f1.1695"), minus=(), label="Баланс (пасив)"
    ),
    Relation(total="f1.1900", plus=("f1.1300",), minus=(), label="Баланс: пасив = актив"),
)

INCOME_MICRO = (
    Relation(total="f2.2280", plus=("f2.2000", "f2.2160"), minus=(), label="Разом доходи"),
    Relation(total="f2.2285", plus=("f2.2050", "f2.2165"), minus=(), label="Разом витрати"),
    Relation(
        total="f2.2290",
        plus=("f2.2280",),
        minus=("f2.2285",),
        label="Фінансовий результат до оподаткування (signed)",
    ),
    Relation(
        total="f2.2350",
        minus=("f2.2300",),
        label="Чистий прибуток (збиток) (signed)",
    ),
)

PROFIT_LOSS = (
    ("f2.2090", "f2.2095"),
    ("f2.2190", "f2.2195"),
    ("f2.2290", "f2.2295"),
    ("f2.2350", "f2.2355"),
)
