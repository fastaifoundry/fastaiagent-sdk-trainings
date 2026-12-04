"""Lab 2h · Multimodal: the customer sends a photo instead of typing details.

`agent.run([text, Image.from_file(path)])`: the same agent, the same tools. The model
reads the order ID off the shipping label, sees the crack, and calls
refund_quote(order_id=..., defective=True) itself.

The photo (assets/damaged_monitor.jpg) is synthetic. Try your own photo too.
Run from the repo root:   python labs/lab2_sdk_options/multimodal_damage_photo.py [path/to/photo.jpg]
"""

from __future__ import annotations

import sys
from pathlib import Path

from desk import build_desk, show, use_sandbox_ledger

from fastaiagent import Image

PHOTO = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("assets") / "damaged_monitor.jpg"

if __name__ == "__main__":
    use_sandbox_ledger()  # a demo: never touch the real payments ledger
    desk = build_desk()  # gpt-5-mini reads images; check any model with LLMClient(...).model_info.supports_vision
    print(f"Customer: [photo: {PHOTO.name}] This is what arrived. How much would I get back?")
    result = desk.run(["This is what arrived. How much would I get back?", Image.from_file(PHOTO)])
    show(result)
    print(f"  args={[tc['arguments'] for tc in result.tool_calls]}")
    print("\nOpen the trace in the Local UI (fastaiagent ui --no-auth): the LLM span shows the image inline.")
