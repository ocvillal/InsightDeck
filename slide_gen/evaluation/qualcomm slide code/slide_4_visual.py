from slide_gen.helpers import *

company_name = "Qualcomm"
slide_data = {"title": "Products and Services", "table": {"headers": ["Product Category", "Three Months Ended March 30, 2025 (Millions)", "Six Months Ended March 24, 2024 (Millions)"], "rows": [["Handsets", "$14,503", "$6,180"], ["Automotive", "$1,920", "$603"], ["IoT", "$3,130", "$1,243"]], "description": ""}}
background_image = r'c:\Users\nerne\Documents\Nihal\College\UC Santa Cruz\Grad\Year 1\CSE 247\InsightDeck-Sigma\slide_gen\images\slide_3_bg.png'
primary_rgb = RGBColor(165, 0, 181)
accent_rgb = RGBColor(0, 191, 255)
primary_hex = '#A500B5'
accent_hex = '#00BFFF'
title_color = RGBColor(255, 255, 255)
body_color = RGBColor(0, 0, 0)

slide = prs.slides.add_slide(prs.slide_layouts[6])
slide.shapes.add_picture(background_image, 0, 0, width=prs.slide_width, height=prs.slide_height)
# Assuming the slide has already been created and background image has been added

# Set the company name for the footer
company_name = "Qualcomm"

# Prepare slide data
slide_data = {
    "title": "Products and Services",
    "table": {
        "headers": [
            "Product Category",
            "Three Months Ended March 30, 2025 (Millions)",
            "Six Months Ended March 24, 2024 (Millions)"
        ],
        "rows": [
            [
                "Handsets",
                "$14,503",
                "$6,180"
            ],
            [
                "Automotive",
                "$1,920",
                "$603"
            ],
            [
                "IoT",
                "$3,130",
                "$1,243"
            ]
        ],
        "description": ""
    }
}

# Implement the title banner
banner_width = prs.slide_width * 0.75  # 75% of slide width
banner_left = (prs.slide_width - banner_width) / 2

banner = slide.shapes.add_shape(
    MSO_SHAPE.ROUNDED_RECTANGLE,
    banner_left, Inches(0.3), banner_width, Inches(0.8)
)
banner.fill.solid()
banner.fill.fore_color.rgb = primary_rgb
banner.line.color.rgb = accent_rgb

tf = banner.text_frame
tf.clear()
p = tf.paragraphs[0]
p.text = slide_data["title"]
p.font.bold = True
p.font.size = Pt(32)
p.font.color.rgb = title_color
p.alignment = PP_ALIGN.CENTER

# Prepare visuals
visuals = []

# Add table data
visuals.append(("table", slide_data["table"]))

# Process visuals
img_items = [v for v in visuals if v[0] == "image"]
img_shapes = []
table_data = next((v[1] for v in visuals if v[0] == "table"), None)

if table_data:
    # Only table → centered and safer height
    tbl_w = prs.slide_width - Inches(3)
    tbl_left = Inches(1.5)
    tbl_h = Inches(3.5)
    top_offset = banner.top + banner.height + Inches(1)  # Give ample space below banner

    tbl = slide.shapes.add_table(
        len(table_data["rows"]) + 1,
        len(table_data["headers"]),
        tbl_left, top_offset,
        tbl_w, tbl_h
    ).table

    # Safe row height (slightly tighter but still readable)
    for row in tbl.rows:
        row.height = Inches(0.4)

        for j, h in enumerate(table_data["headers"]):
            cell = tbl.cell(0, j)
            cell.text = h
            p = cell.text_frame.paragraphs[0]
            p.font.bold = True
            p.font.size = Pt(14)
            p.alignment = PP_ALIGN.CENTER
        for i, row_vals in enumerate(table_data["rows"]):
            for j, val in enumerate(row_vals):
                cell = tbl.cell(i + 1, j)
                cell.text = str(val)
                p = cell.text_frame.paragraphs[0]
                p.font.size = Pt(12)
                p.alignment = PP_ALIGN.CENTER

# Add footer
add_footer(slide, prs, company_name)