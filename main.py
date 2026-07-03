import orchestra.magick as magick
from orchestra.orchestra import Orchestra

def main():
    company_name = input("What company would you like to create a presentation for?: ")
    num_slides = int(input("How many slides would you like your presentation to have?: "))
    print("Loading...")
    
    mag = magick.Magick(
        company_name=company_name,
        num_slides=num_slides,
        local=True,
        criteria_prompt="orchestra/criteria.txt",
        intent_prompt="orchestra/analyze_intent.txt",
        min_slide_score=8.0,
        search_agent_run_method=None
    )
    orch = Orchestra(company_name, "", num_slides)
    
    slide_titles = orch.ask_for_slide_titles()
    slide_titles = mag.verify_slides(slide_titles)
    magick.main(company_name, slide_titles) # can add optional parameters min_completeness and min_steps

if __name__ == "__main__":
    main()