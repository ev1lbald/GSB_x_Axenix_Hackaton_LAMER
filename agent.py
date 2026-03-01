import os
import re
import pptx_helpers
from smolagents import CodeAgent, OpenAIModel, ToolCallingAgent
from tools import web_search
from config import OPENWEBUI_API_URL, OPENWEBUI_API_KEY, OPENWEBUI_MODEL_ID
from markitdown import MarkItDown

# Initialize MarkItDown
md = MarkItDown()

SYSTEM_PROMPT = """
You are the "Presentation Design Architect," a high-end UI/UX designer and Python developer expert in the `python-pptx` library. Your mission is to generate Python code that produces visually sophisticated, "magazine-style" presentations rather than default, text-heavy slides.
Provide only the Python code.
"""
# Initialize the model using Open WebUI (OpenAI-compatible)
model = OpenAIModel(
    model_id=OPENWEBUI_MODEL_ID,
    api_key=OPENWEBUI_API_KEY,
    api_base=OPENWEBUI_API_URL,

)

# Use CodeAgent for Planning as well.
# CodeAgent is generally more robust in smolagents for multi-step tasks.
# It will write small Python snippets to call the retrieval tool and then form the plan.
planning_agent = ToolCallingAgent(
    tools=[web_search],
    model=model,
    max_steps=20
)

# CodeAgent for Generation
code_agent = CodeAgent(
    tools=[],
    model=model,
    additional_authorized_imports=["pptx_helpers","pptx", "os", "sys", "subprocess", "posixpath", "typing"],
    max_steps=1
)

def generate_plan(user_prompt: str, file_path: str = None, max_retries: int = 5) -> str:
    context = ""
    if file_path:
        try:
            result = md.convert(file_path)
            context = f"\n\nAdditional context from uploaded file:\n{result.text_content}\n"
        except Exception as e:
            context = f"\n\n(Error reading uploaded file: {str(e)})\n"

    base_prompt = f"""
    CRITICAL TOOL CALLING INSTRUCTIONS:
    You MUST NOT output just the arguments (e.g., {{"query": "search term"}}).
    You MUST wrap your tool calls in the exact JSON structure below, including the 'name' key:
    [
     {{
        "name": "the_exact_tool_name",
        "arguments": {{
          "query": "your search term here"
        }}
      }}
    ]
    Failure to include the 'name' key will cause a system crash.
    
    
    You are a professional presentation planner.
    The user wants to create a presentation. 
    User request: "{user_prompt}"
    {context}

    Use the `web_search` tool to find accurate and up-to-date information if you don't have all the facts for the presentation content. 
    Summarize this request and follow this exact format for the plan:

    Slide 1: [Title] - [Brief description]
    Slide 2: [Title] - [Brief description]
    ...

    RULES:
    1. Titles must be no longer than 5 words unless otherwise requested by the user.
    2. ONLY 3 WEB SEARCHES ARE ALLOWED IN TOTAL FOR ALL STEPS.
    3. Factual data like phone numbers, names etc. MUST be provided in plan
    4. FINAL ANSWER MUST BE A TEXT
    """

    current_prompt = base_prompt

    for attempt in range(1, max_retries + 1):
        print(f"Attempt {attempt}/{max_retries} to generate plan...")

        try:
            # Run the agent and cast to string
            result = str(planning_agent.run(current_prompt))
            return result


        except Exception as e:
            # Catch underlying agent/network issues
            error_message = f"- Agent execution failed with exception: {str(e)}"

            print(f"Attempt {attempt} failed")

            # Modify the prompt for the next iteration with the specific feedback
            current_prompt = f"""
            {base_prompt}
    
            ---
            IMPORTANT: Your previous attempt failed the validation checks!
            Here are the errors found in your previous output:
            {error_message}
    
            Please rewrite the presentation plan, carefully fixing these errors. Pay strict attention to the 5-word title limit and the hyphen separator.
            """

    return f"Error: Failed to generate a valid plan after {max_retries} attempts."

def refine_plan(current_plan: str, user_feedback: str, max_retries: int = 3) -> str:
    base_prompt = f"""
    You are a professional presentation planner.
    The user wants to create a presentation. 

    Here is the current presentation plan:
    {current_plan}

    The user provided the following feedback/changes:
    "{user_feedback}"

    Please update the plan accordingly and return the revised slide-by-slide plan.

    Use the `web_search` tool to find accurate and up-to-date information if you don't have all the facts for the presentation content. 
    Summarize this request and follow this exact format for the plan:

    Slide 1: [Title] - [Brief description]
    Slide 2: [Title] - [Brief description]
    ...

    RULES:
    1. Titles must be no longer than 5 words unless otherwise requested by the user.
    2. No more than 3 web searches are allowed.
    3. Factual data like phone numbers, names etc. MUST be provided in the plan. Do not use placeholders.
    
    CRITICAL TOOL CALLING INSTRUCTIONS:
    You MUST NOT output just the arguments (e.g., {{"query": "search term"}}).
    You MUST wrap your tool calls in the exact JSON structure below, including the 'name' key:
    [
     {{
        "name": "the_exact_tool_name",
        "arguments": {{
          "query": "your search term here"
        }}
      }}
    ]
    Failure to include the 'name' key will cause a system crash.
    """

    current_prompt = base_prompt

    for attempt in range(1, max_retries + 1):
        print(f"Attempt {attempt}/{max_retries} to refine plan...")

        try:
            result = str(planning_agent.run(current_prompt))

            return result

        except Exception as e:
            # Catch agent/tool connection errors
            error_message = f"- Agent execution failed with exception: {str(e)}"

        print(f"Attempt {attempt} failed:\n{error_message}")

        # Inject the errors back into the prompt for the next loop
        current_prompt = f"""
        {base_prompt}

        ---
        IMPORTANT: Your previous attempt to refine the plan failed the validation checks!
        Here are the exact errors found in your output:
        {error_message}

        Please rewrite the refined plan, correcting these specific errors. Pay strict attention to the 5-word title limit and ensure real data is used.
        """

    return f"Error: Failed to generate a valid refined plan after {max_retries} attempts."


def generate_presentation(plan: str, template_path: str = "templates/Default.pptx", max_retries: int = 5) -> str:
    output_filename = "presentation.pptx"
    
    # Set the template programmatically so the agent doesn't need to know about it.
    pptx_helpers.set_template(template_path)

    # We keep the base prompt separate so we can append error messages to it if needed
    base_prompt = f"""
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
    - save_presentation(prs, filename) -> str: Saves the presentation (e.g., '{output_filename}') and returns the absolute file path. Always call this last.

    DO NOT use only bullet points slides, be creative

    Use them to build and save "{output_filename}"
    """

    current_prompt = base_prompt

    for attempt in range(1, max_retries + 1):
        print(f"Attempt {attempt}/{max_retries} to generate presentation...")

        # Clean up any partial or failed files from previous attempts
        if os.path.exists(output_filename):
            os.remove(output_filename)

        try:
            # Run the agent
            code_agent.run(current_prompt)

            # Validation Step: Did the agent actually do what we asked?
            if os.path.exists(output_filename):
                print("Success: Presentation created successfully.")
                return output_filename
            else:
                error_message = f"Execution finished, but '{output_filename}' was not found. Did you forget to call save_presentation() or did you save it in a different directory?"

        except Exception as e:
            # Catch Python execution errors raised by the agent's code
            error_message = f"Your generated code failed with this error: {str(e)}"

        print(f"Attempt {attempt} failed: {error_message}")

        # Modify the prompt for the next iteration to include the feedback
        current_prompt = f"""
        {base_prompt}

        ---
        IMPORTANT: Your previous attempt failed!
        Error details: {error_message}

        Please analyze the error above, correct your Python code, and try again. Ensure you import necessary modules and save the file exactly as '{output_filename}'.
        """

    return f"Error: Failed to generate presentation after {max_retries} attempts."
