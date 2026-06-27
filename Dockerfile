# Stage 1 — Lambda base + compiler for glibc compatibility
FROM public.ecr.aws/lambda/python:3.11 AS builder

# Install gcc using the Lambda image's package manager
RUN curl -O https://bootstrap.pypa.io/get-pip.py && \
    python3 get-pip.py

RUN yum install -y gcc gcc-c++ && yum clean all

RUN pip install --upgrade pip

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt --target /install

# Stage 2 — clean Lambda runtime
FROM public.ecr.aws/lambda/python:3.11

COPY --from=builder /install ${LAMBDA_TASK_ROOT}/lib

COPY data ${LAMBDA_TASK_ROOT}/data
COPY backend ${LAMBDA_TASK_ROOT}/backend

ENV PYTHONPATH=${LAMBDA_TASK_ROOT}/lib:${LAMBDA_TASK_ROOT}
ENV TOKENIZERS_PARALLELISM=false
ENV TRANSFORMERS_CACHE=/tmp/huggingface
ENV HF_HOME=/tmp/huggingface

CMD ["backend.api.handler"]