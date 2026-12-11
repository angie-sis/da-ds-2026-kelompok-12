import pandas as pd
from services.data_service import prepare_data, save_active_data
from services.prediction_service import (MODEL_PATH,predict,train)
from flask import (Blueprint, current_app, jsonify, request, send_file)
from services.analytics_service import (summary,sales_channels,animal_categories)
from services.price_analysis_service import price_trends
from services.regional_analysis_service import (regional,regional_area_comparison,)
from services.characteristics_service import (regional_characteristics_comparison,)
from services.data_service import filtered, records
from services.sales_channels_service import sales_channel_summary
from services.data_quality_service import quality
from pathlib import Path

api_bp = Blueprint("api", __name__)

@api_bp.get("/api/summary")
def api_summary():
    DATA = current_app.config["DATA"]
    return jsonify(summary(DATA, request.args))

@api_bp.get("/api/price-trends")
def api_price_trends():
    DATA = current_app.config["DATA"]
    return jsonify(price_trends(DATA, request.args))

@api_bp.get("/api/regional-analysis")
def api_regional():
    DATA = current_app.config["DATA"]
    return jsonify(regional(DATA, request.args))

@api_bp.get("/api/area-comparison")
def api_area_comparison():
    DATA = current_app.config["DATA"]
    result = regional_area_comparison(DATA, request.args)

    if "error" in result:
        return jsonify(result), 400

    return jsonify(result)

@api_bp.get("/api/regional-comparison")
def api_regional_comparison():
    return jsonify(regional_characteristics_comparison(request.args))

@api_bp.get("/api/sales-channels")
def api_sales_channels():
    DATA = current_app.config["DATA"]
    return jsonify(sales_channels(DATA, request.args))

@api_bp.get("/api/sales")
def api_sales():
    DATA = current_app.config["DATA"]
    data = filtered(DATA, request.args).sort_values("tanggal_jual")

    return jsonify({
        "rows": records(data),
        "total": len(data),
    })

@api_bp.get("/api/animal-categories")
def api_categories():
    DATA = current_app.config["DATA"]
    return jsonify(animal_categories(DATA, request.args))

@api_bp.get("/api/market-tokes")
def api_market():
    return jsonify(sales_channel_summary(request.args))

@api_bp.get("/api/data-quality")
def api_quality():
    DATA = current_app.config["DATA"]
    return jsonify(quality(DATA))

@api_bp.get("/api/dataset-info")
def api_dataset_info():
    DATA = current_app.config["DATA"]
    active_file = Path(current_app.root_path) / "data" / "active_dataset.csv"

    return jsonify({
        "rows": len(DATA),
        "source": "Dataset aktif" if active_file.exists() else "Dataset awal",
    })

@api_bp.post("/api/upload")
def api_upload():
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

        current_app.config["DATA"] = candidate

        if MODEL_PATH.exists():
            MODEL_PATH.unlink()

        return jsonify({
            "message": "Dataset berhasil diaktifkan.",
            "rows": len(candidate),
        })

    except (
        ValueError,
        UnicodeDecodeError,
        pd.errors.ParserError,
    ) as error:
        return jsonify({"error": str(error)}), 400

@api_bp.get("/api/prediction-metrics")
def api_metrics():
    DATA = current_app.config["DATA"]
    return jsonify(train(DATA))

@api_bp.post("/api/predict")
def api_predict():
    DATA = current_app.config["DATA"]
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

        region_data = DATA[
            DATA["kecamatan"].astype(str)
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

        price = round(predict(payload, DATA))

        return jsonify({
            "prediksi_harga_per_kg": price,
            "estimasi_per_ekor": round(
                price * payload["berat_rata_rata_kg"]
            ),
        })

    except (TypeError, ValueError) as error:
        return jsonify({"error": str(error)}), 400

def export_file(extension: str):
    DATA = current_app.config["DATA"]
    data = filtered(DATA, request.args)

    path = (
        Path(current_app.instance_path)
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


@api_bp.get("/api/export/csv")
def export_csv():
    return export_file("csv")


@api_bp.get("/api/export/excel")
def export_excel():
    return export_file("xlsx")