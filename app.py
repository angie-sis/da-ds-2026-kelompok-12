from pathlib import Path
from flask import Flask, jsonify, render_template, request, send_file
import pandas as pd
from services.data_service import filtered, load_data, prepare_data, records, save_active_data
from services.analytics_service import animal_categories, market, population_production, price_trends, quality, summary
from services.prediction_service import MODEL_PATH, predict, train

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024
DATA = load_data()

@app.get("/")
def home():
    return render_template("index.html")

@app.get("/api/summary")
def api_summary(): return jsonify(summary(DATA, request.args))

@app.get("/api/price-trends")
def api_price_trends(): return jsonify(price_trends(DATA, request.args))

@app.get("/api/population-production")
def api_population(): return jsonify(population_production(DATA))

@app.get("/api/sales")
def api_sales():
    data = filtered(DATA, request.args).sort_values("tanggal_jual")
    return jsonify({"rows": records(data), "total": len(data)})

@app.get("/api/animal-categories")
def api_categories(): return jsonify(animal_categories(DATA, request.args))

@app.get("/api/market-tokes")
def api_market(): return jsonify(market(DATA, request.args))

@app.get("/api/data-quality")
def api_quality(): return jsonify(quality(DATA))

@app.get("/api/dataset-info")
def api_dataset_info():
    return jsonify({"rows": len(DATA), "source": "Dataset aktif" if (Path(app.root_path) / "data" / "active_dataset.csv").exists() else "Dataset awal"})

@app.post("/api/upload")
def api_upload():
    global DATA
    upload = request.files.get("file")
    if upload is None or not upload.filename:
        return jsonify({"error": "Pilih file CSV terlebih dahulu."}), 400
    if not upload.filename.lower().endswith(".csv"):
        return jsonify({"error": "Format file harus CSV."}), 400
    try:
        candidate = prepare_data(pd.read_csv(upload.stream))
        save_active_data(candidate)
        DATA = candidate
        if MODEL_PATH.exists():
            MODEL_PATH.unlink()
        return jsonify({"message": "Dataset berhasil diaktifkan.", "rows": len(DATA)})
    except (ValueError, UnicodeDecodeError, pd.errors.ParserError) as error:
        return jsonify({"error": str(error)}), 400

@app.get("/api/prediction-metrics")
def api_metrics(): return jsonify(train(DATA))

@app.post("/api/predict")
def api_predict():
    payload = request.get_json(silent=True) or {}
    required = ("berat_kg", "umur_bulan", "jenis_kelamin", "kondisi_tubuh", "kategori_berat", "id_toke")
    missing = [key for key in required if payload.get(key) in (None, "")]
    if missing:
        return jsonify({"error": "Input wajib: " + ", ".join(missing)}), 400
    try:
        payload["berat_kg"], payload["umur_bulan"] = float(payload["berat_kg"]), float(payload["umur_bulan"])
        if payload["berat_kg"] <= 0 or payload["umur_bulan"] <= 0:
            raise ValueError("Berat dan umur harus lebih besar dari nol.")
        return jsonify({"prediksi_harga_per_kg": round(predict(payload, DATA))})
    except (TypeError, ValueError) as error:
        return jsonify({"error": str(error)}), 400

def export_file(extension: str):
    data = filtered(DATA, request.args)
    path = Path(app.instance_path) / f"farmscope_export.{extension}"
    path.parent.mkdir(exist_ok=True)
    if extension == "csv": data.to_csv(path, index=False)
    else: data.to_excel(path, index=False)
    return send_file(path, as_attachment=True, download_name=f"farmscope_transaksi.{extension}")

@app.get("/api/export/csv")
def export_csv(): return export_file("csv")

@app.get("/api/export/excel")
def export_excel(): return export_file("xlsx")

if __name__ == "__main__":
    app.run(debug=True)
