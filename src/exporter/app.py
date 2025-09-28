import os

import uvicorn
from fastapi import FastAPI
from fastapi.responses import PlainTextResponse
from prometheus_client import CollectorRegistry, generate_latest

from exporter.reporter import Reporter
from exporter.host import RemoteSSHHost, Host

app = FastAPI(title="MI50 GPU Metrics Provider")

host_type = os.environ.get("HOST")
ssh_user = os.environ.get("SSH_USER", "")
ssh_addr = os.environ.get("SSH_ADDR", "")

print(f"{host_type=}")
print(f"{ssh_user=}")
print(f"{ssh_addr=}")

if host_type == "SSH":
    host: Host = RemoteSSHHost(ssh_user, ssh_addr)
elif host_type == "LOCAL":
    host = Host()
else:
    raise ValueError(
        f"Expected environment variable HOST to be set to SSH or LOCAL but got {host_type}"
    )


@app.get("/metrics")
def metrics() -> PlainTextResponse:
    reporter = Reporter(host)

    registries: list[CollectorRegistry] = []
    for i in range(1, 3):
        registry = CollectorRegistry()
        for gauge in reporter.report(i):
            registry.register(gauge)
        registries.append(registry)

    output = b"".join([generate_latest(r) for r in registries])

    return PlainTextResponse(output, media_type="text/plain")


def main() -> None:
    uvicorn.run(app, host="0.0.0.0", port=5000)