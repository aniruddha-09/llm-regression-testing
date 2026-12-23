FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
COPY demo_rag ./demo_rag
COPY datasets ./datasets
RUN pip install --no-cache-dir -e .

ENV LLMRT_BASE_URL=http://ollama:11434/v1
ENV LLMRT_MODEL=qwen2.5:0.5b
ENV DEMO_RAG_VARIANT=baseline

EXPOSE 8080
CMD ["python", "-c", "from demo_rag.app import BankingAssistant; from llm_regression_testing.models import EvalCase; a=BankingAssistant(); print(a.complete('Is UPI available on bank holidays?', a.retrieve('UPI')).text)"]
