# Image du worker piano2score (Lambda « image conteneur », arm64 en production).
# Construite par scripts/deploy.sh depuis la racine du dépôt :
#   docker buildx build --platform linux/arm64 --provenance=false -f worker/Dockerfile -t piano2score-worker .
# Trois étapes : base (dépendances d'exécution), export (modèles ONNX générés par scripts/export_*_onnx.py
# à partir des poids officiels, empreintes vérifiées), runtime (base + modèles + code). Voir docs/deploiement.md §2.

ARG PYTHON=python:3.13-slim-bookworm

# --- base : Python + ffmpeg + cairo + dépendances figées ------------------------------------------
FROM ${PYTHON} AS base
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1 PYTHONDONTWRITEBYTECODE=1
RUN apt-get update \
 && apt-get install -y --no-install-recommends ffmpeg libcairo2 git ca-certificates \
 && rm -rf /var/lib/apt/lists/*
# PyTorch CPU (sans CUDA) : encore requis par Beat This!, Explore This! et les utilitaires du paquet DuET
# (calculs lourds en ONNX Runtime ; docs/deploiement.md §2.2).
RUN pip install --index-url https://download.pytorch.org/whl/cpu torch==2.15.0 torchaudio==2.11.1
COPY worker/requirements.txt /tmp/requirements.txt
RUN pip install --no-deps -r /tmp/requirements.txt \
 && pip install boto3==1.45.2 awslambdaric==4.2.3
# DuET et Explore This! ne sont pas sur PyPI : commits figés (mêmes que third_party/ du poste de référence).
RUN pip install --no-deps \
      "duet-score @ git+https://github.com/wei-zeng98/DuET@ba5a21466fba4c70c60e851cff65ae47c96de963" \
      "explore-this @ git+https://github.com/CPJKU/explore_this@066c36ea8c82661b77938ee88e3e0a10070ce494"
COPY pyproject.toml README.md /src/p2s/
COPY src /src/p2s/src
RUN pip install --no-deps /src/p2s && rm -rf /src/p2s

# --- export : modèles ONNX (Transkun, DuET) et checkpoints Beat This! / Explore This! ---------------
FROM base AS export
RUN pip install onnx==1.23.2 onnxscript==0.7.2 onnx-ir==1.2.0 ml-dtypes==0.7.0
ENV HOME=/root TORCH_HOME=/opt/torch
COPY scripts/export_transkun_onnx.py scripts/export_duet_onnx.py /export/
RUN mkdir -p /opt/models/onnx \
 && python /export/export_transkun_onnx.py /opt/models/onnx \
 && python /export/export_duet_onnx.py /opt/models/onnx \
 && python -c "import json,sys; h=json.load(open('/opt/models/onnx/duet_codec.json'))['weights_sha256']; \
sys.exit(0 if h=='89e07104358ca55ed3c8048c3d83b224c28e4ee0aa59e76a0ab0a9189ad114e0' else 'poids DuET inattendus : '+h)"
# Beat This! final0 (torch.hub) et Explore This! final0 (empreinte vérifiée par meter_robust)
RUN python -c "from beat_this.inference import load_model; load_model('final0', 'cpu')" \
 && python -c "from piano2score.meter_robust import _et_checkpoint; print(_et_checkpoint())" \
 && cp /root/.cache/torch/hub/checkpoints/explore_this-final0.ckpt /opt/torch/hub/checkpoints/ \
 && ls -la /opt/models/onnx /opt/torch/hub/checkpoints

# --- runtime -----------------------------------------------------------------------------------------
FROM base AS runtime
COPY --from=export /opt/models/onnx /opt/models/onnx
COPY --from=export /opt/torch/hub/checkpoints /opt/torch/hub/checkpoints
WORKDIR /var/task
COPY worker/worker.py worker/fake_pipeline.py worker/smoke.py ./
# Lambda : seul /tmp est inscriptible ; aucun accès réseau sortant n'est nécessaire (modèles dans l'image).
ENV HOME=/tmp MPLCONFIGDIR=/tmp/mpl TORCH_HOME=/opt/torch HF_HUB_OFFLINE=1 \
    P2S_ONNX_DIR=/opt/models/onnx P2S_EXPLORE_CKPT=/opt/torch/hub/checkpoints/explore_this-final0.ckpt \
    PYTHONUNBUFFERED=1
# Byte-code précompilé (démarrage à froid) ; /var/task n'est pas inscriptible sur Lambda.
RUN python -m compileall -q /usr/local/lib/python3.13/site-packages /var/task >/dev/null || true
ENTRYPOINT ["python", "-m", "awslambdaric"]
CMD ["worker.lambda_handler"]
