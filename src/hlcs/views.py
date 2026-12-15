from django.conf import settings
from django.shortcuts import render

from gatecontrol.views import get_client_ip
from hlcs.gates import is_local_ip

"""
Renders an HTML homepage
"""


def homepage(request):
    if not request.user.is_authenticated:
        return render(request, "index.html")
    gates = getattr(settings, "GATES", {})
    internal = gates["internal"]
    external = gates["external"]
    allowed = _internal_allowed(request)
    options = "" if allowed and not internal.is_open() else 'disabled="disabled"'
    external_options = "" if external.is_available() else 'disabled="disabled"'
    return render(
        request,
        "panel.html",
        {
            "options": options,
            "internal_allowed": allowed,
            "external_options": external_options,
        },
    )


def _internal_allowed(request):
    return request.user.is_staff and is_local_ip(get_client_ip(request))


def about(request):
    return render(request, "about.html")
