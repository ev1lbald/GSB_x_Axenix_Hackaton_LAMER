import gradio as gr
from agent import generate_plan, refine_plan, generate_presentation
from config import GRADIO_SERVER_NAME, GRADIO_SERVER_PORT

def workflow(message, history, phase, plan):
    # This function handles the chat logic.
    # phase can be "initial", "planning", "creation"
    
    if phase == "initial":
        # Generate initial plan
        history.append({"role": "user", "content": message})
        new_plan = generate_plan(message)
        response = f"Here is the proposed presentation plan:\n\n{new_plan}\n\nReply with changes to refine it, or type 'Approved' to generate the PPTX."
        history.append({"role": "assistant", "content": response})
        return history, "", "planning", new_plan, gr.update(visible=False)
        
    elif phase == "planning":
        history.append({"role": "user", "content": message})
        if message.strip().lower() == "approved":
            response = "Generating the presentation. This might take a minute..."
            history.append({"role": "assistant", "content": response})
            
            file_path = generate_presentation(plan)
            
            if file_path.endswith(".pptx"):
                final_response = "Presentation generated successfully! You can download it below. If you want changes, just reply with them."
                history.append({"role": "assistant", "content": final_response})
                return history, "", "creation", plan, gr.update(value=file_path, visible=True)
            else:
                final_response = f"Failed to generate presentation. {file_path}"
                history.append({"role": "assistant", "content": final_response})
                return history, "", phase, plan, gr.update(visible=False)
        else:
            # Refine plan
            new_plan = refine_plan(plan, message)
            response = f"Here is the revised plan:\n\n{new_plan}\n\nReply with changes, or type 'Approved' to generate."
            history.append({"role": "assistant", "content": response})
            return history, "", "planning", new_plan, gr.update(visible=False)
            
    elif phase == "creation":
        history.append({"role": "user", "content": message})
        
        # Post-creation refinement
        new_plan = refine_plan(plan, message)
        
        revised_response = f"I've updated the plan based on your feedback:\n\n{new_plan}\n\nType 'Approved' to generate the new PPTX, or provide more changes."
        history.append({"role": "assistant", "content": revised_response})
        return history, "", "planning", new_plan, gr.update(visible=False)

def clear_chat():
    return [], "", "initial", "", gr.update(visible=False)

with gr.Blocks(title="AI Presentation Creator") as demo:
    gr.Markdown("# AI Presentation Creator")
    
    chatbot = gr.Chatbot(label="Chat with the Presentation Agent")
    
    # State variables
    phase_state = gr.State("initial")
    plan_state = gr.State("")
    
    with gr.Row():
        msg_input = gr.Textbox(label="Message", placeholder="E.g., Make a 5-slide presentation about AI in Healthcare", scale=8)
        submit_btn = gr.Button("Send", scale=1)
        
    file_output = gr.File(label="Download Presentation", visible=False)
    clear_btn = gr.Button("Clear Chat & Restart")
    
    submit_btn.click(
        fn=workflow,
        inputs=[msg_input, chatbot, phase_state, plan_state],
        outputs=[chatbot, msg_input, phase_state, plan_state, file_output]
    )
    
    msg_input.submit(
        fn=workflow,
        inputs=[msg_input, chatbot, phase_state, plan_state],outputs=[chatbot, msg_input, phase_state, plan_state, file_output]
    )
    
    clear_btn.click(
        fn=clear_chat,
        inputs=[],
        outputs=[chatbot, msg_input, phase_state, plan_state, file_output]
    )

if __name__ == "__main__":
    demo.launch(server_name=GRADIO_SERVER_NAME, server_port=GRADIO_SERVER_PORT)
