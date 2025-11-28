import os, requests, base64, json, io
from PIL import Image

HF_KEY = os.environ.get('HUGGINGFACE_API_KEY')
MODEL_TEXT = os.environ.get('MODEL_TEXT','phia-3-mini-instruct')
MODEL_IMAGE = os.environ.get('MODEL_IMAGE','sdxl-lite')

class TextGenerator:
    def __init__(self):
        self.api_key = HF_KEY
        self.model = MODEL_TEXT

    def generate_text(self, prompt: str) -> str:
        # use HF inference endpoint for text generation
        if not self.api_key:
            raise Exception('HUGGINGFACE_API_KEY not set for text generation')
        url = f'https://api-inference.huggingface.co/models/{self.model}'
        headers = {'Authorization': f'Bearer {self.api_key}', 'Content-Type':'application/json'}
        payload = {'inputs': prompt, 'parameters': {'max_new_tokens': 1024, 'temperature':0.2}}
        r = requests.post(url, headers=headers, json=payload, timeout=120)
        if r.status_code!=200:
            raise Exception(f'Text model error: {r.status_code} {r.text}')
        data = r.json()
        # HF sometimes returns list or dict
        if isinstance(data, list):
            return data[0].get('generated_text', '') if data else ''
        if isinstance(data, dict):
            return data.get('generated_text') or data.get('text') or json.dumps(data)
        return str(data)

    def generate_slides_from_outline(self, outline_text: str, slides_count: int):
        # Ask model to convert outline into structured JSON with slides
        prompt = f"Convert the following outline into JSON array 'slides' with title, bullets (array), and optional image_prompt. Output only valid JSON.\n\nOutline:\n{outline_text}\nSlides:{slides_count}\n"
        res = self.generate_text(prompt)
        # try to parse JSON out of response
        import json, re
        jstart = res.find('{')
        try:
            j = json.loads(res[jstart:])
            return j.get('slides', [])
        except Exception:
            # fallback: create simple slides from outline lines
            slides = []
            lines = outline_text.split('\n')
            for i in range(min(slides_count, len(lines))):
                slides.append({'title': lines[i][:60], 'bullets': [lines[i][:80]]})
            return slides

class ImageGenerator:
    def __init__(self):
        self.api_key = os.environ.get('HUGGINGFACE_API_KEY')
        self.model = os.environ.get('MODEL_IMAGE','sdxl-lite')

    def generate_image(self, prompt: str) -> bytes:
        if not self.api_key:
            raise Exception('HUGGINGFACE_API_KEY not set for image generation')
        url = f'https://api-inference.huggingface.co/models/{self.model}'
        headers = {'Authorization': f'Bearer {self.api_key}'}
        payload = {'inputs': prompt}
        r = requests.post(url, headers=headers, json=payload, timeout=120)
        if r.status_code!=200:
            raise Exception(f'Image model error: {r.status_code} {r.text}')
        # HF image endpoint may return binary image bytes or base64 json
        content_type = r.headers.get('content-type','')
        if 'image' in content_type:
            return r.content
        try:
            data = r.json()
            # possibly base64
            if isinstance(data, dict) and 'image_base64' in data:
                return base64.b64decode(data['image_base64'])
            # sometimes returns list with b64
            if isinstance(data, list) and isinstance(data[0], dict) and 'generated_image' in data[0]:
                return base64.b64decode(data[0]['generated_image'])
        except Exception:
            pass
        raise Exception('Unsupported image response from HF')