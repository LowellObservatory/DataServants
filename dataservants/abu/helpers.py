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

from datetime import datetime as dt
import xml

import pytz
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


def csvTimestampFields(datadate, datatime, timezone):
    """Build the timestamp seed fields for a CSV data row.

    The station CSV writers (AAG Cloud Watcher, virtual weather
    station) run on Windows in local time, so the row's date and time
    must be localized with ``pytz.localize()`` in the writer's
    timezone rather than by assigning ``tzinfo``.

    Args:
        datadate: Date string, ``%Y-%m-%d``.
        datatime: Time string, ``%H:%M:%S``.
        timezone: IANA timezone name of the machine that wrote the
            data file.

    Returns:
        fields: A dict with ``timestampdt`` (the timezone-aware
        datetime for the row) and ``influx_ts_s`` (the unix timestamp
        in whole seconds), ready to be extended with the row's other
        fields.
    """
    dtstr = "%sT%s" % (datadate, datatime)
    dtobj = dt.strptime(dtstr, "%Y-%m-%dT%H:%M:%S")

    # You *need* to do this in this exact way; datetime.replate(tzinfo)
    #   will give weird results like a timezone offset of -07:28 !
    # thisTZ needs to be the timezone of the machine where the data file
    #   was written, and since it's Windows it's likely to be local time.
    dtobj_aware = pytz.timezone(timezone).localize(dtobj)

    return {"timestampdt": dtobj_aware,
            "influx_ts_s": round(dtobj_aware.timestamp())}
