# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  @author: rhamilton

"""Shared builder for the site ActiveMQ consumers.

Every iago listener assembles the same set of topic routing tables and
passes them to a ``LIGBaseConsumer`` (from the ligmos package); only
the table contents differ from site to site. This module centralizes
the consumer construction so the routing contract lives in one place
and the listener files carry only their site-specific routes.
"""

from ligmos.utils import amqListeners as amqL


def buildConsumer(dbconn=None, tSpecial=None, tkXMLSpecial=None,
                  tXML=None, tJSON=None, tFloat=None, tStr=None,
                  tBool=None):
    """Build a site broker consumer from per-site topic route tables.

    NOTE: the special parsers must match the consumer's call contract:
    ``tSpecial`` parsers are called as ``funcRef(headers, body,
    db=dbconn)`` and ``tkXMLSpecial`` parsers as
    ``funcRef(parsed, db=dbconn)``, where ``parsed`` is the
    schema-parsed payload.

    Args:
        dbconn: Database connection object handed to the consumer for
            writing parsed data. Defaults to None.
        tSpecial: A dict of special topics to their custom parser,
            which receives the raw message. Defaults to None.
        tkXMLSpecial: A dict of XML-schema topics to their custom
            parser, which receives the schema-parsed result.
            Defaults to None.
        tXML: Topics parseable directly via XML schema.
            Defaults to None.
        tJSON: JSON topics as a dict of topic to extra tags (the
        consumer only handles a dict, not a list of topics).
        Defaults to None.
        tFloat: Topics that are just bare floats. Defaults to None.
        tStr: Topics that are just words/strings. Defaults to None.
        tBool: Topics that are just bools. Defaults to None.

    Returns:
        consumer: A ``LIGBaseConsumer`` instance configured with the
        given routes, ready to start consuming messages.
    """
    return amqL.LIGBaseConsumer(dbconn=dbconn,
                                tSpecial=tSpecial,
                                tkXMLSpecial=tkXMLSpecial,
                                tXML=tXML, tJSON=tJSON,
                                tFloat=tFloat, tStr=tStr,
                                tBool=tBool)
