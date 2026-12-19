# SPDX-FileCopyrightText: 2026 WildINTEL Project <https://wildintel.eu/>
# SPDX-License-Identifier: GPL-3.0-or-later
# Project: https://github.com/wildintelproject/wildintel-zooniverse
"""What the answers of the web API are made of (#177), as in wildintel-uploader and camtrap-verify: the schema of an answer, in
``entrypoints/api/api_schemas.py``, says the keys a route answers with and the kind of each, which the OpenAPI of the app shows and the
frontend's types are generated from.

Routes answer with ``response_model_exclude_unset``, so a key an answer leaves out stays out, and one it holds that its schema does not say
yet is passed on as it is (``extra="allow"``), never dropped.
"""
from pydantic import BaseModel, ConfigDict


class Answer(BaseModel):
    """What the answers of the web API are made of: the keys an answer has and the kind of each. A key it leaves out stays out, and one it
    holds that its schema does not say yet is passed on as it is (``extra="allow"``).
    """
    model_config = ConfigDict(extra="allow", populate_by_name=True)
