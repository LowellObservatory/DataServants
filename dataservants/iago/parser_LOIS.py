# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on 28 Jun 2019
#
#  @author: rhamilton

"""Parser for LOIS instrument log lines.

Unpacks LOIS log messages of the form
``HH:MM:SS Level_N:...`` (e.g. ``22:26:55 Level_4:CCD Temp:-110.06
18.54 Setpoints:-109.95 0.00``) and, for Level_2 photometry analysis
lines, extracts the astrometric/photometric fields and writes them to
InfluxDB under the ``InstrumentTelemetry`` measurement.
"""

import os
import datetime as dt

from ligmos import utils


# schema is kept for compatibility with the consumer call signature
#   (see the tSpecial contract note in listener_LOIS).
# pylint: disable-next=unused-argument
def parserLOlogs(hed, msg, db=None, badFWHM=100., schema=None):
    """Parse one LOIS log line and store any photometry it contains.

    The time prefix (``HH:MM:SS``) is combined with the current UT date
    (the LOIS log omits the date). Lines that do not start with a valid
    time prefix are printed and skipped. The log level and the message
    text after the ``Level_N:`` marker are extracted. Only Level_2
    ``SendAnalysis`` lines whose frame starts with ``PHOT`` yield data:
    frame number, subframe number, centroid (x/y), FWHM, instrument
    magnitude and its error, and sky mean.

    NOTE: the ``badFWHM`` value is hardcoded into LOIS when the centroid
    or profile fit fails, so lines reporting that FWHM are discarded.

    Args:
        hed: Message headers dict; the ``destination`` topic is used to
            derive the instrument name tag.
        msg: A LOIS log line string, e.g.
            ``22:26:55 Level_4:CCD Temp:-110.06 18.54 Setpoints:-109.95
            0.00``.
        db: Database connection with a ``singleCommit`` method (e.g. an
            InfluxDB handle) and a ``tablename`` attribute. The packet is
            only committed when this is not None. Defaults to None.
        badFWHM: FWHM value that LOIS reports when the centroid or
            profile fit fails; matching lines are skipped.
            Defaults to 100.0.
        schema: Unused; required only for compatibility with the
            consumer call signature.
    """
    # ts = hed['timestamp']
    topic = os.path.basename(hed['destination'])

    # print(ts, msg)
    # Some time shenanigans; the LOIS log doesn't include date but
    #   we can assume it's referencing UT time on the same day.
    #   I suppose that there could be some ambiguity right at UT midnight
    #   ... but oh well.
    now = dt.datetime.utcnow()
    ltime = msg[0:8].split(":")
    # Bail early since this indicates it's not really a log line but
    #   some other type of message (like a LOIS startup or something)
    if len(ltime) != 3:
        print("Unknown log line!")
        print(msg)
        return

    now = now.replace(hour=int(ltime[0]), minute=int(ltime[1]),
                      second=int(ltime[2]), microsecond=0)

    # lts = now.strftime("%Y-%m-%dT%H:%M:%S.%f")
    # Get just the log level
    loglevel = msg.split(" ")[1].split(":")[0]
    # Now get the message, putting back together anything split by ":"
    #   this is so we can operate fully on the full message string
    logmsg = " ".join(msg.split(":")[3:]).strip()

    # print("%s from %s:" % (lts, topic))

    # Set the stage for our eventual influxdb packet
    meas = ['InstrumentTelemetry']
    tags = {'name': topic.split(".")[1]}

    if loglevel == "Level_2":
        fields = None
        if logmsg.startswith("SendAnalysis"):
            apts = logmsg.split()
            if apts[3].startswith("PHOT"):
                fnum, subfno = apts[3].split("(")[1].split(")")[0].split(",")
                centx = float(apts[4])
                centy = float(apts[5])
                fwhm = float(apts[6])
                instmag = float(apts[7])
                instmagerr = float(apts[8])
                skymean = float(apts[9])

                tags.update({"frame": fnum})
                tags.update({"subframenum": subfno})

                fields = {"centx": centx}
                fields.update({"centy": centy})
                fields.update({"fwhm": fwhm})
                fields.update({"instmag": instmag})
                fields.update({"instmagerr": instmagerr})
                fields.update({"skymean": skymean})

                # Final check for goodness.
                #   NOTE: The badFWHM value is hardcoded into LOIS when the
                #         centroid or profile fit fails. So we'll skip those.
                if fwhm == badFWHM:
                    # Nuke the entire site from orbit...
                    fields = None
                    tags = None
    else:
        # Need this otherwise we'll get an exception error for all
        #   unparsed log lines! fields won't be defined right below here
        #   and it'll trigger a NameError for 'fields'
        fields = None

    # Make the InfluxDB packet and store it, skipping if fields is None
    if fields is not None:
        # Note: passing ts=None lets python Influx do the timestamp for you
        packet = utils.packetizer.makeInfluxPacket(meas=meas,
                                                   ts=None,
                                                   tags=tags,
                                                   fields=fields)

        # Actually commit the packet. singleCommit opens it,
        #   writes the packet, and then optionally closes it.
        if db is not None:
            db.singleCommit(packet, table=db.tablename, close=True)
