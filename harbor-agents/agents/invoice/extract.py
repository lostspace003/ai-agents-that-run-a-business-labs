import base64, sys
from pathlib import Path
from pydantic import BaseModel
from openai import OpenAI
from azure.identity import get_bearer_token_provider
from common.settings import settings, credential
from common.costmeter import CostMeter

# One supplier invoice PDF in, one Invoice object out.

class Line(BaseModel):
    description: str
    quantity: float
    unit_amount: float
    amount: float

class Invoice(BaseModel):
    supplier: str
    invoice_number: str
    invoice_date: str
    due_date: str
    tax: float | None
    lines: list[Line]
    total: float

PROMPT = ("Read this supplier invoice. Fill every field from the document. "
          "Do not calculate, do not guess. If a value is not printed, leave it empty.")

# Sign in with your az login (common.settings.credential), no API key.
# The base URL is the Foundry resource's /openai/v1/ endpoint.
# FOUNDRY_MODEL is gpt-5.4-mini: reads PDFs, supports structured output.

token = get_bearer_token_provider(credential(),
                                  "https://cognitiveservices.azure.com/.default")
client = OpenAI(base_url=settings.OPENAI_V1_ENDPOINT, api_key=token)


# The PDF goes in as an input_file (text + a picture of each page).
# The answer comes back already parsed into our Invoice class.
def extract(pdf_path: Path, meter: CostMeter | None = None) -> Invoice:
    data = base64.b64encode(pdf_path.read_bytes()).decode()

    resp = client.responses.parse(
        model=settings.FOUNDRY_MODEL,
        input=[{"role": "user", "content": [
            {"type": "input_file", "filename": pdf_path.name,
             "file_data": f"data:application/pdf;base64,{data}"},
            {"type": "input_text", "text": PROMPT},
        ]}],
        # the Pydantic class becomes the JSON schema the model must fill
        text_format=Invoice,
    )
    if meter: meter.add(resp, settings.FOUNDRY_MODEL)
    return resp.output_parsed


if __name__ == "__main__":
    with CostMeter("invoice") as meter:
        print(extract(Path(sys.argv[1]), meter).model_dump_json(indent=2))
