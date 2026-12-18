"""Manual debugging script for the standard connection boilerplate.

Replays, at import time, the usual servant setup dance: parse
``./abu.conf`` with the sneakyTarget config class, build an AMQ
listener, query all configured topics, and establish the ActiveMQ
broker and InfluxDB connections (then verify the connections are
still up).

Because essentially everything in here runs on import (it connects to
real brokers), this is a throwaway debugging aid, not a library
module - it should be run directly, never imported, and it is
deliberately excluded from the Sphinx documentation.
"""

from ligmos.utils import amq, classes, database, confparsers
from ligmos.workers import connSetup


# cfile = './alfred.conf'
# confclass = classes.hostTarget
# pfile = './passwords.conf'

cfile = './abu.conf'
confclass = classes.sneakyTarget
pfile = './passwords.conf'

# Parse the things!
config, comm = confparsers.parseConfig(cfile, confclass,
                                       passfile=pfile,
                                       searchCommon=True,
                                       enableCheck=True,
                                       debug=True)

# Check to see if there are any connections/objects to establish
amqlistener = amq.silentSubscriber()

# NOTE: The idea is that basically ALL of what follows will become completely
#   generic boilerplate, to be shuffled away behind the scenes somewhere
#   for much easier access.  The only thing that might poke out is the stuff
#   above, but even that can be hidden away if we really need/want to do that.

amqtopics = amq.getAllTopics(config, comm)
amqbrokers, influxdatabases = connSetup.connAMQ_IDB(comm,
                                                    amqtopics,
                                                    amqlistener=amqlistener)

# This part should be in whatever loop gets set up to continually run
#   amqbroker sections containing the connection objects can change, so
#   make sure that we get it back in case a change (reconnection) happened.
amqbrokers = amq.checkConnections(amqbrokers, subscribe=False)
