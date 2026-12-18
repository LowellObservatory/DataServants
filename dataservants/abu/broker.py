# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on 1 May 2019
#
#  @author: rhamilton

"""Broker message handlers for Abu.

Holds the handlers for the broker topics Abu subscribes to that are not
simple XML payloads.
"""

from __future__ import division, print_function, absolute_import

from .helpers import xmlParserCatcher


def amqStats(msg):
    """Handler for AMQ stats messages.

    Currently a stub that does nothing with the message.

    Args:
        msg: The message body.
    """
    pass
