
import pandas as pd

CORRECTION_RULES = {
    "TRX616": {
        "berat_rata_rata_kg": {
            "old": 205,
            "new": 250
        },
        "total_berat_kg": {
            "old": 205,
            "new": 250
        }
    },
    "TRX641": {
        "berat_rata_rata_kg": {
            "old": 960,
            "new": 96
        },
        "total_berat_kg": {
            "old": 960,
            "new": 96
        }
    }
}


def correct_invalid_data(df):
    df = df.copy()
    correction_log = []

    for transaction_id, corrections in CORRECTION_RULES.items():
        mask = df["id_transaksi"] == transaction_id

        if not mask.any():
            print(f"[WARNING] {transaction_id} tidak ditemukan.")
            continue

        for column, rule in corrections.items():
            old_value = rule["old"]
            new_value = rule["new"]

            current_value = df.loc[mask, column].iloc[0]

            if current_value == old_value:
                df.loc[mask, column] = new_value

                correction_log.append({
                    "id_transaksi": transaction_id,
                    "kolom": column,
                    "nilai_sebelumnya": current_value,
                    "nilai_perbaikan": new_value
                })

                print(
                    f"[CORRECTED] {transaction_id} | "
                    f"{column}: {current_value} -> {new_value}"
                )

            elif current_value == new_value:
                print(
                    f"[INFO] {transaction_id} | "
                    f"{column} sudah benar: {current_value}"
                )

            else:
                print(
                    f"[WARNING] {transaction_id} | "
                    f"{column} memiliki nilai tidak terduga: "
                    f"{current_value}. Tidak diubah."
                )

    return df, pd.DataFrame(correction_log)
