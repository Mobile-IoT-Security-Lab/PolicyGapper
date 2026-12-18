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
from prompts import post_prompt

packageName = sys.argv[1]

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
json_path = pathlib.Path("/app/PolicyGapper/AnalysisResults/AnalysisResultsCollection/"+packageName+".json") 

with open("/app/PolicyGapper/AnalysisResults/AnalysisResultsCollection/"+packageName+".json", 'r') as file:
    data = json.load(file)


def batch_llm_validation_collection():
  prompt = post_prompt("Collection")

  models_to_try = ["gemini-2.5-pro"]
  source_text = json_path.read_text(encoding="utf-8")
  for model_name in models_to_try:
      print(f"Attempt with model: {model_name}")
      while True:
          try:
              response = client.models.generate_content(
                  model=model_name,
                  contents=[
                      types.Part.from_text(text=prompt),
                      types.Part.from_text(text=source_text)
                  ],
                  config=types.GenerateContentConfig(temperature=0.0)

              )
              print(f"Success with model: {model_name}")
              print(response.text)
              os.makedirs("./AnalysisResultsCollection", exist_ok=True)
              output_file = f"/app/PolicyGapper/AnalysisResults/AnalysisResultsCollection/{packageName}_COLLECTION_VALIDATED.json"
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
    batch_llm_validation_collection()
