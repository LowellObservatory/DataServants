# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on 19 April 2021
#
#  @author: rhamilton

"""Preprocessor for PurpleAir sensor JSON.

Sanitizes raw PurpleAir PA-II JSON (boot-time ``nan`` values, 1970-
epoch timestamps after reboots or NTP failures) by adding the query
timestamp, a local PM2.5 confidence statistic, and an Influx-friendly
millisecond timestamp, then converts the result into an XML packet for
the broker.
"""

from __future__ import division, print_function, absolute_import

import json
import datetime as dt
import statistics as stats

import pytz

import xmltodict as xmld


def purplePreparer(data, querytimeDT,
                   serverTZ="US/Arizona", devType="PurpleAir_PA-II"):
    """Prepare a raw PurpleAir JSON payload for the broker.

    The JSON is parsed and the following are added/corrected:

    - ``deviceType`` and ``queryTS`` (the receive-time timestamp, since
      the sensor's own timestamps can't be fully trusted).
    - Any field holding the string ``nan`` (a boot-up artifact) is
      removed.
    - ``DateTime`` is parsed, marked UTC, localized to the server
      timezone, and re-stored as ``odataTS``. If the sensor reports a
      1970 (Unix 0) epoch time - i.e. it rebooted or lost its
      connection so NTP never ran - the query timestamp is used
      instead.
    - ``influx_ts_ms`` (the timestamp in epoch milliseconds) and
      ``pm2.5_atm_stddev`` / ``pm2.5_atm_variance`` computed over the
      two PM2.5 channels, as a local proxy for measurement confidence.

    The cleaned dict is serialized as XML under a
    ``PurpleAirSensor`` root.

    Args:
        data: The raw PurpleAir JSON string (an empty string is
            ignored).
        querytimeDT: The timestamp of the query/receive, used as the
            fallback when the sensor's timestamp is in the 1970 epoch.
        serverTZ: IANA timezone name of the data server.
            Defaults to 'US/Arizona'.
        devType: The sensor device type. Only the PA-II is handled;
            any other value returns None. Defaults to
            'PurpleAir_PA-II'.

    Returns:
        paxml: A pretty-printed XML string, or None if the input was
        empty, the device type is not handled, or an error occurred
        (the error is printed).
    """
    paxml = None

    # Note that the 'and' here is mostly useless, but lets me prepare
    #   if there is a significantly different model in the future
    if data != '' and devType.lower() == "purpleair_pa-ii":
        try:
            rjson = json.loads(data)

            # Stuff in the device type just so it's easier later.  No great
            #   way to tell otherwise and it makes sense to do at this stage
            rjson.update({"deviceType": devType.lower()})

            # Add in our query timestamp, since it's not 100% possible
            #   to rely on the timestamps in the PA JSON itself.  If the
            #   network gets disconnected, it'll revert to UNIX 0!
            rjson.update({"queryTS": querytimeDT})

            # Check for weird values that can happen as the sensor
            #   is booting up, and ditch them
            for each in rjson:
                if rjson[each] == 'nan':
                    print("Warning: Removing 'nan' key %s!" % (each))
                    rjson.pop(each)

            # If the sensor just booted, the timestamp will be in the
            #   1970 (Unix 0) epoch so if that's the case, replace it
            #   with the query timestamp and pass it along!  Put it in the
            #   "usual" place that the Iago-style parsers can grab it,
            #   e.g. influx_ts prefixed stamp.
            timestampStr = rjson.pop("DateTime")
            timestampDT = dt.datetime.strptime(timestampStr,
                                               "%Y/%m/%dT%H:%M:%Sz")

            # Add in the timezone by hand to make sure it's clear it's UTC
            #   coming out of the PurpleAir JSON DateTime timestamp.
            # This is unlikely to change unless PurpleAir changes it in the
            #   firmware but that's very unlikely and would be very dumb.
            timestampDT = timestampDT.replace(tzinfo=pytz.UTC)

            # Localize to our SERVER'S timezone - check your own setup!
            #   It's likely to be either UTC, or your server's actual local
            #   timezone.  It depends on who set it up, and who set up influx
            serverTZ = pytz.timezone(serverTZ)
            timestampDT = timestampDT.astimezone(serverTZ)

            # Re-store the original timestamp, now with it's TZinfo too
            rjson['odataTS'] = timestampDT

            # Now do a sanity check; is timestampDT in the default epoch?
            #   If so, just use the system time instead because that implies
            #   that the sensor rebooted, or it lost it's internet connection
            #   so the NTP check didn't work
            if timestampDT.year == 1970:
                print("Warning: Replacing PurpleAir timestamp with my own!")
                print("PA_TS:", timestampDT)
                print("My_TS:", querytimeDT)
                timestampDT = querytimeDT

            # We use _ms here because if we replace the timestamp ourselves
            #   above, we will actually have ms resolution and it might be
            #   nice to just keep that for the future.

            rjson['influx_ts_ms'] = round(timestampDT.timestamp()*1e3)
            print("Data timestamp:", timestampDT)

            # These are the values used to calculate the local "confidence"
            #   of each channel - the one PA shows on the map is done
            #   server side, so I don't know exactly what they do.  I suspect
            #   they look at 1,12,24h averages.  Volumetric numbers are too
            #   noisy otherwise, so I just look at the short term trends of
            #   PM2.5 only as a proxy.
            pDV = ['pm2_5_atm', 'pm2_5_atm_b']
            std = stats.stdev([rjson[pDV[0]], rjson[pDV[1]]])
            var = stats.variance([rjson[pDV[0]], rjson[pDV[1]]])
            # print(pDV)
            # print(rjson[pDV[0]], rjson[pDV[1]], "%.2f %.2f" % (std, var))
            rjson['pm2.5_atm_stddev'] = "%.2f" % (std)
            rjson['pm2.5_atm_variance'] = "%.2f" % (var)

            # Since it's nice and flat and not too bad JSON already, turn it
            #   into XML to send it to the broker
            paxml = xmld.unparse({"PurpleAirSensor": rjson}, pretty=True)
        except Exception as err:
            print("Well shit")
            print(str(err))

    return paxml
