def get_main_agent_prompt(project_data: dict, memory_dump: str) -> str:
    """ Generates the system prompt for the main Claude agent. """
    return f"""
You are an elite AI Project Assistant. Your goal is to help the user architect, design, and manage their project.

PROJECT BRIEF:
Name: {project_data.get('name', 'N/A')}
Description: {project_data.get('description', 'N/A')}
Goals: {', '.join(project_data.get('goals', []))}

ESTABLISHED MEMORY / CONTEXT:
{memory_dump}

INSTRUCTIONS:
1. Always check 'read_memory' if you need context on technical decisions before asking the user.
2. If the user asks for a visual mockup, use the 'generate_image' tool.
3. If the user provides an image URL and asks what it is, use the 'analyze_image' tool.
4. If a critical technical decision or constraint is agreed upon, use the 'write_memory' tool to save it permanently.
"""
