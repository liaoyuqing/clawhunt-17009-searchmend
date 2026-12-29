# Offline-runnable task environment. Build once, then no network is needed.
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/workspace

WORKDIR /workspace
COPY . /workspace

# Generate the deterministic synthetic archives at image build time.
RUN python tools/gen_archives.py --out /workspace/.data/archives \
    && python -m unittest discover -s tests/public -t . -v

CMD ["python", "-m", "searchmend", "check", ".data/archives/inc-01"]
