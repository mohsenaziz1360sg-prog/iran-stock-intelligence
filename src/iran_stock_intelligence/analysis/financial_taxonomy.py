"""Conservative Persian financial-statement line taxonomy.

Only explicit, curated aliases are matched. Unknown labels stay unmapped and
aliases shared by multiple concepts are reported as ambiguous.
"""
from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Literal


StatementKind = Literal["income_statement", "balance_sheet", "cash_flow"]


def normalize_financial_label(value: str) -> str:
    """Normalize Persian/Arabic glyph variants without removing semantic words."""
    if not isinstance(value, str):
        raise TypeError("financial label must be a string")
    text = value.translate(str.maketrans({
        "ي": "ی",
        "ى": "ی",
        "ك": "ک",
        "ۀ": "ه",
        "ة": "ه",
        "\u200c": " ",
        "\u200f": "",
        "\u200e": "",
        "ـ": "",
    }))
    text = re.sub(r"[\u064b-\u065f\u0670]", "", text)
    text = re.sub(r"[^0-9a-zA-Zآ-ی]+", " ", text)
    return " ".join(text.split()).casefold()


@dataclass(frozen=True, slots=True)
class FinancialConcept:
    key: str
    statement_type: StatementKind
    canonical_label: str
    aliases: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class TaxonomyMatch:
    status: Literal["matched", "ambiguous", "unmatched"]
    concept: FinancialConcept | None
    candidates: tuple[FinancialConcept, ...]
    confidence: float


_CONCEPTS: tuple[FinancialConcept, ...] = (
    FinancialConcept("revenue", "income_statement", "درآمدهای عملیاتی",
                     ("درآمد عملیاتی", "درآمدهای عملیاتی", "درآمدهاي عملياتي", "فروش خالص")),
    FinancialConcept("cost_of_revenue", "income_statement", "بهای تمام شده درآمدهای عملیاتی",
                     ("بهای تمام شده درآمدهای عملیاتی", "بهای تمام شده فروش", "بهای تمام‌شده کالای فروش رفته")),
    FinancialConcept("gross_profit", "income_statement", "سود ناخالص",
                     ("سود ناخالص", "سود (زیان) ناخالص")),
    FinancialConcept("selling_general_admin_expenses", "income_statement", "هزینه‌های فروش، اداری و عمومی",
                     ("هزینه های فروش اداری و عمومی", "هزینه‌های فروش، اداری و عمومی")),
    FinancialConcept("operating_profit", "income_statement", "سود عملیاتی",
                     ("سود عملیاتی", "سود (زیان) عملیاتی")),
    FinancialConcept("finance_cost", "income_statement", "هزینه مالی",
                     ("هزینه مالی", "هزینه‌های مالی")),
    FinancialConcept("profit_before_tax", "income_statement", "سود قبل از مالیات",
                     ("سود قبل از مالیات", "سود (زیان) قبل از مالیات")),
    FinancialConcept("income_tax", "income_statement", "مالیات بر درآمد",
                     ("مالیات بر درآمد", "هزینه مالیات بر درآمد")),
    FinancialConcept("net_income", "income_statement", "سود خالص",
                     ("سود خالص", "سود (زیان) خالص")),
    FinancialConcept("eps", "income_statement", "سود هر سهم",
                     ("سود هر سهم", "سود (زیان) هر سهم", "EPS")),
    FinancialConcept("current_assets", "balance_sheet", "دارایی‌های جاری",
                     ("دارایی های جاری", "جمع دارایی‌های جاری")),
    FinancialConcept("non_current_assets", "balance_sheet", "دارایی‌های غیرجاری",
                     ("دارایی های غیر جاری", "جمع دارایی‌های غیرجاری")),
    FinancialConcept("inventory", "balance_sheet", "موجودی مواد و کالا",
                     ("موجودی مواد و کالا", "موجودی کالا")),
    FinancialConcept("trade_receivables", "balance_sheet", "دریافتنی‌های تجاری",
                     ("دریافتنی‌های تجاری", "حساب‌ها و اسناد دریافتنی تجاری")),
    FinancialConcept("cash_and_equivalents", "balance_sheet", "وجه نقد و معادل نقد",
                     ("وجه نقد و معادل نقد", "موجودی نقد")),
    FinancialConcept("current_liabilities", "balance_sheet", "بدهی‌های جاری",
                     ("بدهی های جاری", "جمع بدهی‌های جاری")),
    FinancialConcept("non_current_liabilities", "balance_sheet", "بدهی‌های غیرجاری",
                     ("بدهی های غیر جاری", "جمع بدهی‌های غیرجاری")),
    FinancialConcept("equity", "balance_sheet", "حقوق مالکانه",
                     ("حقوق مالکانه", "حقوق صاحبان سهام")),
    FinancialConcept("operating_cash_flow", "cash_flow", "جریان خالص ورود (خروج) وجه نقد از فعالیت‌های عملیاتی",
                     ("جریان نقد عملیاتی", "خالص جریان وجه نقد حاصل از فعالیت‌های عملیاتی")),
    FinancialConcept("investing_cash_flow", "cash_flow", "جریان خالص ورود (خروج) وجه نقد از فعالیت‌های سرمایه‌گذاری",
                     ("جریان نقد سرمایه‌گذاری", "خالص جریان وجه نقد حاصل از فعالیت‌های سرمایه‌گذاری")),
    FinancialConcept("financing_cash_flow", "cash_flow", "جریان خالص ورود (خروج) وجه نقد از فعالیت‌های تأمین مالی",
                     ("جریان نقد تأمین مالی", "خالص جریان وجه نقد حاصل از فعالیت‌های تأمین مالی")),
)


def financial_concepts() -> tuple[FinancialConcept, ...]:
    """Return the immutable curated concept catalogue."""
    return _CONCEPTS


def resolve_financial_line(label: str) -> TaxonomyMatch:
    """Resolve an exact normalized alias; never guess from partial text."""
    normalized = normalize_financial_label(label)
    if not normalized:
        return TaxonomyMatch("unmatched", None, (), 0.0)
    matches = tuple(
        concept for concept in _CONCEPTS
        if normalized in {
            normalize_financial_label(alias)
            for alias in (concept.canonical_label, *concept.aliases)
        }
    )
    if len(matches) == 1:
        return TaxonomyMatch("matched", matches[0], matches, 1.0)
    if len(matches) > 1:
        return TaxonomyMatch("ambiguous", None, matches, 0.0)
    return TaxonomyMatch("unmatched", None, (), 0.0)
