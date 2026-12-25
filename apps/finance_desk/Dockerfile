# Build from the root of the repository: docker build -f apps/finance_desk/Dockerfile -t finance-desk .
FROM python:3.12-slim
WORKDIR /app
COPY apps/finance_desk/desk.py apps/finance_desk/server.py ./
COPY data/company/budget_vs_actual.csv data/company/budget_vs_actual.csv
COPY data/company/text/policy.txt data/company/text/policy.txt
ENV DESK_DATA=/app/data HOST=0.0.0.0 PORT=8000
USER nobody
EXPOSE 8000
CMD ["python", "server.py"]
