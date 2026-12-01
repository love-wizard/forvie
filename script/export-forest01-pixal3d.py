import json
from pathlib import Path
from urllib.request import urlopen

from gradio_client import Client, handle_file
from huggingface_hub import get_token


BASE = Path(__file__).resolve().parents[1]
SOURCE = BASE / 'art/forest01/reconstruction-input.png'
OUTPUT = BASE / 'art/forest01/pixal3d-forest01-original.glb'

token = get_token()
if not token:
    raise SystemExit('Hugging Face CLI login has not completed')

client = Client('TencentARC/Pixal3D', token=token, download_files=False)
print('preprocessing image', flush=True)
processed = client.predict(handle_file(str(SOURCE)), api_name='/preprocess')
print('preprocess result:', json.dumps(processed, ensure_ascii=False)[:400], flush=True)
processed_url = processed.get('url') if isinstance(processed, dict) else None
if not processed_url:
    raise RuntimeError('Preprocess did not return a file URL')

print('generating 1536 model, seed 42', flush=True)
generation = client.predict(
    image=handle_file(processed_url),
    seed=42,
    resolution=1536,
    ss_guidance_strength=7.5,
    ss_sampling_steps=12,
    shape_slat_guidance_strength=7.5,
    manual_fov=-1.0,
    session_id='wildbound-forest01',
    api_name='/generate_3d',
)
state_path = generation.get('state_path') if isinstance(generation, dict) else None
if not state_path:
    raise RuntimeError(f'Generation did not return state_path: {str(generation)[:500]}')
print('generated state:', state_path, flush=True)

print('extracting GLB', flush=True)
glb = client.predict(
    state_path=state_path,
    decimation_target=1_000_000,
    texture_size=4096,
    session_id='wildbound-forest01',
    api_name='/extract_glb_api',
)
url = glb.get('url') if isinstance(glb, dict) else None
if not url:
    raise RuntimeError(f'Extraction did not return a GLB URL: {str(glb)[:500]}')

print('downloading:', url, flush=True)
data = urlopen(url, timeout=120).read()
if not data.startswith(b'glTF'):
    raise RuntimeError(f'Unexpected GLB header: {data[:20]!r}')
OUTPUT.write_bytes(data)
print('saved:', OUTPUT, 'bytes:', len(data), flush=True)
