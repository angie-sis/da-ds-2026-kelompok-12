
from io import BytesIO

import pandas as pd

from flask import (
    Blueprint,
    current_app,
    jsonify,
    request,
    send_file,
)

from services.prediction_service import prediction_metrics, predict_price

from services.data_service import (
    ACTIVE_DATA_PATH,
    filtered,
    records,
)

from services.analytics_service import (
    summary,
    sales_channels,
    sales_channel_trends,
    animal_categories,
)

from services.price_analysis_service import price_trends

from services.regional_analysis_service import (
    regional,
    regional_area_comparison,
    regional_drilldown,
)

from services.characteristics_service import (
    regional_characteristics_comparison,
)

from services.sales_channels_service import sales_channel_summary
from services.data_quality_service import quality


api_bp = Blueprint("api", __name__)


@api_bp.get("/api/summary")
def api_summary():
    data = current_app.config["DATA"]
    return jsonify(summary(data, request.args))


@api_bp.get("/api/price-trends")
def api_price_trends():
    data = current_app.config["DATA"]
    return jsonify(price_trends(data, request.args))


@api_bp.get("/api/regional-analysis")
def api_regional():
    data = current_app.config["DATA"]
    return jsonify(regional(data, request.args))

@api_bp.get("/api/area-drilldown")
def api_area_drilldown():
    data = current_app.config["DATA"]

    result = regional_drilldown(data, request.args)

    if "error" in result:
        return jsonify(result), 400

    return jsonify(result)

@api_bp.get("/api/area-comparison")
def api_area_comparison():
    data = current_app.config["DATA"]

    result = regional_area_comparison(
        data,
        request.args,
    )

    if "error" in result:
        return jsonify(result), 400

    return jsonify(result)


@api_bp.get("/api/regional-comparison")
def api_regional_comparison():
    result = regional_characteristics_comparison(
        request.args
    )
    return jsonify(result)


@api_bp.get("/api/sales-channels")
def api_sales_channels():
    data = current_app.config["DATA"]

    return jsonify(
        sales_channels(data, request.args)
    )


@api_bp.get("/api/sales-channel-trends")
def api_sales_channel_trends():
    data = current_app.config["DATA"]

    return jsonify(
        sales_channel_trends(data, request.args)
    )


@api_bp.get("/api/sales")
def api_sales():
    data = current_app.config["DATA"]

    result = filtered(data, request.args)

    result = result.sort_values(
        "tanggal_penjualan"
    )

    return jsonify({
        "rows": records(result),
        "total": len(result),
    })


@api_bp.get("/api/animal-categories")
def api_categories():
    data = current_app.config["DATA"]

    return jsonify(
        animal_categories(data, request.args)
    )


@api_bp.get("/api/market-tokes")
def api_market():
    return jsonify(
        sales_channel_summary(request.args)
    )


@api_bp.get("/api/data-quality")
def api_quality():
    data = current_app.config["DATA"]
    return jsonify(quality(data))


@api_bp.get("/api/dataset-info")
def api_dataset_info():
    data = current_app.config["DATA"]

    return jsonify({
        "rows": len(data),
        "columns": len(data.columns),
        "source": (
            "Dataset aktif ETL"
            if ACTIVE_DATA_PATH.exists()
            else "Dataset tidak ditemukan"
        ),
        "filename": ACTIVE_DATA_PATH.name,
    })


@api_bp.post("/api/upload")
def api_upload():
    return jsonify({
        "error": (
            "Upload dataset melalui dashboard sementara "
            "dinonaktifkan. Dataset aktif dikelola melalui "
            "pipeline ETL."
        )
    }), 403


@api_bp.get("/api/prediction-metrics")
def api_metrics():
    return jsonify(
        prediction_metrics(current_app.config["DATA"])
    )


@api_bp.post("/api/predict")
def api_predict():
    payload = request.get_json(silent=True)

    if not isinstance(payload, dict):
        return jsonify({
            "error": "Request harus menggunakan JSON."
        }), 400

    try:
        result = predict_price(
            payload,
            current_app.config["DATA"],
        )
        return jsonify(result), 200

    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    except FileNotFoundError as error:
        return jsonify({"error": str(error)}), 500

    except Exception:
        current_app.logger.exception(
            "Terjadi kesalahan saat melakukan prediksi."
        )
        return jsonify({
            "error": "Terjadi kesalahan pada proses prediksi."
        }), 500



def export_file(extension: str):
    data = current_app.config["DATA"]

    result = filtered(data, request.args)
    output = BytesIO()

    if extension == "csv":
        result.to_csv(output, index=False)
        mimetype = "text/csv"
    else:
        result.to_excel(output, index=False)
        mimetype = (
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        )

    output.seek(0)
    return send_file(
        output,
        mimetype=mimetype,
        as_attachment=True,
        download_name=f"farmscope_transaksi.{extension}",
    )


@api_bp.get("/api/export/csv")
def export_csv():
    return export_file("csv")


@api_bp.get("/api/export/excel")
def export_excel():
    return export_file("xlsx")
