import dataclasses
import os
import socket
import urllib.parse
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
    hostname: str
    disabled: bool = False
    path: str | None = None
    metrics: list[ServiceMetrics] = dataclasses.field(default_factory=list)
    categories: list[str] = dataclasses.field(default_factory=list)

    @property
    def fav_id(self) -> str:
        return self.name.lower().strip().replace(",", "").replace(";","").replace("=","-").replace(" ", "-")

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

    def full_url(self, hostname_lookup: dict[str, str]) -> str:
        base_path = self.hostname
        if base_path in hostname_lookup:
            base_path = hostname_lookup[base_path]
        if not base_path.startswith("http"):
            base_path = "http://" + base_path
        port_str = ""
        if self.port:
            port_str = f":{self.port}"
        path_str = ""
        if self.path:
            path_str = "/" + self.path.lstrip("/")
        return f"{base_path}{port_str}{path_str}"

    @classmethod
    def from_yaml(cls, data: dict, default_hostname: str) -> "Service":
        name = data["name"]
        return cls(
            name=name,
            description=data.get("description", ""),
            icon=data.get("icon"),
            port=data.get("port"),
            hostname=data.get("host", default_hostname),
            disabled=data.get("disabled", False),
            path=data.get("path"),
            metrics=[ServiceMetrics.from_yaml(s, name) for s in data.get("metrics", [])],
            categories=data.get("categories", []),
        )


@dataclasses.dataclass
class ServiceGroup:
    title: str
    services: list[Service]


@dataclasses.dataclass
class ServiceData:
    default_hostname: str
    category_order: list[str]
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
            faux_service = Service("Metrics: "+metric.name, "Metrics only entry", None, None, self.default_hostname, metrics=[metric])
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

    def enabled_by_host(self) -> list[ServiceGroup]:
        # Group services by local hostname
        grouped_by_hostname: dict[str, list[Service]] = defaultdict(list)
        external_services: list[Service] = []
        for service in self.enabled_services():
            if service.hostname.endswith(".lan"):
                grouped_by_hostname[service.hostname].append(service)
            else:
                external_services.append(service)
        # Build the service groups
        grouped_services: list[ServiceGroup] = []
        for hostname, services in grouped_by_hostname.items():
            grouped_services.append(ServiceGroup(f"Services on {hostname}", services))
        grouped_services.append(ServiceGroup("External services", external_services))
        return grouped_services

    def enabled_by_category(self) -> list[ServiceGroup]:
        services_by_category: dict[str, list[Service]] = defaultdict(list)
        uncategorised_services: list[Service] = []
        for service in self.enabled_services():
            categories = service.categories
            if len(categories) == 0:
                uncategorised_services.append(service)
            else:
                for category in categories:
                    services_by_category[category].append(service)
        # Set up service groups
        grouped_services: list[ServiceGroup] = []
        # First include the ordered categories
        for category in self.category_order:
            if category in services_by_category:
                grouped_services.append(ServiceGroup(category.title(), services_by_category[category]))
                del services_by_category[category]
        # Then the remaining unordered categories
        for category, services in services_by_category.items():
            grouped_services.append(ServiceGroup(category.title(), services))
        # Then uncategorised services
        grouped_services.append(ServiceGroup("No category", uncategorised_services))
        return grouped_services

    def list_local_hostnames(self) -> list[str]:
        hostnames: set[str] = set()
        for service in self.enabled_services():
            if service.hostname.endswith(".lan"):
                hostnames.add(service.hostname)
        return list(hostnames)

    @classmethod
    def from_yaml(cls, data: dict) -> "ServiceData":
        default_hostname = data["default_hostname"]
        return cls(
            default_hostname=default_hostname,
            category_order=data.get("category_order", []),
            services=[Service.from_yaml(s, default_hostname) for s in data["services"]],
            other_ports=[Service.from_yaml(s, default_hostname) for s in data["other_ports"]],
            metrics=[ServiceMetrics.from_yaml(s, None) for s in data["metrics"]],
        )


@app.route('/')
def display_home():
    services_file_path = os.getenv("SERVICES_YAML", "services.yaml")
    with open(services_file_path, "r") as f:
        services_yaml = yaml.safe_load(f)
    services_data = ServiceData.from_yaml(services_yaml)
    # Check if user is accessing the page by IP
    hostname_only = urllib.parse.urlparse(flask.request.base_url).hostname
    access_via_ip = hostname_only.startswith("192.") if hostname_only else False
    local_hostnames = services_data.list_local_hostnames()
    if hostname_only not in local_hostnames and f"{hostname_only}.lan" in local_hostnames:
        return flask.redirect(f"http://{hostname_only}.lan")
    # List the hostnames we might need
    hostname_lookup = {}
    if access_via_ip:
        app.logger.info("User has accessed homepage via IP address")
        for hostname in local_hostnames:
            app.logger.info("Looking up hostname: %s", hostname)
            hostname_lookup[hostname] = socket.gethostbyname(hostname)
            app.logger.info("IP address for hostname %s is %s", hostname, hostname_lookup[hostname])
    # Render the page
    return flask.render_template(
        "index.html",
        services_data=services_data,
        hostname_lookup=hostname_lookup,
    )


if __name__ == '__main__':
    app.run(host="0.0.0.0")
