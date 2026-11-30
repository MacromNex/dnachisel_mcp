FROM condaforge/miniforge3:24.11.3-2

ENV DEBIAN_FRONTEND=noninteractive
WORKDIR /app

# Conda env at /app/env: the server imports scripts/ in-process, and the job
# manager launches scripts with bare "python" (resolved through PATH -> /app/env/bin).
# dnachisel 3.2.16 from PyPI is the same version as the pinned repo/DnaChisel commit.
RUN mamba create -y -p /app/env python=3.12 pip && mamba clean -afy
RUN /app/env/bin/pip install --no-cache-dir \
      dnachisel==3.2.16 biopython==1.86 numpy==2.4.0 python_codon_tables==0.1.18 \
      primer3-py==2.2.0 flametree==0.2.1 proglog==0.1.12 \
      fastmcp==2.14.1 "mcp<2" pydantic-settings loguru==0.7.3 click pandas==2.3.3 \
    && /app/env/bin/python -c "import dnachisel, dnachisel.biotools, fastmcp; print('imports ok', dnachisel.__version__)"

COPY --chmod=a+rX src/ ./src/
COPY --chmod=a+rX scripts/ ./scripts/
COPY --chmod=a+rX configs/ ./configs/
COPY --chmod=a+rX examples/ ./examples/

RUN mkdir -p /app/jobs /app/results /app/tmp \
    && chmod a+rwx /app/jobs /app/results /app/tmp

ENV HOME=/tmp \
    PYTHONUNBUFFERED=1 \
    MPLCONFIGDIR=/tmp/matplotlib \
    PATH=/app/env/bin:$PATH
ENTRYPOINT []
CMD ["/app/env/bin/python", "src/server.py"]
