# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on 20 Apr 2018
#
#  @author: rhamilton

"""Build the ActiveMQ consumer for the LOIS site.

Constructs a ``LIGBaseConsumer`` (from the ligmos package) whose routing
table sends LOIS broker topics to the appropriate handlers: the
``*.loisTelemetry`` XML-schema topics and the LOUI instrument log
topics, which go to the shared LOIS log parser
(``parserLOlogs``).
"""

from .consumerbuilder import buildConsumer
from .parser_LOIS import parserLOlogs


def LOISConsumer(dbconn=None):
    """Build and return the LOIS site broker consumer.

    Assembles the topic routing tables and passes them to
    ``buildConsumer``. LOUI log topics for the Deveny, GDR, gwaves3,
    LEMI, NIHTS, RC1, RC2, and WFS instruments are all routed to
    ``parserLOlogs``.

    Args:
        dbconn: Database connection object handed to the consumer for
            writing parsed data. Defaults to None.

    Returns:
        consumer: A ``LIGBaseConsumer`` instance configured with the LOIS
        topic routes, ready to start consuming messages.
    """
    # Topics that can be parsed directly via XML schema
    tXML = ['tcs.loisTelemetry',
            'lmi.loisTelemetry',
            'deveny.loisTelemetry',
            'RC1.loisTelemetry',
            'RC2.loisTelemetry']

    # A *dict* of special topics and their custom parser/consumer
    #   (see buildConsumer for the special-parser contract)
    tSpecial = {"LOUI.deveny.loisLog": parserLOlogs,
                "LOUI.GDR.loisLog": parserLOlogs,
                "LOUI.gwaves3.loisLog": parserLOlogs,
                "LOUI.lemi.loisLog": parserLOlogs,
                "LOUI.nihts.loisLog": parserLOlogs,
                "LOUI.RC1.loisLog": parserLOlogs,
                "LOUI.RC2.loisLog": parserLOlogs,
                "LOUI.WFS.loisLog": parserLOlogs}

    return buildConsumer(dbconn=dbconn, tSpecial=tSpecial,
                         tXML=tXML)
