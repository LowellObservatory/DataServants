# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on 1 May 2019
#
#  @author: rhamilton

"""Small helper utilities shared by the Abu modules."""

from __future__ import division, print_function, absolute_import

import xml

import xmltodict as xmld


def xmlParserCatcher(msg, attr_prefix=None):
    """Parse an XML string into a dict, catching parse errors.

    A small utility wrapper so the exception check doesn't have to be
    copied into every XML parsing function.

    Args:
        msg: The XML string to parse.
        attr_prefix: Prefix for attribute keys in the resulting dict.
            Defaults to None, which uses xmltodict's default (``@``).

    Returns:
        pdict: The parsed dict, or an empty dict if the XML failed to
        parse (the error is printed).
    """

    pdict = {}
    if attr_prefix is None:
        # This is xmltodict's default so just put it back
        attr_prefix = "@"

    try:
        pdict = xmld.parse(msg, attr_prefix=attr_prefix)
    except xml.parsers.expat.ExpatError as e:
        print("XML Parsing Error!")
        print(str(e))
        print(msg)

    return pdict
