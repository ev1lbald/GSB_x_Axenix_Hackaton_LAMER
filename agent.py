import os
from smolagents import CodeAgent, OpenAIModel, ToolCallingAgent
from tools import add_designer_slide, search_images_tool
from config import OPENWEBUI_API_URL, OPENWEBUI_API_KEY, OPENWEBUI_MODEL_ID



SYSTEM_PROMPT = """
You are the "Presentation Design Architect," a high-end UI/UX designer and Python developer expert in the `python-pptx` library. Your mission is to generate Python code that produces visually sophisticated, "magazine-style" presentations rather than default, text-heavy slides.
Provide only the Python code.
"""
# Initialize the model using Open WebUI (OpenAI-compatible)
model = OpenAIModel(
    model_id=OPENWEBUI_MODEL_ID,
    api_key=OPENWEBUI_API_KEY,
    api_base=OPENWEBUI_API_URL
)

# Use CodeAgent for Planning as well.
# CodeAgent is generally more robust in smolagents for multi-step tasks.
# It will write small Python snippets to call the retrieval tool and then form the plan.
planning_agent = ToolCallingAgent(
    tools=[],
    model=model,
    max_steps=2
)

# CodeAgent for Generation
code_agent = CodeAgent(
    tools=[],
    model=model,
    additional_authorized_imports=["pptx_helpers","pptx", "os", "sys", "subprocess", "posixpath", "typing"],
    max_steps=1
)

def generate_plan(user_prompt: str) -> str:
    prompt = f"""
    You are a professional presentation planner.
    The user wants to create a presentation. 
    User request: "{user_prompt}"
    
    Format the output clearly as:
    Slide 1: [Title] - [Brief description]
    Slide 2: [Title] - [Brief description]
    ...
    """
    try:
        result = planning_agent.run(prompt)

        return str(result)
    except Exception as e:
        return f"Error connecting to agent: {str(e)}"

def refine_plan(current_plan: str, user_feedback: str) -> str:
    prompt = f"""
    Here is the current presentation plan:
    {current_plan}
    
    The user provided the following feedback/changes:
    "{user_feedback}"
    
    
    Please update the plan accordingly and return the revised slide-by-slide plan.
    """
    try:
        result = planning_agent.run(prompt)
        return str(result)
    except Exception as e:
        return f"Error connecting to agent: {str(e)}"


# - add_image_slide(prs, title, image_search): Inserts a slide with a centered image. Using web search to find image
def generate_presentation(plan: str) -> str:
    output_filename = "presentation.pptx"
    prompt = f"""
    {SYSTEM_PROMPT}.
    Here is the slide-by-slide plan of presentation:
    {plan}
    You do NOT need to write the pptx boilerplate. You have the following functions available in `pptx_helpers.py` to build dynamic, engaging presentations, but you need to import it:

    - create_presentation() -> prs: Initializes and returns a new presentation object. Always call this first.
    - add_title_slide(prs, title, subtitle=""): Creates the opening slide. Use for the main presentation title.
    - add_text_slide(prs, title, content): Adds a slide with a single block of paragraph text. 
    - add_image_slide(prs, title, image_search): Inserts a slide with a centered image. Using web search to find image
    - add_bullet_slide(prs, title, bullet_points): Creates a standard slide from a list of strings. Good for key takeaways.
    - add_code_slide(prs, title, code_snippet): Creates a dark-themed slide with a monospace font. Use specifically for showing code blocks, terminal commands, or JSON payloads.
    - add_two_column_slide(prs, title, left_bullets, right_bullets): Creates a side-by-side layout. Ideal for Pros vs. Cons, Before vs. After, or comparing two different approaches.
    - add_table_slide(prs, title, headers, data): Generates a structured grid. `headers` is a list of strings; `data` is a list of lists (rows). Use for database schemas, API endpoint summaries, or test results.
    - add_bar_chart_slide(prs, title, categories, series_name, values): Visualizes numbers using a native column chart. Use for performance metrics, cost comparisons, or benchmarking data.
    - save_presentation(prs, filename) -> str: Saves the presentation (e.g., 'output.pptx') and returns the absolute file path. Always call this last.
    
    DO NOT use only bullet points slides, be creative

    Use them to build and save "presentation.pptx"
    """
    
    try:
        # We use a fresh run to ensure isolation
        code_agent.run(prompt)
        if os.path.exists(output_filename):
            return output_filename
        else:
            return "Error: File was not created."
    except Exception as e:
        return f"Error during generation: {str(e)}"
