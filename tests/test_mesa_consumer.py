"""Mesa's Lorax topic must be routed to the JSON path.

The consumer only picks up JSON topics registered in a dict (topic to
extra tags); a list of topic names is ignored, which silently
orphans the topic (its messages fall through to the print fallback).
"""
from dataservants.iago.listener_Mesa import MesaConsumer

LORAX = '/topic/lorax/pj1m/domecontroller/status'


def test_mesa_tjson_routes_the_lorax_topic():
    c = MesaConsumer(dbconn=None)
    assert isinstance(c.tJSON, dict)
    assert LORAX in c.tJSON
    assert c.jSpecialTopics == [LORAX]
