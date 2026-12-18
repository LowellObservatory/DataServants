# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on 20 Apr 2018
#
#  @author: rhamilton

"""Build the ActiveMQ consumer for the LDT site.

Constructs a ``LIGBaseConsumer`` (from the ligmos package) whose routing
table sends LDT broker topics to the appropriate handlers: XML-schema
topics, bare float/string/bool topics, JSON power-meter topics, and
custom parsers (PurpleAir air-quality and light-path information).
"""

from ligmos.utils import amqListeners as amqL

from .parser_LDT import parserLPI
from .parser_purpleair import parserPurpleAir


def LDTConsumer(dbconn=None):
    """Build and return the LDT site broker consumer.

    Assembles the topic routing tables (XML, float, string, bool, JSON,
    and special/custom parser routes) and passes them to a
    ``LIGBaseConsumer``.

    Args:
        dbconn: Database connection object handed to the consumer for
            writing parsed data. Defaults to None.

    Returns:
        consumer: A ``LIGBaseConsumer`` instance configured with the LDT
        topic routes, ready to start consuming messages.
    """
    # Topics that can be parsed directly via XML schema
    tXML = ['AOS.AOSPubDataSV.AOSDataPacket',
            'WRS.WRSPubDataSV.WRSDataPacket',
            'TCS.TCSSharedVariables.TCSHighLevelStatusSV.TCSTcsStatusSV',
            'Ryans.DCTWeatherStream',
            'lig.sitepower.isense',
            'lig.joe.spy']

    # Topics that can be parsed directly via XML schema, but require more work
    # A *dict* of special topics and their custom parser/consumer.
    #   NOTE: the special functions must all take the following arguments:
    #       headers, body, db=None, schema=None
    #   This is to ensure compatibility with the consumer provided inputs!
    tkXMLSpecial = {'lig.aqi.purpleair.ldt.outside': parserPurpleAir,
                    'lig.aqi.purpleair.ldt.dsscabinet': parserPurpleAir,
                    'lig.aqi.purpleair.ldt.controlroom': parserPurpleAir}

    # Topics that are just bare floats
    tFloat = ['AOS.AOSSubDataSV.RelativeFocusOffset',
              'AOS.AOSSubDataSV.AbsoluteFocusOffset',
              'MTS.MTSPubDataSV.MountTemperature',
              'DCS.DCSPubDataSV.MountDomeAzimuthDifference',
              'DCS.DASPubDataSV.DomePosition',
              'DCS.CLSDPubDataSV.LowBankState',
              'DCS.CLSDPubDataSV.LowBankVoltageOutput',
              'DCS.CLSTPubDataSV.LowBankState',
              'DCS.CLSTPubDataSV.LowBankVoltageOutput']

    # Topics that are just words/strings
    tStr = ['DCS.DSSPubDataSV.PositionStatus']

    # Topics that are just bools
    tBool = ['DCS.DCSPubDataSV.OccultationWarning',
             'lig.nihts.pdu.outlets.0', 'lig.nihts.pdu.outlets.1',
             'lig.nihts.pdu.outlets.2', 'lig.nihts.pdu.outlets.3',
             'lig.nihts.pdu.outlets.4', 'lig.nihts.pdu.outlets.5',
             'lig.nihts.pdu.outlets.6', 'lig.nihts.pdu.outlets.7']

    # A *dict* of special topics and their custom parser/consumer.
    #   NOTE: the special functions must all take the following arguments:
    #       headers, body, db=None, schema=None
    #   This is to ensure compatibility with the consumer provided inputs!
    tSpecial = {"lightPathInformation": parserLPI}

    # A dict organized by topic name and containing extra tags to apply
    tJSON = {'casspwr1-shelly-08f9e0e5be80.status.em1:0':
             {"name": "casspwr1", "MAC": "08f9e0e5be80",
              "devicetype": "shellyProEM50",
              "channel": "IA"},
             'casspwr1-shelly-08f9e0e5be80.status.em1:1':
             {"name": "casspwr1", "MAC": "08f9e0e5be80",
              "devicetype": "shellyProEM50",
              "channel": "IB"},
             'casspwr2-shelly-08f9e0e5a4e4.status.em1:0':
             {"name": "casspwr2", "MAC": "08f9e0e5a4e4",
              "devicetype": "shellyProEM50",
              "channel": "IA"},
             'casspwr2-shelly-08f9e0e5a4e4.status.em1:1':
             {"name": "casspwr2", "MAC": "08f9e0e5a4e4",
              "devicetype": "shellyProEM50",
              "channel": "IB"}
              }

    # Create our subclassed consumer with the above routes
    consumer = amqL.LIGBaseConsumer(dbconn=dbconn,
                                    tSpecial=tSpecial,
                                    tkXMLSpecial=tkXMLSpecial,
                                    tXML=tXML, tFloat=tFloat,
                                    tStr=tStr, tBool=tBool,
                                    tJSON=tJSON)

    return consumer
