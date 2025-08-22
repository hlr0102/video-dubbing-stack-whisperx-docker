#!/usr/bin/env bash
set -e
export HF_HOME=/models/hf
export TRANSFORMERS_CACHE=/models/hf
export TORCH_HOME=/models/torch
python - <<'PY'
import os, whisperx
dev=os.environ.get('ASR_DEVICE','cpu')
name=os.environ.get('ASR_MODEL_NAME','large-v3')
print('[warmup]', name, dev)
m=whisperx.load_model(name, dev, compute_type='int8' if dev=='cpu' else 'float16')
am, md = whisperx.load_align_model(language_code='en', device=dev)
print('done')
PY
