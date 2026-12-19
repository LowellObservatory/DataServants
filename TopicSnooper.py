# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on Tue Jan  9 13:23:30 2018
#
#  @author: rhamilton

"""Diagnostic script: snoop ActiveMQ broker topics.

Subscribes to a hand-edited list of broker topics and logs every
message it sees to a rotating log file. It is a manual wire-level
diagnostic aid, not a production servant: nothing is parsed or
stored, and the broker and topic list are edited by hand in ``main``
for each snooping session.
"""

from __future__ import division, print_function, absolute_import

import time

from ligmos import utils
from dataservants import iago


def main():
    """Set up the snoop listener and run until SIGTERM.

    Builds a ``ParrotSubscriber`` (from the ligmos package), which
    writes every message on every subscribed topic to the log, points
    it at the hardcoded broker below, and loops, re-establishing the
    connection as needed and sleeping in 0.5 s chunks, until
    ``HowtoStopNicely`` halts. The subscribed topics (``bklist``) and
    the broker host are edited by hand for each session; the
    commented-out topic sets from past sessions are kept for
    reference.
    """
    dbhost = None
    dbname = None
    # dbname = "DCTInfo"
    dbname = None
    baseid = 8675309

    default_host = 'joe.lowell.edu'
    #default_host = "redqueen.lowell.edu"
    protocol = 'stomp11'
    bigsleep = 30

    outname = 'LDT_target_snoop2025_forRIMAS.log'

    # topics = ['WFS.WFSPubDataSV.WavefrontData', 'WFSAccumulatedDataJOE',
    #           'WFSAccumulatorCommandJOE', 'WFSDataJOE',
    #           'TCS.TCSSharedVariables.TCSHighLevelStatusSV.TCSWavefrontSensorStatusSV',
    #           'LOUI.WFS.loisTelemetry', 'LOUI.WFS.loisStorageReport',
    #           'LOUI.WFS.loisInitializationResult',
    #           'LOUI.WFS.loisFocusResult', 'LOUI.WFS.loisFocus',
    #           'LOUI.WFS.loisFilterWheelResult', 'LOUI.WFS.loisFilterWheel',
    #           'LOUI.WFS.loisCommandResult', 'LOUI.WFS.loisCommand',
    #           'LOUI.WFS.loisCameraResult', 'LOUI.WFS.loisAnalysis',
    #           'LOUI.WFS.loisCamera',
    #           'AOS.AOSSubDataSV.ClearWavefrontCorrections',
    #           'AOS.AOSPubDataSV.AOSDataPacket']
    # topics = ['WFS.WFSPubDataSV.WavefrontData', 'WFSAccumulatedDataJOE',
    #           'WFSAccumulatorCommandJOE', 'WFSDataJOE',
    #           'LOUI.WFS.loisTelemetry', 'LOUI.WFS.loisStorageReport',
    #           'LOUI.WFS.loisInitializationResult',
    #           'LOUI.WFS.loisFocusResult', 'LOUI.WFS.loisFocus',
    #           'LOUI.WFS.loisFilterWheelResult', 'LOUI.WFS.loisFilterWheel',
    #           'LOUI.WFS.loisCommandResult', 'LOUI.WFS.loisCommand',
    #           'LOUI.WFS.loisCameraResult', 'LOUI.WFS.loisAnalysis',
    #           'LOUI.WFS.loisCamera',
    #           'AOS.AOSSubDataSV.ClearWavefrontCorrections']

    # topics = ['LOUI.nasa42.loisAnalysis',
    #           'LOUI.nasa42.loisCamera', 'LOUI.nasa42.loisCameraResult',
    #           'LOUI.nasa42.loisCommand', 'LOUI.nasa42.loisCommandResult',
    #           'LOUI.nasa42.loisFilterWheel',
    #           'LOUI.nasa42.loisFilterWheelResult',
    #           'LOUI.nasa42.loisFocus', 'LOUI.nasa42.loisFocusResult',
    #           'LOUI.nasa42.loisInitializationResult',
    #           'LOUI.nasa42.loisStorageReport',
    #           'LOUI.nasa42.loisLog', 'LOUI.nasa42.loisTelemetry']

    #topics = ['LOUI.nihts.loisLog', 'LOUI.nihts.loisCommand', 'LOUI.nihts.loisCommandResult', 'LOUI.nihts.loisTelemetry']
    #topics = ['LOUI.lemi.loisLog', 'LOUI.lemi.loisCommand', 'LOUI.lemi.loisCommandResult', 'LOUI.lemi.loisTelemetry']
    #topics = ['lorax.j1m.domecontroller.status', 'lorax/j1m/domecontroller/command', 'lorax.j1m.domecontroller.commandReply']

    # topics = ['joeStageReadoutStatus', "joeCommand", "joeoms.Command", "joeStage"]

#    topics = ['casspwr1-shelly-08f9e0e5be80.status.em1:0',
#              'casspwr1-shelly-08f9e0e5be80.status.em1:1',
#              'casspwr1-shelly-08f9e0e5be80.status.sys',
#              'casspwr2-shelly-08f9e0e5a4e4.status.em1:0',
#              'casspwr2-shelly-08f9e0e5a4e4.status.em1:1',
#              'casspwr2-shelly-08f9e0e5a4e4.status.sys'
#              ]

    #topics = ['TCS.TCSSharedVariables.TCSHighLevelStatusSV.TCSTcsStatusSV', 'TCS.TCSSharedVariables.TCSLowLevelStatusSV.NewScienceTargetSV', 'TCS.TCSSharedVariables.TCSLowLevelStatusSV.TargetNameSV']
    topics = ['TCS.TCSSharedVariables.TCSLowLevelStatusSV.NewScienceTargetSV', 'TCS.TCSSharedVariables.TCSLowLevelStatusSV.TargetNameSV', 'TCS.TCSSharedVariables.TCSSubData.TCSTcsCommandSV', 'TCS.TCSSharedVariables.TCSHighLevelStatusSV.TCSTcsStatusSV']
    #topics = ['TCS.TCSSharedVariables.TCSLowLevelStatusSV.NewScienceTargetSV', 'TCS.TCSSharedVariables.TCSLowLevelStatusSV.TargetNameSV', 'TCS.TCSSharedVariables.TCSSubData.TCSTcsCommandSV']

    print("Setting up listener...")
    # This is a default listener, that will just literally print (to STDOUT)
    #   all messages on all subscribed topics
    # bklistener = iago.listener_Mesa.MesaConsumer(dbconn=None)
    bklistener = utils.amqListeners.ParrotSubscriber(dictify=False)
    # bklistener = iago.listener_OMSPDU.OMSPDUConsumer()

    # Write output to a file that can be more easily monitored
    utils.logs.setup_logging(logName=outname, nLogs=30)

    # Use the ligmos ActiveMQ helper function
    conn = utils.amq.amqHelper(default_host,
                               topics,
                               user=None,
                               passw=None,
                               port=61613,
                               connect=False,
                               listener=bklistener,
                               protocol=protocol)

    # This helper class catches various signals; see
    #   ligmos.utils.common.HowtoStopNicely() for details
    runner = utils.common.HowtoStopNicely()

    # All LIG codes are run in docker containers so infinite loops are the norm
    while runner.halt is False:
        # All of these are possibilities of heartbeat failure or success
        #   NOTE: conn.connect() handles ConnectionError exceptions
        if conn.conn is None:
            print("No connection!  Attempting to connect ...")
            conn.connect(listener=bklistener)
        elif conn.conn.transport.connected is False:
            print("Connection died! Reestablishing ...")
            conn.connect(listener=bklistener)
        else:
            # You can do other stuff in here, if needed, since this means
            #   that the connection to the broker is A-OK.
            print("Connection still valid")

#        conn.publish("joeStageReadoutStatus", "stop,RC1 autorestart=false")

        # Consider taking a big nap
        if runner.halt is False:
            print("Starting a big sleep")
            # Sleep for bigsleep, but in small chunks to check abort
            for _ in range(bigsleep):
                time.sleep(0.5)
                if runner.halt is True:
                    break

    # Disconnect from the ActiveMQ broker
    conn.disconnect()


if __name__ == "__main__":
    main()
