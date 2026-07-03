import re
import json
import os

def extract_number_pair(label, text, is_float=False):
    pattern = rf"{label}.*?\$?\s*([0-9,]+\.\d+|[0-9,]+).*?\$?\s*([0-9,]+\.\d+|[0-9,]+)"
    match = re.search(pattern, text, flags=re.IGNORECASE | re.DOTALL)
    if match:
        v1 = float(match.group(1).replace(",", ""))
        v2 = float(match.group(2).replace(",", ""))
        if not is_float:
            v1, v2 = int(v1), int(v2)
        return v1, v2
    return None, None

def extract_percentage_pair(label, text):
    pattern = rf"{label}.*?([0-9]+\.[0-9]+)%.*?([0-9]+\.[0-9]+)%"
    match = re.search(pattern, text, flags=re.IGNORECASE | re.DOTALL)
    if match:
        return float(match.group(1)), float(match.group(2))
    return None, None

def extract_financials_from_txt(filepath):
    with open(filepath, "r", encoding="utf-8") as file:
        text = file.read()

    def make_entry(label, val_2025, val_2024):
        if val_2025 is None or val_2024 is None:
            return None
        return {
            "label": label,
            "Q1 2025": val_2025,
            "Q1 2024": val_2024,
            "Difference": round(val_2025 - val_2024, 2)
        }

    items = [
        ("Total Net Sales", "Total net sales"),
        ("Net Income", "Net income"),
        ("Operating Income", "Operating income"),
        ("Gross Margin", "Gross margin"),
        ("Comprehensive Income", "Total comprehensive income"),
        ("R&D Expense", "Research and development"),
        ("SG&A Expense", "Selling, general and administrative"),
    ]

    financial_entries = []
    for label, raw_label in items:
        v_2025, v_2024 = extract_number_pair(raw_label, text)
        entry = make_entry(label, v_2025, v_2024)
        if entry:
            financial_entries.append(entry)

    # EPS (float)
    eps_2025, eps_2024 = extract_number_pair("Diluted", text, is_float=True)
    entry = make_entry("Diluted EPS", eps_2025, eps_2024)
    if entry:
        financial_entries.append(entry)

    # Gross Margin %
    gm_2025, gm_2024 = extract_percentage_pair("Total gross margin percentage", text)
    entry = make_entry("Gross Margin %", gm_2025, gm_2024)
    if entry:
        financial_entries.append(entry)

    # Company info (static metadata)
    company_name = re.search(r"COMPANY CONFORMED NAME:\s+(.*)", text)
    sic_info = re.search(r"STANDARD INDUSTRIAL CLASSIFICATION:\s+(.*)", text)

    metadata = [
        {"label": "Company Name", "value": company_name.group(1).strip() if company_name else "Unknown"},
        {"label": "Standard Industrial Classification", "value": sic_info.group(1).strip() if sic_info else "Unknown"}
    ]

    # Final output
    output = metadata + financial_entries

    base_name = os.path.splitext(os.path.basename(filepath))[0]
    json_path = os.path.join(os.getcwd(), f"{base_name}.json")

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=4)

    print(f"✅ Extracted comparison saved to {json_path}")
    return output