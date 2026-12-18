# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on 28 Apr 2021
#
#  @author: rhamilton

"""Parser for AAG Cloud Watcher data files.

Turns the two-line (header line + value line) AAG Cloud Watcher CSV
output into an XML packet suitable for the broker.
"""

from __future__ import division, print_function, absolute_import

from datetime import datetime as dt

import pytz
import xmltodict as xmld


def aagcloudwatcher(msg,
                    rootname="AAGCloudWatcher",
                    timezone='US/Arizona'):
    """Parse an AAG Cloud Watcher data file into an XML packet.

    The file must contain exactly two comma-separated lines (a header
    and a value line) with 20 fields after the date and time are
    popped off. The date/time are localized to the writer's timezone
    (the sensor runs on Windows in local time, so
    ``thisTZ.localize()`` is used rather than assigning ``tzinfo``).
    Empty values are dropped, ``RainHeatingPercentage`` has its percent
    sign stripped, and non-numeric values are kept as strings.

    Args:
        msg: The data file contents as a string (two lines).
        rootname: Root element name for the output XML.
            Defaults to 'AAGCloudWatcher'.
        timezone: IANA timezone name of the machine that wrote the
            data file. Defaults to 'US/Arizona'.

    Returns:
        npacket: A pretty-printed XML string, or None if the file did
        not have the expected shape (wrong line count or wrong number
        of fields).
    """
    # File date/time timezone object that we'll need for later
    thisTZ = pytz.timezone(timezone)

    # Since we read it in as lines() split it into two lines so we can grab
    #   the header lines first
    twolines = msg.strip().split("\n")
    if len(twolines) == 0 or len(twolines) == 1:
        print("Bad file! Should have two lines, but doesn't!")
        print(twolines)
        fields = {}
        allfields = []
    else:
        headers = twolines[0].replace('"', '').replace(" ", "").split(",")
        allfields = twolines[1].replace('"', '').replace(" ", "").split(",")

    if len(allfields) != 20:
        print("Wrong number of fields for a AAGCloudWatcher file!")
        fields = {}
    else:
        # Pop off the stuff we're working with
        datadate = allfields.pop(0)
        datatime = allfields.pop(0)
        headers = headers[2:]

        dtstr = "%sT%s" % (datadate, datatime)
        dtobj = dt.strptime(dtstr, "%Y-%m-%dT%H:%M:%S")

        # You *need* to do this in this exact way; datetime.replate(tzinfo)
        #   will give weird results like a timezone offset of -07:28 !
        # thisTZ needs to be the timezone of the machine where the data file
        #   was written, and since it's Windows it's likely to be local time.
        dtobj_aware = thisTZ.localize(dtobj)
        # dtobj_utc = dtobj_aware.astimezone(pytz.UTC)

        # Start to assemble the output dictionary.
        fields = {"timestampdt": dtobj_aware,
                  "influx_ts_s": round(dtobj_aware.timestamp())}

        for i, col in enumerate(headers):
            # Stupid, but it works and is readable.
            oval = allfields[i]

            # Some special handling
            if oval == '':
                val = None
            elif col == 'RainHeatingPercentage':
                val = float(oval[:-1])
            else:
                try:
                    val = float(oval)
                except ValueError:
                    # This implies it was a string, so just store it that way
                    #   so I can skip the conditional checks for all the
                    #   potential string types
                    val = oval

            if val is not None:
                fields.update({col: val})

    root = {rootname: fields}
    if fields != {}:
        npacket = xmld.unparse(root, pretty=True)
    else:
        npacket = None

    return npacket
