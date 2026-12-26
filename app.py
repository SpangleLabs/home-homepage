import dataclasses

import flask
import yaml
from flask import Flask

app = Flask(__name__)

@dataclasses.dataclass
class ServiceMetrics:
    name: str
    port: int | None
    path: str = "/metrics"

    @classmethod
    def from_yaml(cls, data: dict, name: str | None) -> "ServiceMetrics":
        name = data.get("name", name)
        if name is None:
            raise ValueError("Metric name not specified")
        return cls(
            name=name,
            port=data.get("port"),
            path=data.get("path", "/metrics"),
        )

@dataclasses.dataclass
class Service:
    name: str
    description: str
    icon: str | None
    port: int | None
    disabled: bool = False
    path: str | None = None
    hostname: str = "hoard.lan"
    metrics: list[ServiceMetrics] = dataclasses.field(default_factory=list)

    @property
    def icon_url(self) -> str:
        if self.icon:
            return self.icon
        return "/static/icons/undefined.png"

    def full_url(self, base_path: str) -> str:
        if not base_path.startswith("http"):
            base_path = "http://" + base_path
        path = ""
        if self.path:
            path = "/" + self.path.lstrip("/")
        return f"{base_path}:{self.port}{path}"

    @classmethod
    def from_yaml(cls, data: dict) -> "Service":
        name = data["name"]
        return cls(
            name=name,
            description=data.get("description", ""),
            icon=data.get("icon"),
            port=data.get("port"),
            disabled=data.get("disabled", False),
            path=data.get("path"),
            hostname=data.get("hostname", "hoard.lan"),
            metrics=[ServiceMetrics.from_yaml(s, name) for s in data.get("metrics", [])],
        )


@dataclasses.dataclass
class ServiceData:
    services: list[Service] = dataclasses.field(default_factory=list)
    other_ports: list[Service] = dataclasses.field(default_factory=list)
    metrics: list[ServiceMetrics] = dataclasses.field(default_factory=list)

    @classmethod
    def from_yaml(cls, data: dict) -> "ServiceData":
        return cls(
            services=[Service.from_yaml(s) for s in data["services"]],
            other_ports=[Service.from_yaml(s) for s in data["other_ports"]],
            metrics=[ServiceMetrics.from_yaml(s, None) for s in data["metrics"]],
        )


@app.route('/')
def display_home():
    with open("services.yaml", "r") as f:
        services_yaml = yaml.safe_load(f)
    services_data = ServiceData.from_yaml(services_yaml)
    return flask.render_template(
        "index.html",
        services_data=services_data,
    )


if __name__ == '__main__':
    app.run()
