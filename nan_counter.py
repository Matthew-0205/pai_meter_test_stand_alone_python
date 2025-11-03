import pandas as pd
import ast

# === Config ===
file_path = "combined_output.csv"   # path to your CSV
out_msgid_csv = "msgid_nan_analysis.csv"
out_meter_csv = "msgid_meter_nan_detail.csv"
out_meter_agg_csv = "meter_aggregate_nan.csv"
TOP_N = 10

# === Helpers ===
def safe_parse(val):
    """Safely parse the meters column which is a string representation of a list of dicts."""
    try:
        return ast.literal_eval(val)
    except Exception:
        return []

def count_nans_in_meter(meter):
    """
    Count 'total' measurement fields and 'nan' occurrences for a single meter dict.
    - Skips keys that are IDs/labels (ID, meter_type).
    - Counts top-level numeric/measurement keys and each numeric field inside channels (skips channel.ID).
    Returns (meter_id, meter_total_values, meter_nan_count).
    """
    meter_id = meter.get("ID") or meter.get("id") or "unknown"
    total = 0
    nan = 0

    # Top-level keys except ID/meter_type/channels
    for k, v in meter.items():
        if k in ("ID", "id", "meter_type", "channels"):
            continue
        total += 1
        if str(v).lower() == "nan":
            nan += 1

    # Channels: each channel is a dict with its own keys; skip channel 'ID'
    for ch in meter.get("channels", []):
        if not isinstance(ch, dict):
            continue
        for ck, cv in ch.items():
            if ck in ("ID", "id"):
                continue
            total += 1
            if str(cv).lower() == "nan":
                nan += 1

    return meter_id, total, nan

# === Load data ===
df = pd.read_csv(file_path, dtype={"MsgID": str})  # ensure MsgID stays string

# Prepare accumulators
per_meter_rows = []   # rows: MsgID, meter_id, meter_total_values, meter_nan_count
per_msg_rows = []     # rows: MsgID, total_values, nan_count, has_nan

# Process each row (each log entry)
for _, row in df.iterrows():
    msgid = row.get("MsgID")
    meters_list = safe_parse(row.get("meters", "[]"))

    row_total = 0
    row_nan = 0

    for m in meters_list:
        meter_id, m_total, m_nan = count_nans_in_meter(m)
        per_meter_rows.append({
            "MsgID": msgid,
            "meter_id": meter_id,
            "meter_total_values": m_total,
            "meter_nan_count": m_nan
        })
        row_total += m_total
        row_nan += m_nan

    per_msg_rows.append({
        "MsgID": msgid,
        "total_values": row_total,
        "nan_count": row_nan,
        "has_nan": row_nan > 0
    })

# Build DataFrames
df_msg = pd.DataFrame(per_msg_rows)
df_meter = pd.DataFrame(per_meter_rows)

# Aggregate by MsgID (in case the same MsgID appears multiple times, we sum counts)
msgid_summary = df_msg.groupby("MsgID", as_index=False).agg({
    "total_values": "sum",
    "nan_count": "sum",
    "has_nan": "max"   # True if any row for this MsgID had nan
})

# Aggregate per meter_id across the dataset (useful to find which meter IDs fail most)
meter_agg = df_meter.groupby("meter_id", as_index=False).agg({
    "meter_total_values": "sum",
    "meter_nan_count": "sum"
})
meter_agg["percent_nan"] = meter_agg["meter_nan_count"] / meter_agg["meter_total_values"] * 100
meter_agg = meter_agg.sort_values("meter_nan_count", ascending=False)

# Overall statistics
total_msgid_rows = msgid_summary.shape[0]
total_nan_points = int(msgid_summary["nan_count"].sum())  # sum of nan counts across MsgIDs
rows_with_nan = int(msgid_summary["has_nan"].sum())
percentage_rows_with_nan = rows_with_nan / total_msgid_rows * 100 if total_msgid_rows else 0.0

# Save outputs
msgid_summary.to_csv(out_msgid_csv, index=False)
df_meter.to_csv(out_meter_csv, index=False)
meter_agg.to_csv(out_meter_agg_csv, index=False)

# Print summary and top N
print("=== Overall Summary ===")
print(f"Total unique MsgIDs (rows): {total_msgid_rows}")
print(f"Total 'nan' points (summed across meters): {total_nan_points}")
print(f"Rows (MsgIDs) with at least one 'nan': {rows_with_nan}")
print(f"Percentage of MsgIDs with 'nan': {percentage_rows_with_nan:.2f}%")
print()

print(f"Top {TOP_N} MsgIDs by 'nan' count:")
print(msgid_summary.sort_values("nan_count", ascending=False).head(TOP_N)[["MsgID","nan_count","total_values","has_nan"]].to_string(index=False))
print()

print(f"Top {TOP_N} meter IDs by total 'nan' (aggregated across dataset):")
print(meter_agg.head(TOP_N)[["meter_id","meter_nan_count","meter_total_values","percent_nan"]].to_string(index=False))

print()
print("Saved files:")
print(f" - Per-MsgID summary: {out_msgid_csv}")
print(f" - Per-MsgID per-meter detail: {out_meter_csv}")
print(f" - Meter aggregate stats: {out_meter_agg_csv}")
