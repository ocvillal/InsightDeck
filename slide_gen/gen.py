import glob
import json
import os
import shutil
from openai import OpenAI
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from pptx.dml.color import RGBColor
from slide_gen.helpers import *
from PIL import Image
from pptx.enum.shapes import MSO_SHAPE


load_dotenv()

# Get the API key
api_key = os.getenv("OPENAI_API_KEY")
# api_key = os.getenv("PERSONAL_OPENAI_KEY")
api_endpoint = "http://localhost:1234/v1"

# Initialize OpenAI client

# disable this to use local llm
client = OpenAI(api_key=api_key)
model = "gpt-4o-mini"

def get_brand_colors(company_name):
    """
    Given a company name, queries the LLM to generate three brand color hex codes (primary, accent, secondary) as a JSON object.
    """
    system_prompt = (
        "You are a branding assistant. For a given company name, output three hexadecimal color codes that best match its brand style:\n"
        "- primary_hex: the dominant brand color\n"
        "- accent_hex: a contrasting color used for accents\n"
        "- secondary_hex: optional, used for background or borders\n\n"
        "Format your response as a JSON object with keys: primary_hex, accent_hex, secondary_hex.\n"
        "Do not explain or add anything extra."
    )
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Company name: {company_name}"}
        ],
        temperature=0.2
    )
    json_str = response.choices[0].message.content.strip()
    return json.loads(json_str)



def get_slide_backgrounds(company_name, num_slides):
    """
    For a given company and number of slides, generates search queries for background images, downloads and darkens them, and returns their file paths.
    """
    current_dir = os.path.dirname(os.path.abspath(__file__))
    prompt = f"""
For the company "{company_name}", generate {num_slides} visually clean, high-quality image search queries.
STRICT RULES:
- The images should fit well as a background for an IPO slide.
- Each query must focus on relatively simple wallpapers or backgrounds related to "{company_name}".
- Only return queries that include keywords like "wallpaper" and that have "landscape" in the query. 
- Do NOT include people, humans, teams, meetings, or crowds.
- we should make sure that the images are in landscape so that they dont get stretched. can mention terms like "pc" or "landscape" in the query to ensure that
- Example queries:
  - "{company_name} desktop wallpaper"
  - "{company_name} landscape wallpaper"
  - "{company_name} official landscape wallpaper"
  - "{company_name} official desktop wallpaper"

Respond ONLY as a clean JSON list. Make sure there are no ```json ticks.
No explanations.
"""

    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": "You only output a clean JSON list of search queries. No explanations."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.2
    )

    response_text = response.choices[0].message.content.strip()
    if not response_text:
        raise ValueError("[ERROR] LLM returned an empty response when asked for background search queries.")

    # ✅ Remove triple backticks and clean the string
    if response_text.startswith("```"):
        response_text = response_text.strip("`").strip()
        if response_text.lower().startswith("json"):
            response_text = response_text[4:].strip()

    print(f"[DEBUG] Cleaned LLM response for background queries:\n{response_text}")

    queries = json.loads(response_text)

    slide_backgrounds = {}

    for idx, query in enumerate(queries):
        raw_basename = f"slide_{idx}_bg_raw"
        final_filename = os.path.join(current_dir, "images", f"slide_{idx}_bg.png")
        print(f"[PREP] Downloading background for slide {idx}: {query}")
        try:
            raw_file_path = download_top_image(query, raw_basename)  # ✅ Now returns actual path with extension

            # ✅ Open the downloaded file and blend with black overlay
            with Image.open(raw_file_path).convert("RGBA") as img:
                # Create a black overlay with 75% opacity
                black_layer = Image.new("RGBA", img.size, (0, 0, 0, int(255 * 0.5)))
                blended = Image.alpha_composite(img, black_layer)

                # Save the blended result as clean PNG
                blended.convert("RGB").save(final_filename, "PNG")

            os.remove(raw_file_path)  # ✅ Clean up
            slide_backgrounds[idx] = final_filename
            print(f"[OK] Saved darkened background to {final_filename}")

        except Exception as e:
            print(f"[WARNING] Failed to download background for slide {idx}: {e}")



    return slide_backgrounds

def edit_presentation(data, company_name):
    """
    Edits an existing presentation by updating slide content and/or applying visual customizations, then rebuilds and saves the presentation.
    """
    import re

    current_dir = os.path.dirname(os.path.abspath(__file__))

    slides = data["slides"]
    for idx, slide in enumerate(slides):
        has_customization = "customization" in slide
        has_edit_content = "edit_content" in slide

        if not has_customization and not has_edit_content:
            continue

        py_files = [f for f in os.listdir(os.path.join(current_dir, "slide_code")) if f.startswith(f"slide_{idx+1}_")]
        if not py_files:
            print(f"⚠️ Slide {idx+1} not found. Skipping.")
            continue

        filename = os.path.join(current_dir, "slide_code", py_files[0])
        with open(filename, "r", encoding="utf-8") as f:
            code = f.read()

        # ✏️ Replace slide_data if edit_content is set
        if has_edit_content:
            new_slide_data = json.dumps({
                k: v for k, v in slide.items()
                if k not in ["customization", "edit_content"]
            }, indent=2)

            pattern = r"(slide_data\s*=\s*)(\{.*?\})(\n)"
            updated_code = re.sub(
                pattern,
                rf"\1{new_slide_data}\3",
                code,
                flags=re.DOTALL
            )

            if code == updated_code:
                print(f"⚠️ Could not find slide_data block to replace in slide {idx+1}.")
            else:
                code = updated_code
                print(f"✏️ Replaced slide_data in slide {idx+1} with updated content from JSON")

        # 🎨 Apply LLM visual customization
        if has_customization:
            prompt = get_edit_prompt(code, slide["customization"])

            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": "You return full modified Python code only. No markdown, no explanation."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.2
            )

            code = response.choices[0].message.content.strip()
            if "```" in code:
                code = code.split("```")[1].strip()
            print(f"🎨 Applied customization edits to slide {idx+1}")

        # 💾 Save modified code
        with open(filename, "w", encoding="utf-8") as f:
            f.write(code)
        print(f"✅ Final version of slide {idx+1} saved.")

    # 🛠 Rebuild the deck
    current_dir = os.path.dirname(os.path.abspath(__file__))
    exec_globals = {}
    exec("from pptx import Presentation\nfrom pptx.util import Inches\nprs = Presentation()\nprs.slide_width = Inches(13.33)\nprs.slide_height = Inches(7.5)\n", exec_globals)
    create_overlay(exec_globals["prs"], os.path.join(current_dir, "images", "overlay_card.png"))

    for file in sorted(os.path.join(current_dir, "slide_code")):
        if file.endswith(".py") and file.startswith("slide_"):
            path = os.path.join("slide_code", file)
            with open(path, "r", encoding="utf-8") as f:
                code = f.read()
            try:
                exec(code, exec_globals)
                print(f"✅ Executed {file}")
            except Exception as e:
                print(f"❌ Error executing {file}: {e}")

    output_path = os.path.join(current_dir, "output", f"{company_name}_output.pptx")
    exec_globals["prs"].save(output_path)
    print(f"\n💾 Saved edited presentation to '{output_path}'")


def generate_presentation(data, edit=False):
    """
    Main entry point for generating a presentation. Handles brand color/background retrieval, slide generation, and optionally editing mode.
    """
    current_dir = os.path.dirname(os.path.abspath(__file__))
    
    print(f"\n[1] Starting slide-by-slide generation using {model}...")
    output_dir = os.path.join(current_dir, "output")
    images_dir = os.path.join(current_dir, "images")
    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(images_dir, exist_ok=True)


    slide_backgrounds = get_slide_backgrounds(data["company_name"], len(data["slides"]))


    global exec_globals
    exec_globals = {}
    exec("from pptx import Presentation\nfrom pptx.util import Inches\nprs = Presentation()\nprs.slide_width = Inches(13.33)\nprs.slide_height = Inches(7.5)\n", exec_globals)

    create_overlay(exec_globals["prs"], os.path.join(current_dir, "images", "overlay_card.png"))


    company_name = data["company_name"]
    slides = data["slides"]
    
    if edit:
        edit_presentation(data, company_name)
        return

    # 🔮 Get brand colors
    brand_colors = get_brand_colors(company_name)
    primary_hex = brand_colors["primary_hex"]
    accent_hex = brand_colors["accent_hex"]
    secondary_hex = brand_colors.get("secondary_hex", "#666666")

    primary_rgb = hex_to_rgb(primary_hex)
    accent_rgb = hex_to_rgb(accent_hex)

    for idx, slide_data in enumerate(slides):
        base_title = slide_data["title"]
        visual_keys = ["line_graph", "bar_graph", "table"]
        has_bullets = "bullet_points" in slide_data and slide_data["bullet_points"]
        has_visuals = any(k in slide_data for k in visual_keys)

        slide_background_path = slide_backgrounds.get(idx, None)

        if idx == 0 and not has_bullets and not has_visuals:
            print(f"\n🟩 Generating TITLE slide: {base_title}")
            title_prompt_obj = {
                "company_name": company_name,
                "slide_index": idx,
                "slide_data": {"title": base_title},
                "background_image": slide_background_path 
            }
            system_prompt = get_system_prompt("title")
            generate_and_run_slide(
                title_prompt_obj, idx, system_prompt, suffix="title",
                primary_rgb=primary_rgb, accent_rgb=accent_rgb,
                primary_hex=primary_hex, accent_hex=accent_hex
            )
            continue

        if has_bullets:
            print(f"\n📄 Generating BULLET slide for: {base_title}")
            bullet_prompt_obj = {
                "company_name": company_name,
                "slide_index": idx,
                "slide_data": {
                    "title": base_title,
                    "bullet_points": slide_data["bullet_points"]
                },
                "background_image": slide_background_path  # 
            }
            system_prompt = get_system_prompt("bullet")
            generate_and_run_slide(
                bullet_prompt_obj, idx, system_prompt, suffix="bullet",
                primary_rgb=primary_rgb, accent_rgb=accent_rgb,
                primary_hex=primary_hex, accent_hex=accent_hex
            )

        if has_visuals:
            print(f"\n📊 Generating VISUAL slide for: {base_title}")
            visual_prompt_obj = {
                "company_name": company_name,
                "slide_index": idx,
                "slide_data": {
                    "title": base_title,
                    **{k: v for k, v in slide_data.items() if k in visual_keys}
                },
                "background_image": slide_background_path  # ✅ added here
            }
            system_prompt = get_system_prompt("visual")
            generate_and_run_slide(
                visual_prompt_obj, idx, system_prompt, suffix="visual",
                primary_rgb=primary_rgb, accent_rgb=accent_rgb,
                primary_hex=primary_hex, accent_hex=accent_hex
            )


    output_path = os.path.join(output_dir, f"{company_name}_output.pptx")
    exec_globals["prs"].save(output_path)
    print(f"\n✅ Saved final presentation to '{output_path}'")

    # ➡️ Move slide code files into slide_code folder
    slide_code_dir = os.path.join(current_dir, "slide_code")
    os.makedirs(slide_code_dir, exist_ok=True)
    for slide_file in glob.glob("slide_*.py"):
        shutil.move(slide_file, os.path.join(slide_code_dir, slide_file))
    print(f"💾 Moved slide code files to '{slide_code_dir}'")


def generate_and_run_slide(prompt_obj, index, system_prompt, suffix="",
                           primary_rgb=None, accent_rgb=None,
                           primary_hex=None, accent_hex=None):
    """
    Generates Python code for a slide using the LLM, saves and executes it to add the slide to the presentation.
    """
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Slide generation request:\n{json.dumps(prompt_obj, indent=2)}"}
        ],
        temperature=0.2
    )

    code = response.choices[0].message.content.strip()
    if "```python" in code:
        code = code.split("```python")[1].split("```")[0]
    elif "```" in code:
        code = code.split("```")[1]

    shared_imports = "from slide_gen.helpers import *\n"

    header = (
        shared_imports +
        f"\ncompany_name = {json.dumps(prompt_obj['company_name'])}\n" +
        f"slide_data = {json.dumps(prompt_obj['slide_data'])}\n" +
        f"background_image = r'{prompt_obj.get('background_image', '')}'\n" +
        f"primary_rgb = RGBColor({primary_rgb[0]}, {primary_rgb[1]}, {primary_rgb[2]})\n"
        f"accent_rgb = RGBColor({accent_rgb[0]}, {accent_rgb[1]}, {accent_rgb[2]})\n"
        f"primary_hex = '{primary_hex}'\n"
        f"accent_hex = '{accent_hex}'\n"
        f"title_color = RGBColor(255, 255, 255)\n"
        f"body_color = RGBColor(0, 0, 0)\n"
        f"\nslide = prs.slides.add_slide(prs.slide_layouts[6])\n"
        f"slide.shapes.add_picture(background_image, 0, 0, width=prs.slide_width, height=prs.slide_height)\n"
    )

    wrapped_code = header + code.strip()
    filename = f"slide_{index + 1}_{suffix}.py"

    with open(filename, "w", encoding="utf-8") as f:
        f.write(wrapped_code)
    print(f"💾 Saved slide code to {filename}")

    try:
        exec(wrapped_code, exec_globals)
    except Exception as e:
        print(f"❌ Failed to execute {filename}: {e}")






"""
 TODO:
 - Make a default black/white themed slide set in addition to the company specific slides ✅
    + restore this for the new slide by slide gen
 - create an edit mode where the user can edit the slides in the pptx file.✅
 - Look into dynamically inserting relevant images into slides.
    - maybe even generate components such as background images or other elements ✅
 - More styling elements. research this.
 - Use plotly graphs.
 - Make tables prettier. Make their color consistent with rest of theme (blue default rn) 
""" 