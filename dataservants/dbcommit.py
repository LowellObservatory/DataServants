# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  @author: rhamilton

"""Shared commit step for InfluxDB packet builders.

Every parser and action in the package ends the same way: build a
packet with ``ligmos.utils.packetizer.makeInfluxPacket`` and, when a
database handle was passed, commit it with
``db.singleCommit(packet, table=..., close=True)``. That tail was
copy-pasted across nine call sites in three subpackages; this module
owns it so the commit semantics live in one place.
"""

from ligmos import utils


def commitPacket(packet, db, table=None, **extra):
    """Commit an InfluxDB packet, when there is one and a db handle.

    Replaces the shared "build packet -> singleCommit" tail that used
    to be duplicated at every call site. Does nothing when ``db`` is
    None (the packet is built but not stored) or when ``packet`` is
    empty (``makeInfluxPacket`` returns a one-element list, so this
    only fires for the sites that accumulate packets and may hold
    none).

    Args:
        packet: InfluxDB-style packet (list of dicts) as returned by
            ``makeInfluxPacket``; an empty list skips the commit.
        db: Database connection with a ``singleCommit`` method (e.g.
            an InfluxDB handle). The packet is only committed when
            this is not None.
        table: InfluxDB table to commit to. Defaults to
            ``db.tablename`` when None; it is read here rather than at
            the call site so parser callers can pass a possibly-None
            ``db`` without an AttributeError.
        **extra: Additional keyword arguments forwarded to
            ``singleCommit`` (e.g. ``timeprec=`` for the PurpleAir
            writer).
    """
    if db is None or not packet:
        return
    if table is None:
        table = db.tablename
    db.singleCommit(packet, table=table, close=True, **extra)


def buildAndCommit(meas, tags, fields, db, table=None, **extra):
    """Build a timestamp-less InfluxDB packet and commit it.

    The two-step tail shared by the iago parsers: make a packet with
    ``ts=None`` (let the database assign the timestamp) and hand it to
    ``commitPacket``.

    Args:
        meas: List of measurement names (the last one wins).
        tags: Tags dict.
        fields: Fields dict.
        db: Database connection or None; see ``commitPacket``.
        table: Table override; see ``commitPacket``. Defaults to
            ``db.tablename``.
        **extra: Forwarded to ``commitPacket``.

    Returns:
        packet: The built packet (list of one dict). Built but not
        committed when ``db`` is None.
    """
    packet = utils.packetizer.makeInfluxPacket(meas=meas, ts=None,
                                               tags=tags, fields=fields)
    commitPacket(packet, db, table=table, **extra)
    return packet
