from slide_gen.helpers import *

company_name = "AT&T"
slide_data = {"title": "Revenue Trends", "table": {"headers": ["Segment", "2022 Revenue", "2023 Revenue", "Change"], "rows": [["Communications | Mobility", 4913, 6740, 1827], ["Communications | Business Wireline", 4468, 6745, 2277], ["Communications | Consumer Wireline", 3522, 6740, 3218], ["Latin America", 971, 1063, 92], ["Total Corporate and Other", 95, 108, 13]], "description": "Key revenue changes by AT&T segment between 2022 and 2023."}, "line_graph": {"X_axis_title": "Year", "Y_axis_title": "Total Segment Operating Revenues (Millions)", "X": [2020, 2021, 2022, 2023, 2024], "Y1": [27586, 27938, 28234, 28638, 28857], "Y2": [], "description": "Shows a slight increase in total operating revenue from 2024 to Q1 2025."}}
background_image = r'c:\Users\nerne\Documents\Nihal\College\UC Santa Cruz\Grad\Year 1\CSE 247\InsightDeck-Sigma\slide_gen\images\slide_8_bg.png'
primary_rgb = RGBColor(0, 163, 224)
accent_rgb = RGBColor(255, 255, 255)
primary_hex = '#00A3E0'
accent_hex = '#FFFFFF'
title_color = RGBColor(255, 255, 255)
body_color = RGBColor(0, 0, 0)

slide = prs.slides.add_slide(prs.slide_layouts[6])
slide.shapes.add_picture(background_image, 0, 0, width=prs.slide_width, height=prs.slide_height)
# Assuming the slide has already been created and the background image has been added

# Implementing the title banner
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

visuals = []

if "line_graph" in slide_data:
    x_labels = slide_data["line_graph"]["X"]
    y_vals = slide_data["line_graph"]["Y1"]
    fname = os.path.join("slide_gen", "images", "line_graph.png")
    generate_line_graph(x_labels, y_vals, primary_hex, fname)
    visuals.append(("image", fname))

if "table" in slide_data:
    visuals.append(("table", slide_data["table"]))

img_items = [v for v in visuals if v[0] == "image"]
img_shapes = []
table_data = next((v[1] for v in visuals if v[0] == "table"), None)

if len(img_items) == 1:
    if table_data:
        width = prs.slide_width * 0.7
        max_img_height = (prs.slide_height - Inches(3)) * 0.7
    else:
        width = prs.slide_width * 0.75
        max_img_height = prs.slide_height - Inches(2)

    left = int((prs.slide_width - width) / 2)
    top = Inches(1.3)

    pic = slide.shapes.add_picture(img_items[0][1], left=left, top=top)

    # Always scale to fit both width and height constraints
    scale = min(width / pic.width, max_img_height / pic.height)
    pic.width = int(pic.width * scale)
    pic.height = int(pic.height * scale)
    pic.left = max(0, int((prs.slide_width - pic.width) / 2))

    img_shapes.append(pic)
else:
    cols = min(2, len(img_items))
    rows = (len(img_items) + cols - 1) // cols
    cell_w = (prs.slide_width - Inches(4)) / cols  # Increase padding (e.g., subtract 3 inches instead of 1.3)
    cell_h = (prs.slide_height - Inches(4)) / rows

    for idx, (_, path) in enumerate(img_items):
        col = idx % cols
        row = idx // cols

        left = Inches(1.7) + col * (cell_w + Inches(0.5))  # Start from 1.5 inches
        top = Inches(1.3) + row * (cell_h + Inches(0.5))   # Slightly lower start if needed

        pic = slide.shapes.add_picture(path, left=left, top=top, width=cell_w)
        scale = min(cell_w / pic.width, cell_h / pic.height)
        pic.width = int(pic.width * scale)
        pic.height = int(pic.height * scale)
        img_shapes.append(pic)

if table_data:
    if img_shapes:
        max_bottom = max(s.top + s.height for s in img_shapes)
        top_offset = max_bottom + Inches(0.25)  # Ensure it is always below the chart

        tbl_w = prs.slide_width - Inches(3)
        tbl_left = Inches(1.5)
        available_height = prs.slide_height - top_offset - Inches(1)
        if available_height < Inches(1):
            available_height = Inches(1)  # Minimum safe height

        tbl_h = available_height

    else:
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

add_footer(slide, prs, company_name)