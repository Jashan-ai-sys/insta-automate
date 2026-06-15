"""
Influencer Prompt Generator Module
Handles crafting the perfect Midjourney/ChatGPT prompt for a consistent AI supermodel character.
"""

CHARACTER_PROMPT = (
    "A stunning, photorealistic 28-year-old fashionable Instagram model with long, wavy brown hair. "
    "She has glowing skin, a gorgeous confident face, and a slim, fit athletic build. "
    "Her outfit and pose are highly glamorous and form-fitting, matching top-tier luxury Instagram influencer aesthetics. "
    "The photography is highly realistic, shot on a DSLR camera, 85mm lens, f/1.8, cinematic lighting, "
    "Instagram lifestyle aesthetic, highly detailed, elegant and beautiful."
)

def get_influencer_prompt(scenario: str) -> str:
    """
    Combine the consistent character prompt with the dynamic scenario.
    """
    return f"{CHARACTER_PROMPT} SCENARIO: She is {scenario}."
