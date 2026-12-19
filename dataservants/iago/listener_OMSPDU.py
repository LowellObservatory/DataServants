# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on 20 Apr 2018
#
#  @author: rhamilton

"""Build the ActiveMQ consumer for the OMS PDU (joe) site.

Constructs a ``LIGBaseConsumer`` (from the ligmos package) whose routing
table sends the OMS PDU broker topics to the appropriate handlers: the
``joeStage`` XML topic and the custom PDU/stage-result parsers.
"""

from .consumerbuilder import buildConsumer
from .parser_OMSPDU import parserPDU, parserStageResult


def OMSPDUConsumer(dbconn=None):
    """Build and return the OMS PDU broker consumer.

    Assembles the topic routing tables and passes them to
    ``buildConsumer``. ``joeStage`` is an XML-schema topic;
    ``joePduResult`` goes to ``parserPDU`` and ``joeStageResult`` goes
    to ``parserStageResult``.

    Args:
        dbconn: Database connection object handed to the consumer for
            writing parsed data. Defaults to None.

    Returns:
        consumer: A ``LIGBaseConsumer`` instance configured with the OMS
        PDU topic routes, ready to start consuming messages.
    """
    # Topics that can be parsed directly via XML schema
    tXML = ['joeStage']

    # A *dict* of special topics and their custom parser/consumer
    #   (see buildConsumer for the special-parser contract)
    tSpecial = {"joePduResult": parserPDU,
                "joeStageResult": parserStageResult}

    return buildConsumer(dbconn=dbconn, tSpecial=tSpecial,
                         tXML=tXML)
