# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on 28 Jun 2019
#
#  @author: rhamilton

"""Parser for PurpleAir sensor broker messages.

Maps the raw PurpleAir sensor JSON into metric buckets (AQI,
volumetric, and atmospheric/Cf-1 PM) tagged per sensor (A/B), then
writes InfluxDB packets. Unmapped fields are stored as a metadata
bucket so nothing is lost.
"""

from __future__ import division, print_function, absolute_import

from ligmos.utils.packetizer import makeInfluxPacket


def keymap(devType="PurpleAir_PA-II"):
    """Map PurpleAir sensor JSON fields to frontend-friendly metrics.

    For the PA-II device type, returns a dict whose keys are metrics
    and whose values are a pair ``(tags, data keys)``:

    - value[0]: dict of tag names and values
    - value[1]: list of associated data keys returned from the device

    Instead of mapping everything, only the specific fields for
    sensors A & B are mapped; the rest are dumped into an ``info``
    (metadata) tag. ``_b`` postfixes are stripped out since they are
    handled better with tags.

    Args:
        devType: Device type string from the sensor JSON.
            Defaults to 'PurpleAir_PA-II'.

    Returns:
        pks: The mapping dict for PA-II devices, or None for any other
        device type.
    """
    if devType.lower() == "purpleair_pa-ii":
        pks = {'aqi': [{'sensor': 'A'}, ['p25aqic', 'pm2.5_aqi']],
               'aqi_b': [{'sensor': 'B'}, ['p25aqic_b', 'pm2.5_aqi_b']],
               'volumetric': [{'sensor': 'A'}, ['p_0_3_um',
                                                'p_0_5_um',
                                                'p_1_0_um',
                                                'p_2_5_um',
                                                'p_5_0_um',
                                                'p_10_0_um']],
               'volumetric_b': [{'sensor': 'B'}, ['p_0_3_um_b',
                                                  'p_0_5_um_b',
                                                  'p_1_0_um_b',
                                                  'p_2_5_um_b',
                                                  'p_5_0_um_b',
                                                  'p_10_0_um_b']],
               'pm_atm': [{'sensor': 'A'}, ['pm1_0_atm',
                                            'pm2_5_atm',
                                            'pm10_0_atm']],
               'pm_atm_b': [{'sensor': 'B'}, ['pm1_0_atm_b',
                                              'pm2_5_atm_b',
                                              'pm10_0_atm_b']],
               'pm_cf1': [{'sensor': 'A'}, ['pm1_0_cf_1',
                                            'pm2_5_cf_1',
                                            'pm10_0_cf_1']],
               'pm_cf1_b': [{'sensor': 'B'}, ['pm1_0_cf_1_b',
                                              'pm2_5_cf_1_b',
                                              'pm10_0_cf_1_b']]
               }
    else:
        pks = None

    return pks


def parserPurpleAir(rP, db=None):
    """Parse a PurpleAir sensor JSON payload and write it to the database.

    Only the PA-II device type is handled; anything else is ignored.
    The identification fields (``SensorId``, ``Geo``,
    ``hardwarediscovered``) are popped into base tags, the mapped
    fields are bucketed per metric (see ``keymap``) with the ``_b``
    postfix stripped from stored keys, and all remaining fields are
    kept as a ``metadata`` bucket. Exceptions during parsing are caught
    and printed.

    Args:
        rP: Consumer-ready payload tuple
            ``[meas, ts, timeprec, fields]`` where ``fields`` is the
            sensor JSON dict.
        db: Database connection with a ``singleCommit`` method and a
            ``tablename`` attribute. Packets are only committed when
            this is not None. Defaults to None.

    Returns:
        allSets: Mapping of metric name to ``[tags, fields]`` pairs,
        including the ``metadata`` bucket; an empty dict if the payload
        was not parsed (unknown device type or an error occurred).
    """
    # rP == [meas, ts, timeprec, fields]
    meas = rP[0]
    ts = rP[1]
    timeprec = rP[2]
    rjson = rP[3]
    # Defaults for aborted return values
    allSets = {}
    postfix = "_b"

    # Note that the and is mostly useless, but lets me stub in some
    #   modifications if there is a different one in the future
    if rjson is not None and rjson['deviceType'].lower() == "purpleair_pa-ii":
        # Get the mapping needed for the database
        pks = keymap(devType=rjson['deviceType'])
        try:
            # Grab the important stuff to post it to the DB correctly
            #   These are hardcoded, but could be configurable
            sensormac = rjson.pop("SensorId")
            # sensorid = rjson.pop("Id")
            sensorname = rjson.pop("Geo")
            sensortype = rjson.pop("hardwarediscovered")

            basetags = {"sensormac": sensormac, "sensorname": sensorname,
                        "sensortype": sensortype}

            for bucket in pks:
                # bucket is the metric
                thisSet = {}

                # Explicitly make a copy and add to that so I can reuse the
                #   basetags at the very end
                tags = basetags.copy()
                # pks[bucket][0] are the tags
                tags.update(pks[bucket][0])

                # We want to loop over the data keys
                for key in pks[bucket][1]:
                    # print(key, rjson[key])
                    if key.endswith(postfix):
                        storeKey = key[:-len(postfix)]
                    else:
                        storeKey = key

                    thisSet.update({storeKey: rjson.pop(key)})
                print("values:", thisSet)
                print("tags:", tags)
                allSets.update({bucket: [tags, thisSet]})
            print("Done with bulk tagging")

            allSets.update({"metadata": [basetags, rjson]})
        except Exception as err:
            print("Well shit")
            print(str(err))

        if allSets != {}:
            purpleDBprep(ts, timeprec, allSets, db=db)

    return allSets


def purpleDBprep(ts, timeprec, allSets, db=None):
    """Convert parsed PurpleAir metric buckets into InfluxDB packets.

    For each metric in ``allSets``, builds a Line-Protocol packet from
    the metric's tags and fields. The ``_b`` postfix (the sensor B
    marker kept in the stored name) is stripped from the measurement
    name before posting.

    Args:
        ts: Timestamp string used for the packets.
        timeprec: InfluxDB time precision passed to ``singleCommit``.
        allSets: Mapping of metric name to ``[tags, fields]`` pairs as
            produced by ``parserPurpleAir``.
        db: Database connection with a ``singleCommit`` method and a
            ``tablename`` attribute. Packets are only committed when
            this is not None. Defaults to None.
    """
    postfix = "_b"
    for metric in allSets.keys():
        tags = allSets[metric][0]
        vals = allSets[metric][1]

        # Remove metric postfix for sensor B that we kept as a hack.
        #   Do this *after* we grab the tags and vals using the stored name!
        if metric.endswith(postfix):
            metric = metric[:-len(postfix)]

        # Convert the datetime timestamp to something influxdb will understand
        pkt = makeInfluxPacket(meas=[metric], fields=vals,
                               tags=tags, ts=ts)
        print(pkt)

        # Actually commit the packet. singleCommit opens it,
        #   writes the packet, and then optionally closes it.
        if db is not None:
            db.singleCommit(pkt, timeprec=timeprec,
                            table=db.tablename, close=True)
