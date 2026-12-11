
import os
from pathlib import Path

import pandas as pd
from flask import Flask, jsonify, render_template, request, send_file

from services.data_service import (
    filtered,
    load_data,
    prepare_data,
    records,
    save_active_data,
)

from services.analytics_service import (
    animal_categories,
    price_trends,
    quality,
    regional,
    regional_area_comparison,
    regional_comparison,
    sales_channels,
    summary,
)

from services.characteristics_service import (
    regional_characteristics_comparison,
)

from services.sales_channels_service import (
    sales_channel_summary,
)

from services.prediction_service import (
    MODEL_PATH,
    predict,
    train,
)


app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

DATA = load_data()


@app.get("/")
def home():
    api_base = os.environ.get(
        "FARMSCOPE_API_BASE",
        "http://127.0.0.1:8080",
    ).rstrip("/")
    return render_template("index.html", api_base=api_base)


@app.get("/api/summary")
def api_summary():
    return jsonify(summary(DATA, request.args))


@app.get("/api/price-trends")
def api_price_trends():
    return jsonify(price_trends(DATA, request.args))


@app.get("/api/regional-analysis")
def api_regional():
    return jsonify(regional(DATA, request.args))


@app.get("/api/area-comparison")
def api_area_comparison():
    result = regional_area_comparison(load_data(), request.args)

    if "error" in result:
        return jsonify(result), 400

    return jsonify(result)


@app.get("/api/regional-comparison")
def api_regional_comparison():
    return jsonify(regional_characteristics_comparison(request.args))


@app.get("/api/sales-channels")
def api_sales_channels():
    return jsonify(sales_channels(DATA, request.args))


@app.get("/api/sales")
def api_sales():
    data = filtered(DATA, request.args).sort_values("tanggal_jual")

    return jsonify({
        "rows": records(data),
        "total": len(data),
    })


@app.get("/api/animal-categories")
def api_categories():
    return jsonify(animal_categories(DATA, request.args))


@app.get("/api/market-tokes")
def api_market():
    return jsonify(sales_channel_summary(request.args))


@app.get("/api/data-quality")
def api_quality():
    return jsonify(quality(DATA))


@app.get("/api/dataset-info")
def api_dataset_info():
    active_file = Path(app.root_path) / "data" / "active_dataset.csv"

    return jsonify({
        "rows": len(DATA),
        "source": "Dataset aktif" if active_file.exists() else "Dataset awal",
    })


@app.post("/api/upload")
def api_upload():
    global DATA

    upload = request.files.get("file")

    if upload is None or not upload.filename:
        return jsonify({
            "error": "Pilih file CSV terlebih dahulu."
        }), 400

    if not upload.filename.lower().endswith(".csv"):
        return jsonify({
            "error": "Format file harus CSV."
        }), 400

    try:
        candidate = prepare_data(pd.read_csv(upload.stream))
        save_active_data(candidate)
        DATA = candidate

        if MODEL_PATH.exists():
            MODEL_PATH.unlink()

        return jsonify({
            "message": "Dataset berhasil diaktifkan.",
            "rows": len(DATA),
        })

    except (
        ValueError,
        UnicodeDecodeError,
        pd.errors.ParserError,
    ) as error:
        return jsonify({"error": str(error)}), 400


@app.get("/api/prediction-metrics")
def api_metrics():
    return jsonify(train(load_data()))


@app.post("/api/predict")
def api_predict():
    payload = request.get_json(silent=True) or {}

    required = (
        "tanggal_jual",
        "kecamatan",
        "jalur_penjualan",
        "berat_rata_rata_kg",
        "umur_rata_rata_bulan",
        "jenis_kelamin_dominan",
        "kondisi_tubuh_dominan",
    )

    missing = [
        key for key in required
        if payload.get(key) in (None, "")
    ]

    if missing:
        return jsonify({
            "error": "Input wajib: " + ", ".join(missing)
        }), 400

    try:
        payload["berat_rata_rata_kg"] = float(
            payload["berat_rata_rata_kg"]
        )

        payload["umur_rata_rata_bulan"] = float(
            payload["umur_rata_rata_bulan"]
        )

        data = load_data()
        region_data = data[
            data["kecamatan"].astype(str)
            == str(payload["kecamatan"])
        ]

        if region_data.empty:
            return jsonify({
                "error": "Kecamatan belum memiliki data."
            }), 400

        payload["populasi_babi_kecamatan_ekor"] = float(
            region_data["populasi_babi_kecamatan_ekor"].median()
        )

        payload["produksi_babi_bulanan_kecamatan_ekor"] = float(
            region_data[
                "produksi_babi_bulanan_kecamatan_ekor"
            ].median()
        )

        if (
            payload["berat_rata_rata_kg"] <= 0
            or payload["umur_rata_rata_bulan"] <= 0
        ):
            raise ValueError(
                "Berat dan umur harus lebih besar dari nol."
            )

        price = round(predict(payload, data))

        return jsonify({
            "prediksi_harga_per_kg": price,
            "estimasi_per_ekor": round(
                price * payload["berat_rata_rata_kg"]
            ),
        })

    except (TypeError, ValueError) as error:
        return jsonify({"error": str(error)}), 400


def export_file(extension: str):
    data = filtered(DATA, request.args)

    path = (
        Path(app.instance_path)
        / f"farmscope_export.{extension}"
    )

    path.parent.mkdir(parents=True, exist_ok=True)

    if extension == "csv":
        data.to_csv(path, index=False)
    else:
        data.to_excel(path, index=False)

    return send_file(
        path,
        as_attachment=True,
        download_name=f"farmscope_transaksi.{extension}",
    )


@app.get("/api/export/csv")
def export_csv():
    return export_file("csv")


@app.get("/api/export/excel")
def export_excel():
    return export_file("xlsx")


if __name__ == "__main__":
    app.run(debug=True)
