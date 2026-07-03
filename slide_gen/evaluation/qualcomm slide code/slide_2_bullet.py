from slide_gen.helpers import *

company_name = "Qualcomm"
slide_data = {"title": "Executive Summary", "bullet_points": ["Qualcomm achieved a consistent 17% revenue growth over the last three fiscal years, based on Q2 2025 performance compared to Q2 2024 and the first six months of 2025 compared to the first six months of 2024.", "Qualcomm\u2019s strategy focuses on expanding its presence in enterprise cloud computing, primarily through Salesforce Platform deployments driven by recent acquisitions totaling approximately $4.9 billion in strategic investments."]}
background_image = r'c:\Users\nerne\Documents\Nihal\College\UC Santa Cruz\Grad\Year 1\CSE 247\InsightDeck-Sigma\slide_gen\images\slide_1_bg.png'
primary_rgb = RGBColor(165, 0, 181)
accent_rgb = RGBColor(0, 191, 255)
primary_hex = '#A500B5'
accent_hex = '#00BFFF'
title_color = RGBColor(255, 255, 255)
body_color = RGBColor(0, 0, 0)

slide = prs.slides.add_slide(prs.slide_layouts[6])
slide.shapes.add_picture(background_image, 0, 0, width=prs.slide_width, height=prs.slide_height)
# Assuming the slide object and prs are already defined and initialized

# Set the company name and slide data
company_name = "Qualcomm"
slide_data = {
    "title": "Executive Summary",
    "bullet_points": [
        "Qualcomm achieved a consistent 17% revenue growth over the last three fiscal years, based on Q2 2025 performance compared to Q2 2024 and the first six months of 2025 compared to the first six months of 2024.",
        "Qualcomm’s strategy focuses on expanding its presence in enterprise cloud computing, primarily through Salesforce Platform deployments driven by recent acquisitions totaling approximately $4.9 billion in strategic investments."
    ]
}
background_image = "c:\\Users\\nerne\\Documents\\Nihal\\College\\UC Santa Cruz\\Grad\\Year 1\\CSE 247\\InsightDeck-Sigma\\slide_gen\\images\\slide_1_bg.png"

# Create the bullet slide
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

add_black_overlay_with_border(slide, prs)

text_box = slide.shapes.add_textbox(
    Inches(0.65), Inches(1.8),
    prs.slide_width - Inches(1.3), prs.slide_height - Inches(2.5)
)
body = text_box.text_frame
body.clear()
body.word_wrap = True

pts = slide_data.get("bullet_points", [])
if pts:
    p2 = body.paragraphs[0]
    p2.text = u"▹ " + pts[0]
    p2.level = 0
    p2.font.name = 'Segoe UI'
    p2.font.size = Pt(22)
    p2.font.bold = True
    p2.font.color.rgb = RGBColor(255, 255, 255)
    p2.space_before = Pt(6)
    p2.space_after = Pt(10)
    p2.line_spacing = Pt(28)

    for pt in pts[1:]:
        p = body.add_paragraph()
        p.text = u"▹ " + pt
        p.level = 0
        p.font.name = 'Segoe UI'
        p.font.size = Pt(22)
        p.font.bold = True
        p.font.color.rgb = RGBColor(255, 255, 255)
        p.space_before = Pt(6)
        p.space_after = Pt(10)
        p.line_spacing = Pt(28)

add_footer(slide, prs, company_name)