from dotenv import load_dotenv
load_dotenv()

import os
import ssl
import base64

# NetFree proxy: disable SSL verification so httpx can reach api.anthropic.com
_orig = ssl.create_default_context
def _patched_context(*args, **kwargs):
    ctx = _orig(*args, **kwargs)
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx
ssl.create_default_context = _patched_context

import httpx
import anthropic

client = anthropic.Anthropic(
    http_client=httpx.Client(verify=False)
)

response = client.messages.create(
    model="claude-haiku-4-5",
    max_tokens=4096,
    messages=[
        {"role": "user", "content": (
            "Using python-pptx, create a 10-slide presentation: "
            "'The Physics of Black Holes: Understanding Gravity, Spacetime, and the Event Horizon'. "
            "Audience: science enthusiasts. Tone: mysterious, inspiring.\n\n"
            "Design: dark navy bg (#0a0a1a), electric blue/purple/gold accents, white text, "
            "unicode bullets (★ ◆ ▸), decorative colored bars, slide numbers.\n\n"
            "Slides: (1) Title, (2) What is a black hole?, (3) General Relativity & spacetime, "
            "(4) Anatomy: Singularity/Event Horizon/Accretion Disk, (5) Event Horizon up close, "
            "(6) Gravitational lensing, (7) EHT image of M87*, "
            "(8) Hawking Radiation, (9) Fate of the universe, (10) Conclusion.\n\n"
            "Each slide: bold title, 3-4 bullet points, italic presenter notes at bottom.\n\n"
            "Save to /tmp/black_holes.pptx then print its base64 on one line:\n"
            "BASE64_PPTX:<data>"
        )}
    ],
    tools=[{"type": "code_execution_20260120", "name": "code_execution"}],
    tool_choice={"type": "any"},
)

PPTX_PREFIX = "BASE64_PPTX:"
OUTPUT_FILE = "black_holes.pptx"

def save_pptx(b64_data):
    data = base64.b64decode(b64_data.strip())
    with open(OUTPUT_FILE, "wb") as f:
        f.write(data)
    print(f"Saved to: {os.path.abspath(OUTPUT_FILE)}")

for block in response.content:
    if block.type == "text":
        for line in block.text.splitlines():
            if line.startswith(PPTX_PREFIX):
                save_pptx(line[len(PPTX_PREFIX):])
            elif not line.startswith("```") and line.strip():
                print(line)
    elif block.type == "tool_result" or block.type == "bash_code_execution_tool_result":
        result = block.content if hasattr(block, "content") else block
        stdout = getattr(result, "stdout", "") or ""
        stderr = getattr(result, "stderr", "") or ""
        for line in stdout.splitlines():
            if line.startswith(PPTX_PREFIX):
                save_pptx(line[len(PPTX_PREFIX):])
            elif line.strip():
                print(f"stdout: {line}")
        if stderr.strip():
            print(f"stderr: {stderr}")
