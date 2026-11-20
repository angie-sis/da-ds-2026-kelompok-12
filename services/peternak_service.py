import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error

from services.prediction_service import (
    TARGET,
    build_models,
    feature_frame,
)


# Hanya tiga jalur nyata yang dibandingkan. "Belum tersedia" bukan jalur.
CHANNELS = ["Toke", "Pedagang", "Konsumen Langsung"]
UNKNOWN_CHANNEL = "Belum tersedia"


# =========================================================
# UTILITAS
# =========================================================

def _rupiah(value: float) -> str:
    return f"Rp {value:,.0f}".replace(",", ".")


def _clean_records(frame: pd.DataFrame) -> list[dict]:
    """Ubah DataFrame menjadi list dict yang aman untuk JSON."""
    result = frame.copy()

    if "tanggal_jual" in result.columns:
        result["tanggal_jual"] = pd.to_datetime(
            result["tanggal_jual"]
        ).dt.strftime("%Y-%m-%d")

    result = result.astype(object).where(pd.notna(result), None)

    return result.to_dict(orient="records")


def _prepare(df: pd.DataFrame) -> pd.DataFrame:
    data = df.copy()
    data["tanggal_jual"] = pd.to_datetime(data["tanggal_jual"])
    return data.sort_values("tanggal_jual").reset_index(drop=True)


def _by_peternak(df: pd.DataFrame, id_peternak: str) -> pd.DataFrame:
    return df[df["id_peternak"].astype(str) == str(id_peternak)].copy()


# =========================================================
# MODEL
# =========================================================

def train_models(df: pd.DataFrame) -> dict:
    """
    Melatih dua model pada 80% data awal (berdasarkan waktu) dan
    menghitung MAE pada 20% data akhir. MAE ini dipakai sebagai
    batas ketidakpastian pada perbandingan jalur.
    """
    data = _prepare(df)

    if len(data) < 10:
        raise ValueError("Dataset belum memiliki cukup transaksi untuk melatih model.")

    split = max(1, int(len(data) * 0.8))
    train_df = data.iloc[:split]
    test_df = data.iloc[split:]

    models = build_models()
    X_train = feature_frame(train_df)
    y_train = train_df[TARGET]

    mae = {}

    for name, model in models.items():
        model.fit(X_train, y_train)

        if test_df.empty:
            mae[name] = None
        else:
            prediction = model.predict(feature_frame(test_df))
            mae[name] = float(mean_absolute_error(test_df[TARGET], prediction))

    return {"models": models, "mae": mae}


def _margin(trained: dict) -> float:
    """Rata-rata MAE kedua model, dipakai sebagai batas ketidakpastian per kg."""
    values = [value for value in trained["mae"].values() if value is not None]
    return float(np.mean(values)) if values else 0.0


# =========================================================
# RINGKASAN PETERNAK
# =========================================================

def peternak_summary(df: pd.DataFrame, id_peternak: str) -> dict:
    data = _prepare(df)
    rows = _by_peternak(data, id_peternak)

    if rows.empty:
        raise ValueError(f"ID peternak {id_peternak} tidak ditemukan.")

    monthly = (
        rows.assign(periode=rows["tanggal_jual"].dt.to_period("M"))
        .groupby("periode")
        .size()
        .reset_index(name="jumlah")
    )

    jalur_count = rows["jalur_penjualan"].value_counts()

    return {
        "id_peternak": str(id_peternak),
        "total_transaksi": int(len(rows)),
        "total_babi": int(rows["jumlah_babi"].sum()),
        "rata_berat_kg": round(float(rows["berat_rata_rata_kg"].mean()), 1),
        "total_pendapatan": round(float(rows["total_pendapatan_rp"].sum())),
        "tren_bulanan": {
            "labels": monthly["periode"].astype(str).tolist(),
            "jumlah": monthly["jumlah"].astype(int).tolist(),
        },
        "distribusi_jalur": [
            {
                "jalur_penjualan": jalur,
                "jumlah": int(count),
                "persen": round(float(count) / len(rows) * 100, 1),
            }
            for jalur, count in jalur_count.items()
        ],
    }


# =========================================================
# DAFTAR TRANSAKSI PETERNAK
# =========================================================

def peternak_transactions(
    df: pd.DataFrame,
    id_peternak: str,
    jalur: str | None = None,
) -> dict:
    data = _prepare(df)
    rows = _by_peternak(data, id_peternak)

    if rows.empty:
        raise ValueError(f"ID peternak {id_peternak} tidak ditemukan.")

    if jalur:
        rows = rows[rows["jalur_penjualan"].astype(str) == str(jalur)]

    rows = rows.sort_values("tanggal_jual", ascending=False)

    columns = [
        "id_transaksi",
        "tanggal_jual",
        "kecamatan",
        "jalur_penjualan",
        "jumlah_babi",
        "berat_rata_rata_kg",
        "umur_rata_rata_bulan",
        "kondisi_tubuh_dominan",
        "jenis_kelamin_dominan",
        TARGET,
        "total_pendapatan_rp",
    ]

    return {
        "id_peternak": str(id_peternak),
        "total": int(len(rows)),
        "rows": _clean_records(rows[columns]),
    }


# =========================================================
# PERBANDINGAN TIGA JALUR PER TRANSAKSI
# =========================================================

def transaction_comparison(
    df: pd.DataFrame,
    trained: dict,
    id_transaksi: str,
) -> dict:
    models = trained["models"]
    margin = _margin(trained)

    data = _prepare(df)
    match = data[data["id_transaksi"].astype(str) == str(id_transaksi)]

    if match.empty:
        raise ValueError(f"ID transaksi {id_transaksi} tidak ditemukan.")

    base = match.iloc[[0]].copy()

    berat = float(base["berat_rata_rata_kg"].iloc[0])
    jumlah_babi = int(base["jumlah_babi"].iloc[0])
    jalur_aktual = str(base["jalur_penjualan"].iloc[0])

    options = []

    for jalur in CHANNELS:
        candidate = base.copy()
        candidate["jalur_penjualan"] = jalur

        features = feature_frame(candidate)

        per_model = {
            name: max(0.0, float(model.predict(features)[0]))
            for name, model in models.items()
        }

        # Estimasi utama = rata-rata kedua model.
        harga = float(np.mean(list(per_model.values())))
        harga_bawah = max(0.0, harga - margin)
        harga_atas = harga + margin

        options.append({
            "jalur_penjualan": jalur,
            "harga_per_kg": round(harga),
            "harga_per_kg_min": round(harga_bawah),
            "harga_per_kg_max": round(harga_atas),
            "potensi_nilai_jual": round(harga * berat * jumlah_babi),
            "potensi_nilai_jual_min": round(harga_bawah * berat * jumlah_babi),
            "potensi_nilai_jual_max": round(harga_atas * berat * jumlah_babi),
            "is_jalur_aktual": jalur == jalur_aktual,
            "tertinggi": False,
        })

    options.sort(key=lambda item: item["harga_per_kg"], reverse=True)

    gap = options[0]["harga_per_kg"] - options[-1]["harga_per_kg"]
    selisih_signifikan = gap > margin

    if selisih_signifikan:
        options[0]["tertinggi"] = True
        keterangan = (
            f"Selisih harga antar jalur {_rupiah(gap)}/kg lebih besar dari "
            f"tingkat error model (±{_rupiah(margin)}/kg)."
        )
    else:
        keterangan = (
            f"Selisih harga antar jalur {_rupiah(gap)}/kg masih berada dalam "
            f"tingkat error model (±{_rupiah(margin)}/kg). Tidak ada jalur "
            "yang ditandai sebagai terbaik."
        )

    return {
        "transaksi": {
            "id_transaksi": str(id_transaksi),
            "id_peternak": str(base["id_peternak"].iloc[0]),
            "tanggal_jual": base["tanggal_jual"].iloc[0].strftime("%Y-%m-%d"),
            "kecamatan": base["kecamatan"].iloc[0],
            "jalur_aktual": jalur_aktual,
            "jumlah_babi": jumlah_babi,
            "berat_rata_rata_kg": round(berat, 1),
            "umur_rata_rata_bulan": float(base["umur_rata_rata_bulan"].iloc[0]),
            "kondisi_tubuh_dominan": base["kondisi_tubuh_dominan"].iloc[0],
            "jenis_kelamin_dominan": base["jenis_kelamin_dominan"].iloc[0],
            "harga_aktual_per_kg": round(float(base[TARGET].iloc[0])),
            "pendapatan_aktual": round(float(base["total_pendapatan_rp"].iloc[0])),
        },
        "options": options,
        "margin_error_per_kg": round(margin),
        "keterangan": keterangan,
        "catatan": (
            "Estimasi dari pola data historis, bukan jaminan harga jual. "
            "Perbandingan hanya mengganti jalur penjualan; faktor lain dianggap tetap."
        ),
    }