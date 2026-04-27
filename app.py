import os
import pandas as pd
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from google.cloud import bigquery
from google.oauth2 import service_account
import json

app = Flask(__name__)
CORS(app)

creds_json = os.environ.get("GOOGLE_CREDENTIALS")
credentials_info = json.loads(creds_json)
credentials = service_account.Credentials.from_service_account_info(
    credentials_info,
    scopes=["https://www.googleapis.com/auth/cloud-platform"]
)

PROJECT_ID = "gen-lang-client-0072380916"
DATASET_ID = "marketing_data"
TABLE_ID   = "landing_page_data"
table_ref  = f"{PROJECT_ID}.{DATASET_ID}.{TABLE_ID}"

client = bigquery.Client(credentials=credentials, project=PROJECT_ID)

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/submit', methods=['POST'])
def submit():
    data = request.get_json()

    if not data:
        return jsonify({"error": "No data received"}), 400

    required = ["name", "phone", "email", "address",
                "city", "country", "date_of_birth", "company_name"]

    for field in required:
        if not data.get(field):
            return jsonify({"error": f"Missing field: {field}"}), 400

    try:
        df = pd.DataFrame([{
            "name":          data["name"],
            "phone":         data["phone"],
            "email":         data["email"],
            "address":       data["address"],
            "city":          data["city"],
            "country":       data["country"],
            "date_of_birth": data["date_of_birth"],
            "company_name":  data["company_name"],
        }])

        df["date_of_birth"] = pd.to_datetime(df["date_of_birth"]).dt.date

        job_config = bigquery.LoadJobConfig(
            write_disposition=bigquery.WriteDisposition.WRITE_APPEND
        )

        job = client.load_table_from_dataframe(df, table_ref, job_config=job_config)
        job.result()

        print(f"✅ Row inserted: {data['email']}")
        return jsonify({"message": "Data saved successfully"}), 200

    except Exception as e:
        print(f"❌ BigQuery error: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "running"}), 200

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)