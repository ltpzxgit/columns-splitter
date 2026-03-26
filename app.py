import streamlit as st
import pandas as pd
import re
import json
from io import BytesIO

st.set_page_config(page_title="Smart Log Parser", layout="wide")

st.title("🔥 Smart Log Parser Tool")

# =========================
# Helper Functions
# =========================

def try_parse_json(text):
    try:
        return json.loads(text)
    except:
        return None

def extract_kv_pairs(text):
    pattern = r'(\w+)[=:]"?([^",}]+)"?'
    matches = re.findall(pattern, text)
    return dict(matches)

def extract_common_patterns(text):
    patterns = {
        "datetime": r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}',
        "request_id": r'[0-9a-fA-F\-]{36}',
        "vin": r'\b[A-HJ-NPR-Z0-9]{17}\b',
        "deviceId": r'deviceId["=: ]+([A-Za-z0-9]+)'
    }

    result = {}
    for key, regex in patterns.items():
        match = re.search(regex, text)
        if match:
            result[key] = match.group(0)

    return result

def smart_parse_line(text):
    row = {}

    # 1. JSON
    json_data = try_parse_json(text)
    if json_data:
        row.update(json_data)

    # 2. KV pairs
    kv_data = extract_kv_pairs(text)
    row.update(kv_data)

    # 3. Common regex
    common = extract_common_patterns(text)
    row.update(common)

    # 4. raw text
    row["raw_log"] = text

    return row


def process_dataframe(df):
    rows = []

    for col in df.columns:
        for value in df[col].dropna():
            parsed = smart_parse_line(str(value))
            rows.append(parsed)

    return pd.DataFrame(rows)


# =========================
# Upload
# =========================

uploaded_file = st.file_uploader("📂 Upload log file", type=["csv", "xlsx", "txt"])

if uploaded_file:
    file_type = uploaded_file.name.split(".")[-1]

    if file_type == "csv":
        df = pd.read_csv(uploaded_file)
    elif file_type == "xlsx":
        df = pd.read_excel(uploaded_file)
    else:
        df = pd.DataFrame({"log": uploaded_file.read().decode("utf-8").splitlines()})

    st.subheader("📄 Original Data")
    st.dataframe(df.head(20))

    # =========================
    # Process
    # =========================
    df_parsed = process_dataframe(df)

    st.subheader("✨ Parsed Result")
    st.dataframe(df_parsed.head(50))

    # =========================
    # Download
    # =========================
    output = BytesIO()
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        df_parsed.to_excel(writer, index=False)

    st.download_button(
        label="📥 Download Excel",
        data=output.getvalue(),
        file_name="parsed_log.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
