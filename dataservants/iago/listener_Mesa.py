# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on 20 Apr 2018
#
#  @author: rhamilton

"""Build the ActiveMQ consumer for the Mesa site.

Constructs a ``LIGBaseConsumer`` (from the ligmos package) whose routing
table sends Mesa broker topics to the appropriate handlers: the NASA
42-inch LOUI telemetry XML topic, the PurpleAir air-quality topic, and
the Lorax dome-controller JSON topic.
"""

from __future__ import division, print_function, absolute_import

from ligmos.utils import amqListeners as amqL

from .parser_purpleair import parserPurpleAir


def MesaConsumer(dbconn=None):
    """Build and return the Mesa site broker consumer.

    Assembles the topic routing tables and passes them to a
    ``LIGBaseConsumer``. ``LOUI.nasa42.loisTelemetry`` is an XML-schema
    topic, ``lig.aqi.purpleair.mesa.outside`` goes to
    ``parserPurpleAir``, and the Lorax dome-controller status topic is
    plain JSON.

    Args:
        dbconn: Database connection object handed to the consumer for
            writing parsed data. Defaults to None.

    Returns:
        consumer: A ``LIGBaseConsumer`` instance configured with the Mesa
        topic routes, ready to start consuming messages.
    """
    # Topics that can be parsed directly via XML schema
    tXML = ['LOUI.nasa42.loisTelemetry']

    # Topics that can be parsed directly via XML schema, but require more work
    # A *dict* of special topics and their custom parser/consumer.
    #   NOTE: the special functions must all take the following arguments:
    #       headers, body, db=None, schema=None
    #   This is to ensure compatibility with the consumer provided inputs!
    tkXMLSpecial = {'lig.aqi.purpleair.mesa.outside': parserPurpleAir}

    # Topics that are just JSON
    tJSON = ['/topic/lorax/pj1m/domecontroller/status']

    # Topics that are just bare floats
    tFloat = None

    # Topics that are just words/strings
    tStr = None

    # Topics that are just bools
    tBool = None

    # A *dict* of special topics and their custom parser/consumer.
    #   NOTE: the special functions must all take the following arguments:
    #       headers, body, db=None, schema=None
    #   This is to ensure compatibility with the consumer provided inputs!
    tSpecial = None

    # Create our subclassed consumer with the above routes
    consumer = amqL.LIGBaseConsumer(dbconn=dbconn,
                                    tSpecial=tSpecial,
                                    tkXMLSpecial=tkXMLSpecial,
                                    tXML=tXML, tJSON=tJSON,
                                    tFloat=tFloat, tStr=tStr, tBool=tBool)

    return consumer
