"""The containers do not run as root (V13). The running images are checked by infra/render/smoke.sh and CI."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[4]


def _read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "dockerfile", ["apps/api/Dockerfile", "apps/shopper-web/Dockerfile", "infra/render/Dockerfile"]
)
def test_the_image_ends_as_a_numbered_user(dockerfile):
    users = re.findall(r"^USER (\S+)$", _read(dockerfile), re.MULTILINE)
    assert users and users[-1].isdigit() and users[-1] != "0"


def test_the_web_port_is_8080_everywhere():
    assert "listen 8080;" in _read("apps/shopper-web/docker-nginx.conf")
    assert "server web:8080;" in _read("infra/openresty/nginx.conf")


@pytest.mark.parametrize("service", ["api", "web"])
def test_compose_takes_the_rights_away(service):
    block = re.search(rf"^  {service}:\n(.*?)(?=^  \S|^\S)", _read("docker-compose.yml"), re.MULTILINE | re.DOTALL)
    assert "no-new-privileges:true" in block[1]
    assert re.search(r"cap_drop: \[ALL\]", block[1])


def test_render_nginx_writes_only_under_tmp():
    conf = _read("infra/render/nginx.conf")
    for name in ("pid", "client_body_temp_path", "proxy_temp_path", "fastcgi_temp_path",
                 "uwsgi_temp_path", "scgi_temp_path"):
        assert re.search(rf"^\s*{name} /tmp/", conf, re.MULTILINE), name
