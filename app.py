import dataclasses
from collections import defaultdict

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
        return "/static/icons/undefined.svg"

    def all_ports(self) -> list[int]:
        ports: list[int] = []
        if self.port:
            ports.append(self.port)
        for metric in self.metrics:
            if metric.port:
                ports.append(metric.port)
        return ports

    def full_url(self, default_hostname: str) -> str:
        base_path = default_hostname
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
            hostname=data.get("host", "hoard.lan"),
            metrics=[ServiceMetrics.from_yaml(s, name) for s in data.get("metrics", [])],
        )


@dataclasses.dataclass
class ServiceData:
    default_hostname: str
    services: list[Service] = dataclasses.field(default_factory=list)
    other_ports: list[Service] = dataclasses.field(default_factory=list)
    metrics: list[ServiceMetrics] = dataclasses.field(default_factory=list)

    def enabled_services(self) -> list[Service]:
        return [s for s in self.services if not s.disabled]

    def as_services(self) -> list[Service]:
        services: list[Service] = []
        services.extend(self.services)
        services.extend(self.other_ports)
        for metric in self.metrics:
            faux_service = Service("Metrics: "+metric.name, "Metrics only entry", None, None, metrics=[metric])
            services.append(faux_service)
        return services

    def list_port_clashes(self) -> dict[int, list[Service]]:
        all_ports: dict[int, Service] = {}
        port_clashes: dict[int, list[Service]] = {}
        for service in self.as_services():
            for port in service.all_ports():
                # Check if port already in use
                if port in all_ports:
                    # Add the existing service to port clashes if it's not there
                    if port not in port_clashes:
                        port_clashes[port] = [all_ports[port]]
                    # Add this service to clashes
                    port_clashes[port].append(service)
                # Now add the service to all ports list
                all_ports[port] = service
        return port_clashes

    def enabled_by_host(self) -> dict[str, list[Service]]:
        grouped_services: dict[str, list[Service]] = defaultdict(list)
        for service in self.enabled_services():
            hostname = service.hostname
            # Set Category title by host
            if hostname.endswith(".lan"):
                host_title = f"Services on {hostname}"
            else:
                host_title = "External services"
            # Clean that up
            grouped_services[host_title].append(service)
        return grouped_services

    @classmethod
    def from_yaml(cls, data: dict) -> "ServiceData":
        return cls(
            default_hostname=data["default_hostname"],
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
