
from typing import Any

import pandas as pd

from .analytics_service import weighted_price
from .data_service import filtered, records


def price_trends(
    df: pd.DataFrame,
    args: Any,
) -> dict[str, Any]:

    base_data = filtered(df, args).copy()

    weekly_data = base_data.copy()
    weekly_month = args.get("weekly_month")

    if weekly_month:
        try:
            selected_month = pd.Period(
                weekly_month, freq="M"
            )
        except (ValueError, TypeError):
            selected_month = None
    else:
        selected_month = (
            weekly_data["tanggal_penjualan"].max().to_period("M")
            if not weekly_data.empty else None
        )

    if selected_month is not None:
        weekly_data = weekly_data[
            weekly_data["tanggal_penjualan"].dt.to_period("M")
            == selected_month
        ]
    else:
        weekly_data = weekly_data.iloc[0:0]

    weekly_data["minggu"] = (
        (weekly_data["tanggal_penjualan"].dt.day - 1) // 7 + 1
    )

    weekly_labels = [
        "Minggu 1",
        "Minggu 2",
        "Minggu 3",
        "Minggu 4",
        "Minggu 5",
    ]

    weekly_average = []
    weekly_highest = []
    weekly_lowest = []

    for week in range(1, 6):
        group = weekly_data[
            weekly_data["minggu"] == week
        ]

        if group.empty:
            weekly_average.append(None)
            weekly_highest.append(None)
            weekly_lowest.append(None)
        else:
            prices = group["harga_jual_per_kg"]

            weekly_average.append(
                round(weighted_price(group))
            )
            weekly_highest.append(int(prices.max()))
            weekly_lowest.append(int(prices.min()))

    # Analisis bulanan
    monthly_data = base_data.copy()
    monthly_year = args.get("monthly_year")
    selected_year = None

    if monthly_year:
        try:
            selected_year = int(monthly_year)
            monthly_data = monthly_data[
                monthly_data["tanggal_penjualan"].dt.year
                == selected_year
            ]
        except (ValueError, TypeError):
            monthly_data = monthly_data.iloc[0:0]

    elif not monthly_data.empty:
        selected_year = int(
            monthly_data["tanggal_penjualan"].max().year
        )

        monthly_data = monthly_data[
            monthly_data["tanggal_penjualan"].dt.year
            == selected_year
        ]

    monthly_data["bulan"] = (
        monthly_data["tanggal_penjualan"].dt.month
    )

    monthly_labels = [
        "Jan", "Feb", "Mar", "Apr", "Mei", "Jun",
        "Jul", "Agu", "Sep", "Okt", "Nov", "Des",
    ]

    monthly_average = []
    monthly_highest = []
    monthly_lowest = []

    for month in range(1, 13):
        group = monthly_data[
            monthly_data["bulan"] == month
        ]

        if group.empty:
            monthly_average.append(None)
            monthly_highest.append(None)
            monthly_lowest.append(None)
        else:
            prices = group["harga_jual_per_kg"]

            monthly_average.append(
                round(weighted_price(group))
            )
            monthly_highest.append(int(prices.max()))
            monthly_lowest.append(int(prices.min()))

    return {
        "weekly": {
            "labels": weekly_labels,
            "average": weekly_average,
            "highest": weekly_highest,
            "lowest": weekly_lowest,
        },
        "monthly": {
            "year": selected_year,
            "labels": monthly_labels,
            "average": monthly_average,
            "highest": monthly_highest,
            "lowest": monthly_lowest,
        },
        "years": sorted(
            base_data["tanggal_penjualan"].dt.year.unique().tolist()
        ),
        "rows": records(
            weekly_data.drop(
                columns=["minggu"],
                errors="ignore",
            ).sort_values("tanggal_penjualan")
        ),
    }
