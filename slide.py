import os
from slide_gen.gen import *

current_dir = os.path.dirname(os.path.abspath(__file__))

# Generate the initial presentation
data_path = os.path.join(current_dir, "slide_gen/more-data-test.json")
with open(data_path, "r", encoding="utf-8") as f:
    data = json.load(f)
generate_presentation(data)

# Edit the presentation
# data_path = os.path.join(current_dir, "slide_gen/evaluation/json/demo.json")
# with open(data_path, "r", encoding="utf-8") as f:
#     data = json.load(f)
generate_presentation(data, edit=True)
