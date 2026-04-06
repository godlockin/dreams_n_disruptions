#!/usr/bin/env python3
"""Test available Vertex AI models."""
import vertexai
from vertexai.generative_models import GenerativeModel

# Initialize Vertex AI
project_id = "dreams-disruptions"
location = "global"
vertexai.init(project=project_id, location=location)

# Test models (only 2025 and newer as requested)
models_to_test = [
    "gemini-3.0-flash",  # Latest
    "gemini-2.5-flash",  # Fallback
    "gemini-2.0-flash",  # 2025 model
]

print(f"Testing models on project {project_id} ({location})...\n")

for model_name in models_to_test:
    try:
        model = GenerativeModel(model_name)
        # Try a simple generation to verify it works
        response = model.generate_content("Hello", generation_config={"max_output_tokens": 10})
        print(f"✓ {model_name}: Available - Response: {response.text.strip()[:50]}...")
    except Exception as e:
        print(f"✗ {model_name}: Error - {e}")

print("\nDone!")
