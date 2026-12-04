"""Printable farm decision-support report (Markdown)."""
from datetime import datetime


def build_report(farm, ha, days, stage, soil_df=None, score=None, recs=None, fertility=None, alerts=None, soil_prediction=None):
    lines = [
        f"# Smart Farm Report - {farm['farm_name']}",
        f"_Generated {datetime.now():%d %b %Y, %H:%M}_", "",
        "## Farm profile",
        f"- Farmer: {farm['farmer_name']}",
        f"- Location: {farm['location']}, {farm['district']}, {farm['state']}",
        f"- Area: {farm['land_area']} {farm['area_unit']} ({ha:.2f} ha)",
        f"- Soil type: {farm['soil_type']}",
        f"- Crop: {farm['crop']} - day {days} ({stage})",
        f"- Irrigation: {farm['irrigation_method']} ({farm['water_source']})", "",
    ]
    if soil_prediction:
        lines += ["## AI soil fertility estimate",
                  f"- Model output: **{soil_prediction[0]}**",
                  "- This is an uncalibrated classifier estimate, not a laboratory diagnosis or probability of soil fertility.", ""]
    if soil_df is not None:
        lines += ["## Soil screening",
                  f"- Rule-based summary: **{fertility}**",
                  f"- Screening index: **{score}/100** (not an official Soil Health Card grade)", "",
                  "| Parameter | Value | Rating |", "|---|---:|---|"]
        lines += [f"| {row.Parameter} | {row.Value:g} {row.Unit} | {row.Status} |"
                  for row in soil_df.itertuples()]
        lines.append("")
        if recs is not None and len(recs):
            lines += ["### Follow-up actions", "| Priority | Finding | Suggested next step |", "|---|---|---|"]
            lines += [f"| {row['Priority']} | {row['Finding']} | {row['Suggested next step']} |"
                      for _, row in recs.iterrows()]
            lines.append("")
    if alerts:
        lines += ["## Weather alerts (next 7 days)"] + [f"- {message}" for _, message in alerts] + [""]
    if farm.get("journal"):
        lines += ["## Recent field journal"]
        for entry in farm["journal"][:10]:
            suffix = f" — {entry.get('quantity')}" if entry.get("quantity") else ""
            detail = f": {entry.get('notes')}" if entry.get("notes") else ""
            lines.append(f"- {entry.get('date')} · {entry.get('activity')}{suffix}{detail}")
        lines.append("")
    lines.append("_Decision support only. Confirm soil and crop-management actions with your local KVK / agriculture officer._")
    return "\n".join(lines)
