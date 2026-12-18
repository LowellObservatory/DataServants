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


def amqStats(_msg):
    """Handler for AMQ stats messages.

    Currently a stub that does nothing with the message.

    Args:
        _msg: The message body (unused while this is a stub).
    """
