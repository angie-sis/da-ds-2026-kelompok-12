import pandas as pd

def detect_missing_values(df):
    issues = []

    missing_counts = df.isnull().sum()

    for column, count in missing_counts.items():

        if count > 0:
            issues.append({
                "kolom": column,
                "jumlah_missing": count,
                "persentase_missing": round(
                    (count / len(df)) * 100, 2
                )
            })

    return pd.DataFrame(
        issues,
        columns=[
            "kolom",
            "jumlah_missing",
            "persentase_missing"
        ]
    )