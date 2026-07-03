from pptx.util import Inches, Pt
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw
import os
import requests
from bs4 import BeautifulSoup
from urllib.parse import quote_plus
from io import BytesIO

def download_top_image(query, filename='output', min_width=300, min_height=300):
    """
    Searches Bing Images for the given query, downloads the first suitable image (meeting min size), and saves it locally. Returns the file path.
    """
    current_dir = os.path.dirname(os.path.abspath(__file__))
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
    }

    search_url = f"https://www.bing.com/images/search?q={quote_plus(query)}&form=HDRSC2"

    response = requests.get(search_url, headers=headers)
    if response.status_code != 200:
        raise Exception(f"Failed to fetch search results: {response.status_code}")

    soup = BeautifulSoup(response.text, "html.parser")
    image_elements = soup.find_all("a", class_="iusc")

    for image_element in image_elements:
        try:
            m = eval(image_element.get("m"))
            image_url = m["murl"]
            # print(image_url)
            img_response = requests.get(image_url, headers=headers, timeout=10)
            img = Image.open(BytesIO(img_response.content))

            if img.width >= min_width and img.height >= min_height:
                ext = img.format.lower()  # Detect actual format like 'jpeg', 'png'
                
                full_filename = os.path.join(current_dir, "images", f"{filename}.{ext}")
                # os.makedirs(os.path.dirname(full_filename), exist_ok=True)
                img.save(full_filename)
                print(f"Image saved as {full_filename}")
                return full_filename  # ✅ Return the actual saved path
        except Exception as e:
            print(f"Exception: {e}")
            continue

    raise Exception("No suitable image found.")

def add_footer(slide, prs, company_name):
    """
    Adds a footer textbox with the company name to the given slide in the presentation.
    """
    footer = slide.shapes.add_textbox(
        Inches(0.5), prs.slide_height - Inches(0.2),
        prs.slide_width - Inches(1), Inches(0.3)
    )
    footer_tf = footer.text_frame
    footer_tf.clear()
    p = footer_tf.paragraphs[0]
    p.text = f"{company_name}"
    p.font.size = Pt(10)
    p.font.color.rgb = RGBColor(100, 100, 100)
    p.alignment = PP_ALIGN.RIGHT

def generate_line_graph(x_labels, y_vals, primary_hex, output_filename):
    """
    Generates and saves a line graph image using the provided labels, values, and color.
    """
    fig, ax = plt.subplots()
    fig.patch.set_facecolor((235/255, 236/255, 240/255))
    ax.set_facecolor((235/255, 236/255, 240/255))
    ax.plot(x_labels, y_vals, color=primary_hex)

    total = len(x_labels)
    if total > 10:
        step = max(1, total // 10)
        pos = list(range(0, total, step))
        ax.set_xticks(pos)
        ax.set_xticklabels([x_labels[i] for i in pos], rotation=45, ha="right")

    plt.tight_layout()
    fig.savefig(output_filename)
    plt.close(fig)

def generate_bar_graph(x_labels, y_vals, primary_hex, output_filename):
    """
    Generates and saves a bar graph image using the provided labels, values, and color.
    """
    fig, ax = plt.subplots()
    fig.patch.set_facecolor((235/255, 236/255, 240/255))
    ax.set_facecolor((235/255, 236/255, 240/255))
    ax.bar(x_labels, y_vals, color=primary_hex)

    total = len(x_labels)
    if total > 10:
        step = max(1, total // 10)
        pos = list(range(0, total, step))
        ax.set_xticks(pos)
        ax.set_xticklabels([x_labels[i] for i in pos], rotation=45, ha="right")

    plt.tight_layout()
    fig.savefig(output_filename)
    plt.close(fig)

def get_relevant_image(slide_data, mode="search", query_override=None):
    """
    Retrieves a relevant image for the slide, either by searching or (optionally) generating, based on the slide data or a custom query.
    """
    query = query_override or f"{slide_data['title']} illustration"
    
    if mode == "search":
        print(f"[IMAGE SEARCH] Searching for image with query: {query}")
        return download_top_image(query, filename="slide_image")
    
    # elif mode == "gen":
    #     print(f"[IMAGE GEN] Generating image with prompt: {query}")
    #     return generate_image_with_dalle(query, filename="slide_image.png")  # Placeholder if we decide to use dalle for image generation
    
    else:
        raise ValueError(f"Unknown image mode: {mode}")


def create_overlay(prs, save_as="overlay_card.png"):
    """
    Creates and saves a black translucent rounded rectangle overlay image matching the slide size.
    """
    prs_width = prs.slide_width
    prs_height = prs.slide_height

    left = int(Inches(0.45).pt)
    top = int(Inches(1.5).pt)
    width = int(prs_width.pt - Inches(0.9).pt)
    height = int(prs_height.pt - Inches(2.3).pt)
    radius = 30

    img = Image.new("RGBA", (int(prs_width.pt), int(prs_height.pt)), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    rect_coords = [left, top, left + width, top + height]
    draw.rounded_rectangle(rect_coords, radius=radius, fill=(0, 0, 0, 120))

    img.save(save_as)
    print(f"[OK] Saved overlay as {save_as}")
    return save_as

# had to hardcode slide_gen as current dir for now
def add_black_overlay_with_border(slide, prs, overlay_path=os.path.join("slide_gen", "images", "overlay_card.png")):
    """
    Adds a prepared translucent overlay image over the slide.
    """
    slide.shapes.add_picture(overlay_path, 0, 0, width=prs.slide_width, height=prs.slide_height)

def hex_to_rgb(h):
    """
    Converts a hex color string to an RGBColor object.
    """
    h = h.lstrip('#')
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))



def get_system_prompt(slide_type):
    """
    Loads and returns the system prompt text for the given slide type from the prompts directory.
    """
    current_dir = os.path.dirname(os.path.abspath(__file__))
    prompt_file = os.path.join(current_dir, "prompts", f"system_prompt_{slide_type}.txt")
    with open(prompt_file, "r", encoding="utf-8") as f:
        return f.read()

def get_edit_prompt(slide_code, instruction):
    """
    Returns a prompt instructing the LLM to edit the given slide code according to the provided instruction.
    """
    return f"""You are an assistant that modifies Python code for PowerPoint slide generation.

Here is the existing code for the slide:

```python
{slide_code}
```

Your task is to apply this instruction to the code:
\"\"\"{instruction}\"\"\"

Important rules:
- Modify ONLY the parts of the code that are relevant to the instruction.
- Keep the rest of the code exactly as-is.
- Return the ENTIRE updated code file, not just a code snippet.
- Do NOT add or remove imports unless explicitly instructed.
- Do NOT return explanations or markdown formatting — return only the raw Python code.
- Do NOT redefine or modify variables that are already injected
"""

