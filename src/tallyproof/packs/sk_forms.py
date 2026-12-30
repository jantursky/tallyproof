"""Subtotals printed on the Slovak statement forms.

Rows are named ``bs.<row>`` (balance sheet) and ``is.<row>`` (income statement).
Balance sheet columns: ``current`` and ``previous`` are the net columns; assets of
the small and large form also have ``gross`` and ``correction``.

Generated once from the official forms listed in :mod:`tallyproof.packs.sk`.
"""

from __future__ import annotations

from ..model import Relation

NET = ("current", "previous")


def _sum(
    total: str,
    label: str,
    plus: str,
    minus: str = "",
    columns: tuple[str, ...] | None = None,
) -> Relation:
    return Relation(
        total=total,
        label=label,
        plus=tuple(plus.split()),
        minus=tuple(minus.split()),
        columns=columns,
    )


POD_BALANCE_SHEET = (
    _sum("bs.001", "SPOLU MAJETOK", "bs.002 bs.033 bs.074"),
    _sum("bs.002", "A. Neobežný majetok", "bs.003 bs.011 bs.021"),
    _sum(
        "bs.003",
        "A.I. Dlhodobý nehmotný majetok",
        "bs.004 bs.005 bs.006 bs.007 bs.008 bs.009 bs.010",
    ),
    _sum(
        "bs.011",
        "A.II. Dlhodobý hmotný majetok",
        "bs.012 bs.013 bs.014 bs.015 bs.016 bs.017 bs.018 bs.019 bs.020",
    ),
    _sum(
        "bs.021",
        "A.III. Dlhodobý finančný majetok",
        "bs.022 bs.023 bs.024 bs.025 bs.026 bs.027 bs.028 bs.029 bs.030 bs.031 bs.032",
    ),
    _sum("bs.033", "B. Obežný majetok", "bs.034 bs.041 bs.053 bs.066 bs.071"),
    _sum("bs.034", "B.I. Zásoby", "bs.035 bs.036 bs.037 bs.038 bs.039 bs.040"),
    _sum(
        "bs.041",
        "B.II. Dlhodobé pohľadávky",
        "bs.042 bs.046 bs.047 bs.048 bs.049 bs.050 bs.051 bs.052",
    ),
    _sum("bs.042", "B.II.1. Pohľadávky z obchodného styku", "bs.043 bs.044 bs.045"),
    _sum(
        "bs.053",
        "B.III. Krátkodobé pohľadávky",
        "bs.054 bs.058 bs.059 bs.060 bs.061 bs.062 bs.063 bs.064 bs.065",
    ),
    _sum("bs.054", "B.III.1. Pohľadávky z obchodného styku", "bs.055 bs.056 bs.057"),
    _sum("bs.066", "B.IV. Krátkodobý finančný majetok", "bs.067 bs.068 bs.069 bs.070"),
    _sum("bs.071", "B.V. Finančné účty", "bs.072 bs.073"),
    _sum("bs.074", "C. Časové rozlíšenie", "bs.075 bs.076 bs.077 bs.078"),
    _sum("bs.079", "SPOLU VLASTNÉ IMANIE A ZÁVÄZKY", "bs.080 bs.101 bs.141", columns=NET),
    _sum(
        "bs.080",
        "A. Vlastné imanie",
        "bs.081 bs.085 bs.086 bs.087 bs.090 bs.093 bs.097 bs.100",
        columns=NET,
    ),
    _sum("bs.081", "A.I. Základné imanie", "bs.082 bs.083 bs.084", columns=NET),
    _sum("bs.087", "A.IV. Zákonné rezervné fondy", "bs.088 bs.089", columns=NET),
    _sum("bs.090", "A.V. Ostatné fondy zo zisku", "bs.091 bs.092", columns=NET),
    _sum("bs.093", "A.VI. Oceňovacie rozdiely z precenenia", "bs.094 bs.095 bs.096", columns=NET),
    _sum("bs.097", "A.VII. Výsledok hospodárenia minulých rokov", "bs.098 bs.099", columns=NET),
    _sum(
        "bs.100",
        "A.VIII. Výsledok hospodárenia za účtovné obdobie po zdanení /+-/",
        "bs.001",
        "bs.081 bs.085 bs.086 bs.087 bs.090 bs.093 bs.097 bs.101 bs.141",
        NET,
    ),
    _sum("bs.101", "B. Záväzky", "bs.102 bs.118 bs.121 bs.122 bs.136 bs.139 bs.140", columns=NET),
    _sum(
        "bs.102",
        "B.I. Dlhodobé záväzky",
        "bs.103 bs.107 bs.108 bs.109 bs.110 bs.111 bs.112 bs.113 bs.114 bs.115 bs.116 bs.117",
        columns=NET,
    ),
    _sum(
        "bs.103", "B.I.1. Dlhodobé záväzky z obchodného styku", "bs.104 bs.105 bs.106", columns=NET
    ),
    _sum("bs.118", "B.II. Dlhodobé rezervy", "bs.119 bs.120", columns=NET),
    _sum(
        "bs.122",
        "B.IV. Krátkodobé záväzky",
        "bs.123 bs.127 bs.128 bs.129 bs.130 bs.131 bs.132 bs.133 bs.134 bs.135",
        columns=NET,
    ),
    _sum("bs.123", "B.IV.1. Záväzky z obchodného styku", "bs.124 bs.125 bs.126", columns=NET),
    _sum("bs.136", "B.V. Krátkodobé rezervy", "bs.137 bs.138", columns=NET),
    _sum("bs.141", "C. Časové rozlíšenie", "bs.142 bs.143 bs.144 bs.145", columns=NET),
    _sum("bs.001", "assets = equity and liabilities", "bs.079", columns=NET),
)

POD_INCOME_STATEMENT = (
    _sum(
        "is.002",
        "Výnosy z hospodárskej činnosti spolu",
        "is.003 is.004 is.005 is.006 is.007 is.008 is.009",
    ),
    _sum(
        "is.010",
        "Náklady na hospodársku činnosť spolu",
        "is.011 is.012 is.013 is.014 is.015 is.020 is.021 is.024 is.025 is.026",
    ),
    _sum("is.015", "E. Osobné náklady", "is.016 is.017 is.018 is.019"),
    _sum(
        "is.021",
        "G. Odpisy a opravné položky k dlhodobému nehmotnému majetku a dlhodobému hmotnému majetku",
        "is.022 is.023",
    ),
    _sum("is.027", "Výsledok hospodárenia z hospodárskej činnosti (+/-)", "is.002", "is.010"),
    _sum(
        "is.028",
        "Pridaná hodnota",
        "is.003 is.004 is.005 is.006 is.007",
        "is.011 is.012 is.013 is.014",
    ),
    _sum(
        "is.029",
        "Výnosy z finančnej činnosti spolu",
        "is.030 is.031 is.035 is.039 is.042 is.043 is.044",
    ),
    _sum("is.031", "IX. Výnosy z dlhodobého finančného majetku", "is.032 is.033 is.034"),
    _sum("is.035", "X. Výnosy z krátkodobého finančného majetku", "is.036 is.037 is.038"),
    _sum("is.039", "XI. Výnosové úroky", "is.040 is.041"),
    _sum(
        "is.045",
        "Náklady na finančnú činnosť spolu",
        "is.046 is.047 is.048 is.049 is.052 is.053 is.054",
    ),
    _sum("is.049", "N. Nákladové úroky", "is.050 is.051"),
    _sum("is.055", "Výsledok hospodárenia z finančnej činnosti (+/-)", "is.029", "is.045"),
    _sum("is.056", "Výsledok hospodárenia za účtovné obdobie pred zdanením (+/-)", "is.027 is.055"),
    _sum("is.057", "R. Daň z príjmov", "is.058 is.059"),
    _sum(
        "is.061",
        "Výsledok hospodárenia za účtovné obdobie po zdanení (+/-)",
        "is.056",
        "is.057 is.060",
    ),
)

POD_LINKS = (_sum("is.061", "profit after tax = balance sheet", "bs.100", columns=NET),)

MUJ_BALANCE_SHEET = (
    _sum("bs.001", "SPOLU MAJETOK", "bs.002 bs.014"),
    _sum("bs.002", "A. Neobežný majetok", "bs.003 bs.004 bs.009"),
    _sum("bs.004", "A.II. Dlhodobý hmotný majetok", "bs.005 bs.006 bs.007 bs.008"),
    _sum("bs.009", "A.III. Dlhodobý finančný majetok", "bs.010 bs.011 bs.012 bs.013"),
    _sum("bs.014", "B. Obežný majetok", "bs.015 bs.016 bs.017 bs.021"),
    _sum("bs.017", "B.III. Krátkodobé pohľadávky", "bs.018 bs.019 bs.020"),
    _sum("bs.021", "B.IV. Finančný majetok", "bs.022 bs.023"),
    _sum("bs.024", "SPOLU VLASTNÉ IMANIE A ZÁVÄZKY", "bs.025 bs.034", columns=NET),
    _sum("bs.025", "A. Vlastné imanie", "bs.026 bs.029 bs.030 bs.031 bs.032 bs.033", columns=NET),
    _sum("bs.026", "A.I. Základné imanie", "bs.027 bs.028", columns=NET),
    _sum(
        "bs.033",
        "A.VI. Výsledok hospodárenia za účtovné obdobie po zdanení (+/-)",
        "bs.001",
        "bs.026 bs.029 bs.030 bs.031 bs.032 bs.034",
        NET,
    ),
    _sum("bs.034", "B. Záväzky", "bs.035 bs.036 bs.037 bs.038 bs.043 bs.044 bs.045", columns=NET),
    _sum(
        "bs.038",
        "B.IV. Krátkodobé záväzky okrem rezerv, úverov a výpomoci",
        "bs.039 bs.040 bs.041 bs.042",
        columns=NET,
    ),
    _sum("bs.001", "assets = equity and liabilities", "bs.024", columns=NET),
)

MUJ_INCOME_STATEMENT = (
    _sum(
        "is.001",
        "Výnosy z hospodárskej činnosti spolu",
        "is.002 is.003 is.004 is.005 is.006 is.007",
    ),
    _sum(
        "is.008",
        "Náklady na hospodársku činnosť spolu",
        "is.009 is.010 is.011 is.012 is.013 is.014 is.015 is.016 is.017",
    ),
    _sum("is.018", "Výsledok hospodárenia z hospodárskej činnosti (+/-)", "is.001", "is.008"),
    _sum("is.019", "Pridaná hodnota", "is.002 is.003 is.004 is.005", "is.009 is.010 is.011"),
    _sum(
        "is.020", "Výnosy z finančnej činnosti spolu", "is.021 is.022 is.023 is.024 is.025 is.026"
    ),
    _sum(
        "is.027", "Náklady na finančnú činnosť spolu", "is.028 is.029 is.030 is.031 is.032 is.033"
    ),
    _sum("is.034", "Výsledok hospodárenia z finančnej činnosti (+/-)", "is.020", "is.027"),
    _sum("is.035", "Výsledok hospodárenia za účtovné obdobie pred zdanením (+/-)", "is.018 is.034"),
    _sum(
        "is.038",
        "Výsledok hospodárenia za účtovné obdobie po zdanení (+/-)",
        "is.035",
        "is.036 is.037",
    ),
)

MUJ_LINKS = (_sum("is.038", "profit after tax = balance sheet", "bs.033", columns=NET),)
