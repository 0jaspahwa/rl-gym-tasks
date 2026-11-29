FROM python:3.12-slim

RUN pip install --no-cache-dir fastapi==0.115.6 uvicorn==0.34.0 httpx==0.28.1 pytest==8.3.4

# The agent works as a normal user: it can change /app, but not the installed packages.
RUN useradd --create-home --shell /bin/bash agent
WORKDIR /app
COPY app/ /app/
RUN chown -R agent:agent /app

CMD ["bash"]
