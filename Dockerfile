# Hugging Face Space (Docker SDK, CPU). Port 7860, non-root user, model cache in HF_HOME.
# NOTE: this file has NOT been built yet (no container runtime on the build machine).
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/home/user/.cache/huggingface \
    MUAALEM_THREADS=2 \
    HOST=0.0.0.0 \
    PORT=7860

RUN apt-get update \
 && apt-get install -y --no-install-recommends ffmpeg \
 && rm -rf /var/lib/apt/lists/* \
 && useradd -m -u 1000 user
WORKDIR /home/user/app

COPY requirements.txt ./
RUN pip install --index-url https://download.pytorch.org/whl/cpu torch==2.16.0 \
 && pip install -r requirements.txt \
 && pip install --no-deps quran-muaalem==0.4.6

# Fetch the pinned model at build time so the Space does not download it on every cold start.
RUN python -c "from huggingface_hub import snapshot_download; snapshot_download(repo_id='obadx/muaalem-model-v3_2', revision='5e1a7220bb4ff2f2db9072f4053cf2894c4255d3')" \
 && chown -R user:user /home/user/.cache

COPY --chown=user:user app ./app
USER user
EXPOSE 7860
CMD ["python", "-m", "app"]
