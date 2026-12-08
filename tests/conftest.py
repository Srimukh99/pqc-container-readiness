import subprocess

import pytest


def docker_run(image, argv):
    return subprocess.run(["docker", "run", "--rm", image, *argv], capture_output=True, text=True, check=True).stdout


@pytest.fixture(scope="session")
def probe_image():
    subprocess.run(["docker", "build", "-q", "-t", "pqcr-probe:test", "harness/probe-image"], check=True)
    return "pqcr-probe:test"


@pytest.fixture(scope="session")
def built_synthetic():
    missing = subprocess.run(["docker", "image", "inspect", "pqcr-syn/nginx-trixie:test"], capture_output=True)
    if missing.returncode != 0:
        subprocess.run(["bash", "synthetic/build.sh"], check=True)
    return True


@pytest.fixture(autouse=True)
def no_leftover_networks(request):
    yield
    if request.node.get_closest_marker("integration"):
        nets = subprocess.run(["docker", "network", "ls", "--format", "{{.Name}}"], capture_output=True, text=True).stdout
        assert not [n for n in nets.split() if n.startswith("pqcr-")], "harness left a pqcr- network behind"
