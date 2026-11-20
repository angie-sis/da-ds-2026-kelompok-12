from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_file
import pandas as pd

from services.data_service import (
    filtered,
    load_data,
    prepare_data,
    records,
    save_active_data,
)

from services.analytics_service import (
    animal_categories,
    quality,
    price_trends,
    regional,
    regional_comparison,
    sales_channels,
    summary,
)

from services.prediction_service import analyze

from services.peternak_service import (
    peternak_summary,
    peternak_transactions,
    train_models,
    transaction_comparison,
)


app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

DATA = load_data()

TRAINED = None
TRAINING_ERROR = None


def retrain_models() -> None:
    """Melatih ulang model peternak setiap dataset berubah."""
    global TRAINED, TRAINING_ERROR

    try:
        TRAINED = train_models(DATA)
        TRAINING_ERROR = None
    except Exception as error:
        TRAINED = None
        TRAINING_ERROR = str(error)
        app.logger.exception("Pelatihan model gagal")


retrain_models()


# =========================================================
# ERROR HANDLER
# =========================================================

@app.errorhandler(413)
def file_too_large(error):
    return jsonify({
        "error": "Ukuran file melebihi 10 MB."
    }), 413


# =========================================================
# HALAMAN UTAMA
# =========================================================

@app.get("/")
def home():
    return render_template("index.html")


# =========================================================
# API DASHBOARD
# =========================================================

@app.get("/api/summary")
def api_summary():
    return jsonify(summary(DATA, request.args))


@app.get("/api/price-trends")
def api_price_trends():
    return jsonify(price_trends(DATA, request.args))


@app.get("/api/regional-analysis")
def api_regional():
    return jsonify(regional(DATA, request.args))


@app.get("/api/regional-comparison")
def api_regional_comparison():
    result = regional_comparison(DATA, request.args)

    if "error" in result:
        return jsonify(result), 400

    return jsonify(result)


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


@app.get("/api/data-quality")
def api_quality():
    return jsonify(quality(DATA))


@app.get("/api/dataset-info")
def api_dataset_info():
    active_path = Path(app.root_path) / "data" / "active_dataset.csv"

    return jsonify({
        "rows": len(DATA),
        "source": "Dataset aktif" if active_path.exists() else "Dataset awal",
    })


# =========================================================
# UPLOAD DATASET
# =========================================================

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
        retrain_models()

        return jsonify({
            "message": "Dataset berhasil diaktifkan.",
            "rows": len(DATA),
        })

    except (
        ValueError,
        UnicodeDecodeError,
        pd.errors.ParserError,
    ) as error:
        return jsonify({
            "error": str(error)
        }), 400


# =========================================================
# API PREDIKSI HARGA (PER KECAMATAN DAN JALUR)
# =========================================================

@app.get("/api/prediction-analysis")
def api_prediction_analysis():
    kecamatan = request.args.get("kecamatan", "")
    jalur_penjualan = request.args.get("jalur_penjualan", "")

    try:
        result = analyze(DATA, kecamatan, jalur_penjualan)
        return jsonify(result)

    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    except Exception as error:
        app.logger.exception("Prediksi gagal")
        return jsonify({
            "error": f"Prediksi gagal diproses: {error}"
        }), 500


# =========================================================
# API PETERNAK (PER PETERNAK DAN PER TRANSAKSI)
# =========================================================

@app.get("/api/peternak/<id_peternak>")
def api_peternak_summary(id_peternak):
    try:
        return jsonify(peternak_summary(DATA, id_peternak))

    except ValueError as error:
        return jsonify({"error": str(error)}), 404


@app.get("/api/peternak/<id_peternak>/transaksi")
def api_peternak_transactions(id_peternak):
    try:
        return jsonify(
            peternak_transactions(DATA, id_peternak, request.args.get("jalur"))
        )

    except ValueError as error:
        return jsonify({"error": str(error)}), 404


@app.get("/api/transaksi/<id_transaksi>/perbandingan-jalur")
def api_transaction_comparison(id_transaksi):
    if TRAINED is None:
        return jsonify({
            "error": TRAINING_ERROR or "Model belum siap."
        }), 503

    try:
        return jsonify(transaction_comparison(DATA, TRAINED, id_transaksi))

    except ValueError as error:
        return jsonify({"error": str(error)}), 404

    except Exception as error:
        app.logger.exception("Perbandingan jalur gagal")
        return jsonify({
            "error": f"Perbandingan jalur gagal diproses: {error}"
        }), 500


# =========================================================
# EXPORT DATASET
# =========================================================

def export_file(extension: str):
    data = filtered(DATA, request.args)

    path = (
        Path(app.instance_path)
        / f"farmscope_export.{extension}"
    )

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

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


# =========================================================
# MENJALANKAN APLIKASI
# =========================================================

if __name__ == "__main__":
    app.run(debug=True)