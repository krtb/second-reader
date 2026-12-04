"""Send one short message to Claude and print the reply, token counts and cost."""

import anthropic
from dotenv import load_dotenv

MODEL = "claude-sonnet-5-5"  # model id: the exact name of the model to use

# US dollars per million tokens, from the Claude API pricing page, checked 2026-11-30.
INPUT_PRICE_PER_MILLION = 2.00
OUTPUT_PRICE_PER_MILLION = 10.00

load_dotenv()  # reads ANTHROPIC_API_KEY from .env into the environment
client = anthropic.Anthropic()  # the client finds the key in the environment

response = client.messages.create(
    model=MODEL,
    max_tokens=1024,  # upper limit on how much the model may generate
    messages=[{"role": "user", "content": "Say hello in one short sentence."}],
)

# The reply is a list of blocks, and not all are text, so keep only the text ones.
reply = "".join(block.text for block in response.content if block.type == "text")

usage = response.usage
cost = (
    usage.input_tokens * INPUT_PRICE_PER_MILLION
    + usage.output_tokens * OUTPUT_PRICE_PER_MILLION
) / 1_000_000

print(f"Reply: {reply}")
print(f"Stop reason: {response.stop_reason}")  # "end_turn" means it finished normally
print(f"Input tokens: {usage.input_tokens}")
print(f"Output tokens: {usage.output_tokens}")
print(f"Cost: ${cost:.6f}")
