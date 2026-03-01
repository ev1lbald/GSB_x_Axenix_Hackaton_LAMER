import gradio as gr
import os
import shutil
from agent import generate_plan, refine_plan, generate_presentation
from config import GRADIO_SERVER_NAME, GRADIO_SERVER_PORT

TEMPLATE_DIR = "templates"

def get_templates():
    if not os.path.exists(TEMPLATE_DIR):
        os.makedirs(TEMPLATE_DIR)
    templates = [f for f in os.listdir(TEMPLATE_DIR) if f.endswith(".pptx")]
    if not templates:
        # If empty, we might not have the default there yet if it wasn't moved
        return []
    return templates

def workflow(message, history, phase, plan, file_obj, template_selection, custom_template_obj):
    # This function handles the chat logic.
    # phase can be "initial", "planning", "creation"
    
    file_path = file_obj.name if file_obj else None
    
    # Determine template path
    template_path = os.path.join(TEMPLATE_DIR, "Default.pptx") # Fallback
    if custom_template_obj:
        template_path = custom_template_obj.name
    elif template_selection:
        template_path = os.path.join(TEMPLATE_DIR, template_selection)

    if phase == "initial":
        # Generate initial plan
        history.append({"role": "user", "content": message})
        new_plan = generate_plan(message, file_path=file_path)
        response = f"Here is the proposed presentation plan:\n\n{new_plan}\n\nReply with changes to refine it, or type 'Approved' to generate the PPTX."
        history.append({"role": "assistant", "content": response})
        return history, "", "planning", new_plan
        
    elif phase == "planning":
        history.append({"role": "user", "content": message})
        if message.strip().lower() in ["approved", "одобрено"]:
            response = "Generating the presentation. This might take a minute..."
            history.append({"role": "assistant", "content": response})
            
            # Pass the selected template path
            file_path_out = generate_presentation(plan, template_path=template_path)
            
            if file_path_out.endswith(".pptx"):
                history.append({"role": "assistant", "content": "Презентация успешно создана! Вот ваш файл:"})
                history.append({"role": "assistant", "content": gr.FileData(path=file_path_out)})
                return history, "", "creation", plan
            else:
                final_response = f"Failed to generate presentation. {file_path_out}"
                history.append({"role": "assistant", "content": final_response})
                return history, "", phase, plan
        else:
            # Refine plan
            new_plan = refine_plan(plan, message)
            response = f"Here is the revised plan:\n\n{new_plan}\n\nReply with changes, or type 'Approved' to generate."
            history.append({"role": "assistant", "content": response})
            return history, "", "planning", new_plan
            
    elif phase == "creation":
        history.append({"role": "user", "content": message})
        
        # Post-creation refinement
        new_plan = refine_plan(plan, message)
        
        revised_response = f"I've updated the plan based on your feedback:\n\n{new_plan}\n\nType 'Approved' to generate the new PPTX, or provide more changes."
        history.append({"role": "assistant", "content": revised_response})
        return history, "", "planning", new_plan

def clear_chat():
    templates = get_templates()
    default_val = "Default.pptx" if "Default.pptx" in templates else (templates[0] if templates else None)
    return [], "", "initial", "", None, default_val, None

def handle_template_upload(file):
    if file is None:
        return gr.update()
    
    # Save uploaded template to templates directory
    filename = os.path.basename(file.name)
    dest_path = os.path.join(TEMPLATE_DIR, filename)
    shutil.copy(file.name, dest_path)
    
    # Update dropdown choices
    new_templates = get_templates()
    return gr.update(choices=new_templates, value=filename)

with gr.Blocks(title="AI Presentation Creator") as demo:
    gr.Markdown("# AI Presentation Creator")
    
    with gr.Row():
        with gr.Column(scale=3):
            chatbot = gr.Chatbot(label="Chat with the Presentation Agent")
            
            # State variables
            phase_state = gr.State("initial")
            plan_state = gr.State("")
            
            with gr.Row():
                with gr.Column(scale=8):
                    msg_input = gr.Textbox(label="Message", placeholder="E.g., Make a 5-slide presentation about AI in Healthcare")
                    file_input = gr.File(label="Attach a document for context (Optional)")
                with gr.Column(scale=1):
                    submit_btn = gr.Button("Send")
                
            clear_btn = gr.Button("Clear Chat & Restart")
            
        with gr.Column(scale=1):
            gr.Markdown("### Template Settings")
            templates = get_templates()
            template_dropdown = gr.Dropdown(
                choices=templates, 
                value="Default.pptx" if "Default.pptx" in templates else (templates[0] if templates else None), 
                label="Select Template from Collection"
            )
            custom_template_file = gr.File(label="Upload Custom Template (.pptx)", file_types=[".pptx"])
            
            custom_template_file.upload(
                fn=handle_template_upload,
                inputs=[custom_template_file],
                outputs=[template_dropdown]
            )

    # Inputs for the workflow
    workflow_inputs = [msg_input, chatbot, phase_state, plan_state, file_input, template_dropdown, custom_template_file]
    workflow_outputs = [chatbot, msg_input, phase_state, plan_state]
    
    submit_btn.click(
        fn=workflow,
        inputs=workflow_inputs,
        outputs=workflow_outputs
    )
    
    msg_input.submit(
        fn=workflow,
        inputs=workflow_inputs,
        outputs=workflow_outputs
    )
    
    clear_btn.click(
        fn=clear_chat,
        inputs=[],
        outputs=[chatbot, msg_input, phase_state, plan_state, file_input, template_dropdown, custom_template_file]
    )

if __name__ == "__main__":
    demo.launch(server_name=GRADIO_SERVER_NAME, server_port=GRADIO_SERVER_PORT)
