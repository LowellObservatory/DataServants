# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on 1 May 2019
#
#  @author: rhamilton

"""HTTP fetching helper for the Abu pollers.

Wraps ``requests.get`` with optional basic auth, a timeout, and
uniform error handling (timeouts and bad responses both surface as a
``ConnectionError``) so the calling poll loops only have to catch one
exception type.
"""

from __future__ import division, print_function, absolute_import


from requests import get, post
from requests.exceptions import ConnectionError as RCE
from requests.exceptions import Timeout as TO
from requests.auth import HTTPDigestAuth, HTTPBasicAuth


def webgetter(resourceloc, params=None, data=None, user=None, pw=None,
              timeout=6.25):
    """Fetch a URL over HTTP GET, with optional basic auth.

    It's a good practice to set connect timeouts to slightly larger
    than a multiple of 3, which is the default TCP packet retransmission
    window.

    A timeout or a non-OK HTTP response raises ``ConnectionError``
    (requests), which the calling loop is expected to catch and handle.

    Args:
        resourceloc: The URL to fetch.
        params: Dict of query parameters for the request.
            Defaults to None.
        data: Dict or body to send with the request.
            Defaults to None.
        user: Username for HTTP basic auth. Defaults to None.
        pw: Password for HTTP basic auth. Defaults to None.
        timeout: Request timeout in seconds. Defaults to 6.25, slightly
            larger than twice the 3-second TCP retransmission window.

    Returns:
        resp.content: The response body.

    Raises:
        RCE: On a request timeout or a non-OK HTTP response.
    """
    if user or pw is not None:
        auth = HTTPBasicAuth(user, pw)
    else:
        auth = None

    try:
        resp = get(resourceloc, params=params, data=data, auth=auth,
                   timeout=timeout)
    except TO:
        # This should be caught in the calling loop and handled appropriately
        print("HTTP GET timed out!  Is this thing on?")
        raise RCE
    # Check the HTTP response;
    #   200 - 400 == True
    #   400 - 600 == False
    #   Other way to do it might be to check if .status_code == 200
    if resp.ok is True:
        print(resp.status_code)
        print(resp.text.strip())
        print("Good grab!")
    else:
        # This should be caught in the calling loop and handled appropriately
        print("Bad grab :(")
        print(resp.status_code)
        raise RCE

    return resp.content
