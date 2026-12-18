# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on 20 Apr 2018
#
#  @author: rhamilton

"""Build the ActiveMQ consumer for the Mars Hill site.

Constructs a ``LIGBaseConsumer`` (from the ligmos package) whose routing
table sends Mars Hill broker topics to the appropriate handlers: the
Clark and Timo weather-station XML topics and the PurpleAir
air-quality topic, which uses the custom parser.
"""

from __future__ import division, print_function, absolute_import

from ligmos.utils import amqListeners as amqL

from .parser_purpleair import parserPurpleAir


def MHConsumer(dbconn=None):
    """Build and return the Mars Hill site broker consumer.

    Assembles the topic routing tables and passes them to a
    ``LIGBaseConsumer``. The ``lig.weather.clark.*`` and
    ``lig.weather.timo.*`` topics are XML-schema topics;
    ``lig.aqi.purpleair.marshill`` goes to ``parserPurpleAir``.

    Args:
        dbconn: Database connection object handed to the consumer for
            writing parsed data. Defaults to None.

    Returns:
        consumer: A ``LIGBaseConsumer`` instance configured with the
        Mars Hill topic routes, ready to start consuming messages.
    """
    # Topics that can be parsed directly via XML schema
    tXML = ['lig.weather.clark.basestation',
            'lig.weather.clark.outdoorstation',
            'lig.weather.clark.raingauge',
            'lig.weather.clark.windgauge',
            'lig.weather.timo.boltwoodii',
            'lig.weather.timo.aagcloudwatcher',
            'lig.weather.timo.virtualweatherstation']

    # Topics that can be parsed directly via XML schema, but require more work
    # A *dict* of special topics and their custom parser/consumer.
    #   NOTE: the special functions must all take the following arguments:
    #       headers, body, db=None, schema=None
    #   This is to ensure compatibility with the consumer provided inputs!
    tkXMLSpecial = {'lig.aqi.purpleair.marshill': parserPurpleAir}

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
                                    tXML=tXML, tFloat=tFloat,
                                    tStr=tStr, tBool=tBool)

    return consumer
