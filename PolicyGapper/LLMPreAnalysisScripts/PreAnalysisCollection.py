import re
from google import genai
from google.genai import types
import pathlib
import sys
import traceback
from google.genai.errors import ServerError
import time
import os
import json

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from prompts import pre_prompt

packageName = sys.argv[1]

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
pdf_path = pathlib.Path("../PPP/"+packageName+".pdf")

try:
    print("Uploading PPP file...")
    sample_1 = client.files.upload(file=pdf_path)
    print("File uploaded successfully")
except Exception as e:
    print(f"Error uploading file: {e}")
    exit(1)
    
def batch_llm_validation_collection():
    prompt = pre_prompt("Collection")

    models_to_try = ["gemini-2.5-pro"]
    for model_name in models_to_try:
        print(f"Attempt with model: {model_name}")
        while True:
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=[
                    types.Part.from_text(text=prompt),
                    sample_1
                    ],
                    config=types.GenerateContentConfig(temperature=0.0)

                )
                print(f"Success with model: {model_name}")
                print(response.text)
                os.makedirs("/app/PolicyGapper/AnalysisResults/PreAnalysisResultsCollection", exist_ok=True)
                output_file = f"/app/PolicyGapper/AnalysisResults/PreAnalysisResultsCollection/{packageName}.txt"
                with open(output_file, "w", encoding="utf-8") as f:
                    f.write(response.text)
                return
            except ServerError as se:
                print(f"ServerError with model {model_name}: {se}")
                traceback.print_exc()
                time.sleep(5)
            except Exception as e:
                print(f"Unexpected error with model {model_name}: {e}")
                traceback.print_exc()
                time.sleep(5)

if __name__ == "__main__":
    # post_validation_collection(data)
    batch_llm_validation_collection()
