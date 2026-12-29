# Solver task image: contains only solver-visible files (no solution, hidden tests, mutants, grader or answer docs).
FROM python:3.11-slim@sha256:460ebf263e489b10d56154d7e3f4380623a3dbbb28c1c71d49a0a9766864801d

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/workspace

WORKDIR /workspace

COPY searchmend/ /workspace/searchmend/
COPY docs/ /workspace/docs/
COPY tools/gen_archives.py /workspace/tools/gen_archives.py
COPY tests/__init__.py /workspace/tests/__init__.py
COPY tests/public/ /workspace/tests/public/
COPY instruction.md TASK.md task.toml LICENSE DATA_LICENSE /workspace/

# Generate deterministic archives and run the public smoke tests at build time.
RUN python tools/gen_archives.py --out /workspace/.data/archives \
    && python -m unittest discover -s tests/public -t . -v

CMD ["python", "-m", "searchmend", "check", ".data/archives/inc-01"]
