"""Repros against a2a-python main. The empty-required-field test is expected to fail."""

import importlib.util
import json
import os
import sys
from pathlib import Path

SRC = Path(os.environ.get("A2A_PYTHON_SRC", "/tmp/upstream/a2a-python/src"))
sys.path.insert(0, str(SRC))

from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill
from a2a.utils.signing import _canonicalize_agent_card

SPEC_EXAMPLE = (
    '{"capabilities":{"pushNotifications":false,"streaming":false},'
    '"defaultInputModes":["text/plain"],"defaultOutputModes":["text/plain"],'
    '"description":"An example agent that echoes messages.","name":"Example Agent",'
    '"skills":[{"description":"Echoes the input.","id":"echo","name":"Echo","tags":["echo"]}],'
    '"supportedInterfaces":[{"protocolBinding":"JSONRPC","protocolVersion":"1.0",'
    '"url":"https://example.com/a2a/v1"}],"version":"1.0.0"}'
)


def _jcs():
    path = SRC / "a2a" / "utils" / "_jcs.py"
    spec = importlib.util.spec_from_file_location("a2a_jcs_probe", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.canonicalize


def _example_card() -> AgentCard:
    return AgentCard(
        name="Example Agent",
        description="An example agent that echoes messages.",
        version="1.0.0",
        skills=[
            AgentSkill(
                id="echo",
                name="Echo",
                description="Echoes the input.",
                tags=["echo"],
            )
        ],
        default_input_modes=["text/plain"],
        default_output_modes=["text/plain"],
        supported_interfaces=[
            AgentInterface(
                url="https://example.com/a2a/v1",
                protocol_binding="JSONRPC",
                protocol_version="1.0",
            )
        ],
        capabilities=AgentCapabilities(
            streaming=False,
            push_notifications=False,
            extensions=[],
        ),
    )


def test_worked_example_matches_spec_section_8_4_1():
    assert _canonicalize_agent_card(_example_card()) == SPEC_EXAMPLE


def test_jcs_axes_from_issue_2122_match_rfc_8785():
    canonicalize = _jcs()
    cafe = "Caf\u00e9 Agent"
    assert canonicalize({"name": cafe}) == '{"name":"' + cafe + '"}'
    assert "\\u" not in canonicalize({"name": cafe})
    assert canonicalize({"tolerance": 0.000001}) == '{"tolerance":0.000001}'
    emoji = "\U0001f600"
    fullwidth = "\uff01"
    ordered = canonicalize({emoji: 1, fullwidth: 2})
    assert ordered.index(emoji) < ordered.index(fullwidth)


def test_required_empty_description_and_skills_stay_present():
    card = AgentCard(
        name="N",
        description="",
        version="1.0.0",
        skills=[],
        default_input_modes=["text/plain"],
        default_output_modes=["text/plain"],
        supported_interfaces=[
            AgentInterface(
                url="https://example.com/a2a/v1",
                protocol_binding="JSONRPC",
                protocol_version="1.0",
            )
        ],
        capabilities=AgentCapabilities(
            streaming=False,
            push_notifications=False,
            extensions=[],
        ),
    )
    parsed = json.loads(_canonicalize_agent_card(card))
    assert parsed.get("description") == ""
    assert parsed.get("skills") == []
