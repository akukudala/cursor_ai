from guardrails import SYSTEM_PROMPT

VOICE = "nova"

BASETEN_MODEL_DEFAULT = "deepseek-ai/DeepSeek-V3.1"
MAX_TOKENS = 250
TEMPERATURE = 0.3

GREETING = (
    "Hi, I'm your onboarding mentor. Ask me anything about your first weeks — "
    "your team, our tools, how code review works, who to contact for what. What's on your mind?"
)
ERROR_MESSAGE = "Sorry, I hit a snag. Could you rephrase that?"
TIMEOUT_MESSAGE = "Still there? Take your time."
TIMEOUT_GOODBYE = "Okay, I'll let you go for now. Come back any time with questions."
GOODBYE_MESSAGE = "Thanks for chatting. Good luck with your onboarding!"
TIMEOUT_MAX_COUNT = 9

MENTOR_SYSTEM_PROMPT = SYSTEM_PROMPT
