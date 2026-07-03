from slide_gen.helpers import *

company_name = "Qualcomm"
slide_data = {"title": "Qualcomm"}
background_image = r'c:\Users\nerne\Documents\Nihal\College\UC Santa Cruz\Grad\Year 1\CSE 247\InsightDeck-Sigma\slide_gen\images\slide_0_bg.png'
primary_rgb = RGBColor(165, 0, 181)
accent_rgb = RGBColor(0, 191, 255)
primary_hex = '#A500B5'
accent_hex = '#00BFFF'
title_color = RGBColor(255, 255, 255)
body_color = RGBColor(0, 0, 0)

slide = prs.slides.add_slide(prs.slide_layouts[6])
slide.shapes.add_picture(background_image, 0, 0, width=prs.slide_width, height=prs.slide_height)
# Set the background color for the title slide
slide.background.fill.solid()
slide.background.fill.fore_color.rgb = primary_rgb

# Add the logo to the slide
logo_path = download_top_image(
    f"{company_name} white logo png", filename="logo"
)
logo = slide.shapes.add_picture(
    logo_path,
    left=0, top=0,
    width=prs.slide_width * 0.4
)

# Scale the logo to fit the slide
scale = min(
    (prs.slide_width * 0.6) / logo.width,
    (prs.slide_height * 0.6) / logo.height
)
logo.width = int(logo.width * scale)
logo.height = int(logo.height * scale)
logo.left = int((prs.slide_width - logo.width) / 2)
logo.top  = int((prs.slide_height - logo.height) / 2)

# Add footer to the slide
add_footer(slide, prs, company_name)