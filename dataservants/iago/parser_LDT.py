# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on 28 Jun 2019
#
#  @author: rhamilton

"""Parser for LDT light-path (cube/fold-mirror) broker messages.

Unpacks ``key=value`` light-path information messages (mirror/instrument
cover state, cover stage coordinates, and fold-mirror stage coordinates)
and writes InfluxDB packets under the ``LightPath`` measurement,
including the derived active cube-port state.
"""

from ligmos import utils


def parserLPI(_, msg, db=None):
    """Parse one light-path information message and store it.

    The message is a single ``key=value`` pair, e.g.
    ``mirrorCoverMode=Open``, ``instrumentCoverStageCoordindate=-19.85``,
    or ``foldMirrorsStageCoordindates=+0.00,+0.00,+0.00,+0.00``.

    Cover-state keys (``mirrorCoverMode`` / ``instrumentCoverState``)
    become a ``State`` field (1 for open, 0 otherwise) under the
    ``Covers`` tag. The instrument cover stage coordinate becomes a
    ``CoverCoord`` field. The fold-mirror stage coordinates become
    ``Mirror1``-``Mirror4`` fields plus derived ``Port0State``-
    ``Port4State`` fields: any mirror coordinate above 100 counts as
    "in the beam", which selects the active cube port (port 0 is the
    bottom/thru port; ports 1-4 map to mirrors 1-4). Any other key is
    skipped.

    Args:
        _: Message headers, unused. Kept for compatibility with the
            consumer call signature.
        msg: A single ``key=value`` light-path information string.
        db: Database connection with a ``singleCommit`` method (e.g. an
            InfluxDB handle) and a ``tablename`` attribute. The packet is
            only committed when this is not None. Defaults to None.
    """
    # ts = hed['timestamp']

    key = msg.split("=")[0]
    value = msg.split("=")[1]
    covers, coords, covercoord = False, False, False
    skip = False
    # Coordinate values are set in the branch matching the key; the
    #   defaults below just keep every name defined on every path.
    #   port[0] is the bottom/thru port; ports[1:] are directly mapped
    #   to the fold mirrors (Ports A, B, C, D == Mirror 1, 2, 3, 4).
    i1 = None
    f1 = f2 = f3 = f4 = None
    port0, port1, port2, port3, port4 = 0, 0, 0, 0, 0

    if key.lower() == 'mirrorcovermode' or \
       key.lower() == 'instrumentcoverstate':
        if value.lower() == "open":
            value = 1
        else:
            value = 0

        # Reformat the key to be nicer
        if key.lower() == 'mirrorcovermode':
            key = "MirrorCover"
        else:
            key = "InstrumentCover"

        # Cheaty flag for later
        covers = True
    elif key.lower() == "foldmirrorsstagecoordindates":
        f1, f2, f3, f4 = value.split(",")
        f1 = float(f1)
        f2 = float(f2)
        f3 = float(f3)
        f4 = float(f4)
        coords = True
        # Logic to suss out the active cube port.
        #   I tried to do this all in Grafana but it's too much
        #   of a stupid hassle since I can't really combine metrics.
        # There's 4 fold mirrors, so 5 possible ports
        #   As of 2018 08, mirror 1 is a NIR dichroic so that means
        #   technically two ports are active or available at least.
        inthresh = 100
        if f1 > inthresh:
            port0, port1, port2, port3, port4 = 0, 1, 0, 0, 0
        elif f2 > inthresh:
            port0, port1, port2, port3, port4 = 0, 0, 1, 0, 0
        elif f3 > inthresh:
            port0, port1, port2, port3, port4 = 0, 0, 0, 1, 0
        elif f4 > inthresh:
            port0, port1, port2, port3, port4 = 1, 0, 0, 0, 1
        else:
            port0, port1, port2, port3, port4 = 1, 0, 0, 0, 0
    elif key.lower() == "instrumentcoverstagecoordindate":
        i1 = float(value)
        coords = True
        covercoord = True
    else:
        # If it's not one of these, just cheat and pass
        #   (to skip "foldMirrorsState=..." for example)
        skip = True

    if skip is False:
        meas = ["LightPath"]
        # The branch below that matches the key sets tags and fields;
        #   the defaults just keep them defined on every path.
        tags = None
        fields = None
        if covers is True:
            tags = {"Covers": key}
            fields = {"State": value}
        elif coords is True:
            # Figure out which coordinates we're storing
            if covercoord is True:
                fields = {"CoverCoord": i1}
                tags = {"Coordinates": "InstCover"}
            else:
                fields = {"Mirror1": f1}
                fields.update({"Mirror2": f2})
                fields.update({"Mirror3": f3})
                fields.update({"Mirror4": f4})

                fields.update({"Port0State": port0})
                fields.update({"Port1State": port1})
                fields.update({"Port2State": port2})
                fields.update({"Port3State": port3})
                fields.update({"Port4State": port4})

                tags = {"Coordinates": "CubeMirrors"}

        # Note: passing ts=None lets python Influx do the timestamp for you.
        packet = utils.packetizer.makeInfluxPacket(meas=meas,
                                                   ts=None,
                                                   tags=tags,
                                                   fields=fields)

        # print(packet)

        # Actually commit the packet. singleCommit opens it,
        #   writes the packet, and then optionally closes it.
        if db is not None:
            db.singleCommit(packet, table=db.tablename, close=True)
