import pandas as pd


CATEGORY_MAPPING = {
    "ras_ternak": {
        "durok": "Durok",
        "duroc": "Durok",
        "lokal": "Lokal",
        "local": "Lokal",
        "landrace": "Landrace"
    }
}


def standardize_categories(df):

    df = df.copy()

    for column, mapping in CATEGORY_MAPPING.items():

        if column not in df.columns:
            continue

        df[column] = df[column].apply(
            lambda value: (
                mapping.get(value.strip().lower(), value.strip())
                if isinstance(value, str)
                else value
            )
        )

    return df